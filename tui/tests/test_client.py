import httpx
import pytest

from client import ApiClient, ApiError, Bike, User, error_message, require_safe_url
from conftest import BASE


async def test_login_stores_token_and_returns_user(client, fake_api):
    user = await client.login("staff", "pw")

    assert user == User(pk=2, username="staff", is_staff=True)
    assert client.token == "token-staff"
    assert fake_api.requests == [("POST", "/auth/login/"), ("GET", "/auth/user/")]


async def test_login_does_not_send_an_old_token(fake_api):
    seen = []

    def handler(request):
        seen.append(request.headers.get("Authorization"))
        return fake_api(request)

    client = ApiClient(BASE, transport=httpx.MockTransport(handler))
    client.token = "stale"
    await client.login("customer", "pw")

    assert seen[0] is None  # login request has no Authorization header
    assert seen[1] == "Token token-customer"


async def test_login_wrong_password(client):
    with pytest.raises(ApiError) as error:
        await client.login("customer", "wrong")

    assert "Unable to log in" in str(error.value)
    assert error.value.status_code == 400
    assert client.token is None


async def test_login_without_token_in_response():
    client = ApiClient(
        BASE, transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))
    )
    with pytest.raises(ApiError, match="did not contain a token"):
        await client.login("a", "b")


async def test_login_clears_token_when_user_lookup_fails():
    def handler(request):
        if request.url.path.endswith("/auth/login/"):
            return httpx.Response(200, json={"key": "abc"})
        return httpx.Response(500)

    client = ApiClient(BASE, transport=httpx.MockTransport(handler))
    with pytest.raises(ApiError):
        await client.login("a", "b")
    assert client.token is None


async def test_logout_revokes_token(client, fake_api):
    await client.login("customer", "pw")
    await client.logout()

    assert client.token is None
    assert fake_api.tokens == {}


async def test_logout_clears_token_even_if_server_fails(client, fake_api):
    await client.login("customer", "pw")
    fake_api.offline = True
    await client.logout()

    assert client.token is None


async def test_session_cookie_from_login_is_never_sent_back(client, fake_api):
    # Regression: sending the session cookie made the backend answer
    # "CSRF Failed: CSRF token missing." for POST and DELETE.
    await client.login("customer", "pw")
    await client.list_bikes()
    await client.rent_bike(1)

    assert all(header is None for header in fake_api.cookie_headers)


async def test_list_bikes(client):
    await client.login("customer", "pw")
    bikes = await client.list_bikes()

    assert [b.code for b in bikes] == ["BK-001", "BK-002", "BK-003"]
    assert bikes[0] == Bike(
        id=1, code="BK-001", location="University", is_available=True,
        rented_by=None, updated_at="2026-01-01T00:00:00Z",
    )
    assert bikes[2].rented_by == 1


async def test_staff_list_includes_renter_name(client):
    await client.login("staff", "pw")
    bikes = await client.list_bikes()
    assert bikes[2].rented_by == 1
    assert bikes[2].rented_by_name == "customer"
    assert bikes[0].rented_by_name is None


async def test_customer_list_has_no_renter_name(client):
    await client.login("customer", "pw")
    bikes = await client.list_bikes()
    assert all(b.rented_by_name is None for b in bikes)


async def test_requests_without_login_get_401(client):
    with pytest.raises(ApiError) as error:
        await client.list_bikes()
    assert error.value.status_code == 401


async def test_create_bike(client, fake_api):
    await client.login("staff", "pw")
    bike = await client.create_bike("BK-123", "Park")

    assert bike.code == "BK-123"
    assert bike.is_available is True
    assert any(b["code"] == "BK-123" for b in fake_api.bikes)


async def test_create_bike_validation_error_is_readable(client):
    await client.login("staff", "pw")
    with pytest.raises(ApiError) as error:
        await client.create_bike("nope", "Park")

    assert str(error.value) == "code: Invalid bike code format."
    assert error.value.status_code == 400


async def test_create_bike_forbidden_for_customer(client):
    await client.login("customer", "pw")
    with pytest.raises(ApiError) as error:
        await client.create_bike("BK-123", "Park")
    assert error.value.status_code == 403


async def test_rent_sends_empty_json_object(fake_api):
    bodies = []

    def handler(request):
        bodies.append(request.content)
        return fake_api(request)

    client = ApiClient(BASE, transport=httpx.MockTransport(handler))
    await client.login("customer", "pw")
    bike = await client.rent_bike(1)

    assert bike.is_available is False
    assert bike.rented_by == 1
    assert bodies[-1] == b"{}"  # the backend rejects any non-empty body


async def test_rent_already_rented_is_409(client):
    await client.login("customer", "pw")
    with pytest.raises(ApiError) as error:
        await client.rent_bike(3)

    assert str(error.value) == "Bike is already rented."
    assert error.value.status_code == 409


async def test_return_own_bike(client):
    await client.login("customer", "pw")
    bike = await client.return_bike(3)
    assert bike.is_available is True


async def test_return_someone_elses_bike_is_403(client, fake_api):
    fake_api.users["other"] = ("pw", 9, False)
    await client.login("other", "pw")
    with pytest.raises(ApiError) as error:
        await client.return_bike(3)
    assert error.value.status_code == 403


async def test_delete_bike(client, fake_api):
    await client.login("staff", "pw")
    await client.delete_bike(1)
    assert fake_api.find(1) is None


async def test_delete_rented_bike_is_409(client):
    await client.login("staff", "pw")
    with pytest.raises(ApiError) as error:
        await client.delete_bike(3)
    assert error.value.status_code == 409


async def test_network_error_becomes_api_error(client, fake_api):
    fake_api.offline = True
    with pytest.raises(ApiError, match="Cannot reach the server") as error:
        await client.login("customer", "pw")
    assert error.value.status_code is None


async def test_aclose(client):
    await client.aclose()


# --- pure helpers -----------------------------------------------------------

def make_response(status, **kwargs):
    return httpx.Response(status, **kwargs)


def test_error_message_detail():
    assert error_message(make_response(403, json={"detail": "No."})) == "No."


def test_error_message_field_list_and_non_field():
    response = make_response(
        400, json={"code": ["a", "b"], "non_field_errors": ["Bad."]}
    )
    assert error_message(response) == "code: a b; Bad."


def test_error_message_non_json_body():
    response = make_response(500, text="<html>boom</html>")
    assert error_message(response) == "Request failed (HTTP 500)."


def test_error_message_json_that_is_not_an_object():
    assert error_message(make_response(500, json=["x"])) == "Request failed (HTTP 500)."


def test_error_message_empty_object():
    assert error_message(make_response(400, json={})) == "Request failed (HTTP 400)."


@pytest.mark.parametrize("url", [
    "https://example.com/api/v1",
    "http://localhost:8000/api/v1",
    "http://127.0.0.1:8000/api/v1",
])
def test_safe_urls_are_accepted(url):
    require_safe_url(url)


@pytest.mark.parametrize("url", [
    "http://example.com/api/v1",
    "ftp://localhost/api",
    "example.com",
])
def test_unsafe_urls_are_rejected(url):
    with pytest.raises(ValueError):
        require_safe_url(url)


def test_client_constructor_rejects_unsafe_url():
    with pytest.raises(ValueError):
        ApiClient("http://example.com/api/v1")


def test_user_defaults_to_not_staff():
    assert User.from_json({"pk": 1, "username": "x"}).is_staff is False
