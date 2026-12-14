"""A tiny in-memory fake of the Django API, served through httpx.MockTransport.

It mimics the real status codes and error shapes of the backend so the TUI
can be tested without running Django.
"""

import json
import re

import httpx
import pytest

from app import BikeSharingApp
from client import ApiClient

BASE = "http://127.0.0.1:8000/api/v1"


def bike_json(id, code, location, rented_by=None):
    return {
        "id": id,
        "code": code,
        "location": location,
        "is_available": rented_by is None,
        "rented_by": rented_by,
        "updated_at": "2026-01-01T00:00:00Z",
    }


class FakeApi:
    def __init__(self):
        # username -> (password, pk, is_staff)
        self.users = {
            "customer": ("pw", 1, False),
            "staff": ("pw", 2, True),
        }
        self.tokens = {}
        self.bikes = [
            bike_json(1, "BK-001", "University"),
            bike_json(2, "BK-002", "Train Station"),
            bike_json(3, "BK-003", "Library", rented_by=1),
        ]
        self.requests = []
        self.force_status = None  # e.g. 401 to simulate an expired token
        self.offline = False
        self.cookie_headers = []  # Cookie header of every request

    # --- helpers ---------------------------------------------------------

    def current_user(self, request):
        header = request.headers.get("Authorization", "")
        token = header.removeprefix("Token ")
        name = self.tokens.get(token)
        if name is None:
            return None
        password, pk, is_staff = self.users[name]
        return {"pk": pk, "username": name, "is_staff": is_staff}

    def find(self, bike_id):
        return next((b for b in self.bikes if b["id"] == bike_id), None)

    # --- the single entry point used by MockTransport ---------------------

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.offline:
            raise httpx.ConnectError("offline", request=request)

        path = request.url.path.removeprefix("/api/v1")
        self.requests.append((request.method, path))
        body = json.loads(request.content) if request.content else None
        self.cookie_headers.append(request.headers.get("cookie"))

        # Like the real backend: a session cookie triggers CSRF checks on
        # unsafe methods, and this client has no CSRF token.
        if request.headers.get("cookie") and request.method not in (
            "GET", "HEAD", "OPTIONS"
        ):
            return httpx.Response(
                403, json={"detail": "CSRF Failed: CSRF token missing."}
            )

        if path == "/auth/registration/":
            assert request.method == "POST"
            assert "Authorization" not in request.headers
            name = body["username"]
            if name in self.users:
                return httpx.Response(400, json={"username": ["Already taken."]})
            # New accounts start without staff privileges.
            self.users[name] = (body["password1"], len(self.users) + 1, False)
            self.tokens["new-token"] = name
            return httpx.Response(201, json={"key": "new-token"})

        if path == "/auth/login/":
            entry = self.users.get((body or {}).get("username"))
            if entry is None or entry[0] != body.get("password"):
                return httpx.Response(
                    400,
                    json={"non_field_errors": [
                        "Unable to log in with provided credentials."]},
                )
            token = f"token-{body['username']}"
            self.tokens[token] = body["username"]
            # The real login also starts a Django session.
            return httpx.Response(
                200,
                json={"key": token},
                headers={"Set-Cookie": "sessionid=abc123; Path=/"},
            )

        user = self.current_user(request)
        if user is None or self.force_status == 401:
            return httpx.Response(
                401, json={"detail": "Invalid token."}
            )

        if path == "/auth/user/":
            return httpx.Response(200, json=user)

        if path == "/auth/logout/":
            self.tokens.pop(request.headers["Authorization"].removeprefix("Token "))
            return httpx.Response(200, json={"detail": "Successfully logged out."})

        if path == "/bikes/":
            if request.method == "GET":
                if user["is_staff"]:  # staff also get the renter's name
                    names = {pk: name for name, (_, pk, _) in self.users.items()}
                    return httpx.Response(200, json=[
                        {**b, "rented_by_name": names.get(b["rented_by"])}
                        for b in self.bikes
                    ])
                return httpx.Response(200, json=self.bikes)
            if not user["is_staff"]:
                return httpx.Response(
                    403, json={"detail": "You do not have permission to perform this action."}
                )
            if not re.fullmatch(r"BK-[0-9]{3,6}", body.get("code", "")):
                return httpx.Response(
                    400, json={"code": ["Invalid bike code format."]}
                )
            new = bike_json(max(b["id"] for b in self.bikes) + 1,
                            body["code"], body["location"])
            self.bikes.append(new)
            return httpx.Response(201, json=new)

        match = re.fullmatch(r"/bikes/(\d+)/(rent/|return/)?", path)
        if match is None:
            return httpx.Response(404, json={"detail": "Not found."})

        bike = self.find(int(match.group(1)))
        if bike is None:
            return httpx.Response(404, json={"detail": "No Bike matches the given query."})
        action = match.group(2)

        if action == "rent/":
            if not bike["is_available"]:
                return httpx.Response(409, json={"detail": "Bike is already rented."})
            bike.update(is_available=False, rented_by=user["pk"])
            return httpx.Response(200, json=bike)

        if action == "return/":
            if bike["is_available"]:
                return httpx.Response(409, json={"detail": "Bike is not rented."})
            if bike["rented_by"] != user["pk"] and not user["is_staff"]:
                return httpx.Response(403, json={"detail": "You cannot return this bike."})
            bike.update(is_available=True, rented_by=None)
            return httpx.Response(200, json=bike)

        # DELETE /bikes/<id>/
        if not user["is_staff"]:
            return httpx.Response(
                403, json={"detail": "You do not have permission to perform this action."}
            )
        if not bike["is_available"]:
            return httpx.Response(
                409, json={"detail": "Cannot delete a rented or missing bike."}
            )
        self.bikes.remove(bike)
        return httpx.Response(204)


@pytest.fixture
def fake_api():
    return FakeApi()


@pytest.fixture
def client(fake_api):
    return ApiClient(BASE, transport=httpx.MockTransport(fake_api))


@pytest.fixture
def app(client):
    return BikeSharingApp(client=client)
