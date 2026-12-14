"""HTTP client for the Bike Sharing REST API.

The TUI never talks to the database. Every action goes through this thin
wrapper around ``httpx``, and all business rules (who may rent, return or
delete a bike, rental limit, code format) stay in the Django backend.

The wrapper only does three things:

* attaches the token header (``Authorization: Token <key>``),
* turns HTTP/network problems into a single ``ApiError`` with a readable
  message,
* converts JSON into small dataclasses.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8000/api/v1"

# Plain HTTP is only accepted for these hosts (local development).
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ApiError(Exception):
    """Raised for every failed API call (HTTP error or network problem)."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class User:
    pk: int
    username: str
    is_staff: bool = False

    @classmethod
    def from_json(cls, data: dict) -> User:
        return cls(
            pk=data["pk"],
            username=data["username"],
            is_staff=bool(data.get("is_staff", False)),
        )


@dataclass(frozen=True)
class Bike:
    id: int
    code: str
    location: str
    is_available: bool
    rented_by: int | None = None
    updated_at: str = ""
    # Only sent by the backend to staff users.
    rented_by_name: str | None = None

    @classmethod
    def from_json(cls, data: dict) -> Bike:
        return cls(
            id=data["id"],
            code=data["code"],
            location=data["location"],
            is_available=bool(data["is_available"]),
            rented_by=data.get("rented_by"),
            updated_at=data.get("updated_at", ""),
            rented_by_name=data.get("rented_by_name"),
        )


def require_safe_url(base_url: str) -> None:
    """Refuse to send credentials over plain HTTP to a remote host."""
    parts = urlsplit(base_url)
    if parts.scheme == "https":
        return
    if parts.scheme == "http" and parts.hostname in _LOCAL_HOSTS:
        return
    raise ValueError(
        "The API URL must use https (plain http is only allowed for "
        f"localhost): {base_url}"
    )


def error_message(response: httpx.Response) -> str:
    """Build a readable message from a DRF error response."""
    try:
        data = response.json()
    except ValueError:
        data = None

    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])

        parts = []
        for field, messages in data.items():
            if isinstance(messages, (list, tuple)):
                messages = " ".join(str(m) for m in messages)
            parts.append(str(messages) if field == "non_field_errors"
                         else f"{field}: {messages}")
        if parts:
            return "; ".join(parts)

    return f"Request failed (HTTP {response.status_code})."


class ApiClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        require_safe_url(self.base_url)
        self.token: str | None = None
        self._http = httpx.AsyncClient(
            base_url=self.base_url + "/",
            transport=transport,
            timeout=timeout,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _request(
        self, method: str, path: str, *, json: dict | None = None
    ) -> httpx.Response:
        headers = {"Authorization": f"Token {self.token}"} if self.token else {}
        try:
            response = await self._http.request(
                method, path, json=json, headers=headers
            )
        except httpx.HTTPError as exc:
            raise ApiError(
                f"Cannot reach the server ({type(exc).__name__})."
            ) from exc
        finally:
            # Login also sets a Django session cookie. The backend tries
            # session auth first and then demands a CSRF token on POST/DELETE
            # ("CSRF Failed: CSRF token missing"). This client authenticates
            # with the token only, so it never keeps cookies.
            self._http.cookies.clear()

        if not response.is_success:
            raise ApiError(error_message(response), response.status_code)
        return response

    # --- authentication -------------------------------------------------

    async def login(self, username: str, password: str) -> User:
        """Log in, remember the token and return the logged-in user."""
        self.token = None
        response = await self._request(
            "POST",
            "auth/login/",
            json={"username": username, "password": password},
        )
        return await self._start_session(response)

    async def register(
        self, *, username: str, email: str, first_name: str, last_name: str,
        password1: str, password2: str,
    ) -> User:
        # Registration must not send a previous user's token.
        self.token = None
        response = await self._request("POST", "auth/registration/", json={
            "username": username, "email": email,
            "first_name": first_name, "last_name": last_name,
            "password1": password1, "password2": password2,
        })
        try:
            return await self._start_session(response)
        except ApiError as error:
            raise ApiError("Account created. Go back and log in.") from error

    async def _start_session(self, response: httpx.Response) -> User:
        # Login and registration both return a token used to fetch the profile.
        key = response.json().get("key")
        if not key:
            raise ApiError("Authentication response did not contain a token.")

        self.token = key
        try:
            return await self.me()
        except ApiError:
            self.token = None
            raise

    async def me(self) -> User:
        response = await self._request("GET", "auth/user/")
        return User.from_json(response.json())

    async def logout(self) -> None:
        """Revoke the token on the server. The local token is always cleared."""
        try:
            await self._request("POST", "auth/logout/", json={})
        except ApiError:
            pass
        finally:
            self.token = None

    # --- bikes ----------------------------------------------------------

    async def list_bikes(self) -> list[Bike]:
        response = await self._request("GET", "bikes/")
        return [Bike.from_json(item) for item in response.json()]

    async def create_bike(self, code: str, location: str) -> Bike:
        response = await self._request(
            "POST", "bikes/", json={"code": code, "location": location}
        )
        return Bike.from_json(response.json())

    async def rent_bike(self, bike_id: int) -> Bike:
        # The backend rejects a request body that is not empty ({}).
        response = await self._request("POST", f"bikes/{bike_id}/rent/", json={})
        return Bike.from_json(response.json())

    async def return_bike(self, bike_id: int) -> Bike:
        response = await self._request("POST", f"bikes/{bike_id}/return/", json={})
        return Bike.from_json(response.json())

    async def delete_bike(self, bike_id: int) -> None:
        await self._request("DELETE", f"bikes/{bike_id}/")
