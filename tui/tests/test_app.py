"""UI tests with Textual's Pilot. The API is the in-memory fake from conftest."""

import asyncio

import pytest
from textual.widgets import Button, DataTable, Input

from app import AddBikeScreen, BikesScreen, BikeSharingApp, ConfirmScreen, LoginScreen
from client import ApiClient


async def wait_for(pilot, predicate, timeout=3.0):
    """Poll until predicate() is true (handlers run asynchronously)."""
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not predicate():
        if loop.time() > end:
            raise AssertionError("timed out waiting for the UI")
        await pilot.pause(0.02)
    # Let freshly mounted widgets (e.g. the Header) finish setting up. A test
    # that ends instantly after a screen change can make Textual shut down
    # mid-mount and print an internal error (seen as WinError 6 on Windows).
    await pilot.pause(0.05)


async def log_in(app, pilot, username="customer", password="pw"):
    screen = app.screen
    assert isinstance(screen, LoginScreen)
    screen.query_one("#username", Input).value = username
    screen.query_one("#password", Input).value = password
    screen.query_one("#login", Button).press()


async def open_bikes(app, pilot, username="customer"):
    await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
    await log_in(app, pilot, username)
    await wait_for(
        pilot,
        lambda: isinstance(app.screen, BikesScreen) and app.screen.bikes,
    )
    return app.screen


def rows(screen):
    return screen.query_one("#bikes", DataTable).row_count


# --- login ------------------------------------------------------------------

async def test_starts_on_login_screen(app):
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))


async def test_successful_login_shows_bikes(app):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        assert app.user.username == "customer"
        assert len(screen.bikes) == 3
        assert rows(screen) == 3
        assert "3 bike(s) loaded" in screen.last_message


async def test_wrong_password_stays_on_login(app):
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
        await log_in(app, pilot, password="wrong")
        await wait_for(pilot, lambda: app.screen.last_error != "")

        assert isinstance(app.screen, LoginScreen)
        assert "Unable to log in" in app.screen.last_error
        assert app.screen.query_one("#password", Input).value == ""


async def test_empty_credentials_are_rejected_locally(app, fake_api):
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
        app.screen.query_one("#login", Button).press()
        await wait_for(pilot, lambda: app.screen.last_error != "")

        assert app.screen.last_error == "Enter username and password."
        assert fake_api.requests == []


async def test_enter_key_moves_to_password_then_logs_in(app):
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
        app.screen.query_one("#username", Input).value = "customer"
        app.screen.query_one("#password", Input).value = "pw"
        app.screen.query_one("#username", Input).focus()

        await pilot.press("enter")  # username -> focus password
        await pilot.press("enter")  # password -> log in
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))


async def test_server_offline_on_login(app, fake_api):
    fake_api.offline = True
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
        await log_in(app, pilot)
        await wait_for(pilot, lambda: app.screen.last_error != "")

        assert "Cannot reach the server" in app.screen.last_error


# --- renting and returning ---------------------------------------------------

async def test_rent_selected_bike(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        await pilot.press("r")  # first row = BK-001
        await wait_for(pilot, lambda: screen.last_message == "Rented BK-001.")

        assert fake_api.find(1)["rented_by"] == 1
        assert screen.bikes[0].is_available is False


async def test_rent_second_row_after_moving_cursor(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        await pilot.press("down", "r")
        await wait_for(pilot, lambda: screen.last_message == "Rented BK-002.")
        assert fake_api.find(2)["is_available"] is False


async def test_rent_already_rented_bike_shows_server_error(app):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        await pilot.press("down", "down", "r")  # BK-003 is already rented
        await wait_for(pilot, lambda: screen.last_message_is_error)

        assert screen.last_message == "Bike is already rented."


async def test_return_own_bike(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        await pilot.press("down", "down", "u")
        await wait_for(pilot, lambda: screen.last_message == "Returned BK-003.")

        assert fake_api.find(3)["is_available"] is True


async def test_return_available_bike_shows_server_error(app):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        await pilot.press("u")
        await wait_for(pilot, lambda: screen.last_message_is_error)

        assert screen.last_message == "Bike is not rented."


async def test_refresh_reloads_bikes(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)
        fake_api.bikes.append(
            {"id": 9, "code": "BK-009", "location": "Park",
             "is_available": True, "rented_by": None, "updated_at": ""}
        )

        await pilot.press("f5")
        await wait_for(pilot, lambda: len(screen.bikes) == 4)
        assert rows(screen) == 4


async def test_actions_without_any_bikes(app, fake_api):
    fake_api.bikes.clear()
    async with app.run_test() as pilot:
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
        await log_in(app, pilot, "staff")
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))
        screen = app.screen
        await wait_for(pilot, lambda: "loaded" in screen.last_message)

        for key in ("r", "u", "d"):
            screen.last_message = ""
            await pilot.press(key)
            await wait_for(pilot, lambda: screen.last_message != "")
            assert screen.last_message == "No bike selected."


# --- staff actions -----------------------------------------------------------

async def test_staff_adds_a_bike(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")

        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        form = app.screen
        form.query_one("#code", Input).value = "BK-777"
        form.query_one("#location", Input).value = "Harbour"
        form.query_one("#add", Button).press()

        await wait_for(pilot, lambda: screen.last_message == "Created BK-777.")
        assert isinstance(app.screen, BikesScreen)
        assert any(b["code"] == "BK-777" for b in fake_api.bikes)
        assert rows(screen) == 4


async def test_add_form_requires_both_fields(app, fake_api):
    async with app.run_test() as pilot:
        await open_bikes(app, pilot, "staff")
        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        form = app.screen
        form.query_one("#code", Input).value = "BK-777"

        form.query_one("#add", Button).press()
        await pilot.pause(0.1)

        assert isinstance(app.screen, AddBikeScreen)  # still open
        assert len(fake_api.bikes) == 3


async def test_add_form_enter_moves_between_fields_and_submits(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")
        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        form = app.screen
        form.query_one("#code", Input).value = "BK-555"
        form.query_one("#location", Input).value = "Mall"

        await pilot.press("enter")  # code -> location
        await pilot.press("enter")  # location -> submit
        await wait_for(pilot, lambda: screen.last_message == "Created BK-555.")


async def test_add_form_cancel_button_and_escape(app, fake_api):
    async with app.run_test() as pilot:
        await open_bikes(app, pilot, "staff")

        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        app.screen.query_one("#cancel", Button).press()
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))

        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        await pilot.press("escape")
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))

        assert len(fake_api.bikes) == 3


async def test_add_with_invalid_code_shows_server_error(app):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")
        await pilot.press("a")
        await wait_for(pilot, lambda: isinstance(app.screen, AddBikeScreen))
        form = app.screen
        form.query_one("#code", Input).value = "bad"
        form.query_one("#location", Input).value = "Park"
        form.query_one("#add", Button).press()

        await wait_for(pilot, lambda: screen.last_message_is_error)
        assert screen.last_message == "code: Invalid bike code format."


async def test_staff_deletes_a_bike_after_confirmation(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")

        await pilot.press("d")
        await wait_for(pilot, lambda: isinstance(app.screen, ConfirmScreen))
        await pilot.press("y")

        await wait_for(pilot, lambda: screen.last_message == "Deleted BK-001.")
        assert fake_api.find(1) is None
        assert rows(screen) == 2


async def test_delete_confirm_with_button(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")
        await pilot.press("d")
        await wait_for(pilot, lambda: isinstance(app.screen, ConfirmScreen))
        app.screen.query_one("#yes", Button).press()
        await wait_for(pilot, lambda: screen.last_message == "Deleted BK-001.")


@pytest.mark.parametrize("answer", ["n", "escape"])
async def test_delete_can_be_cancelled(app, fake_api, answer):
    async with app.run_test() as pilot:
        await open_bikes(app, pilot, "staff")

        await pilot.press("d")
        await wait_for(pilot, lambda: isinstance(app.screen, ConfirmScreen))
        await pilot.press(answer)
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))

        assert fake_api.find(1) is not None


async def test_delete_no_button(app, fake_api):
    async with app.run_test() as pilot:
        await open_bikes(app, pilot, "staff")
        await pilot.press("d")
        await wait_for(pilot, lambda: isinstance(app.screen, ConfirmScreen))
        app.screen.query_one("#no", Button).press()
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen))
        assert fake_api.find(1) is not None


async def test_delete_rented_bike_shows_server_error(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot, "staff")

        await pilot.press("down", "down", "d")
        await wait_for(pilot, lambda: isinstance(app.screen, ConfirmScreen))
        await pilot.press("y")

        await wait_for(pilot, lambda: screen.last_message_is_error)
        assert screen.last_message == "Cannot delete a rented or missing bike."
        assert fake_api.find(3) is not None


async def test_customer_cannot_open_staff_actions(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)

        for key in ("a", "d"):
            screen.last_message = ""
            await pilot.press(key)
            await wait_for(pilot, lambda: screen.last_message != "")
            assert screen.last_message == "Only staff can do this."
            assert isinstance(app.screen, BikesScreen)

        assert len(fake_api.bikes) == 3


# --- display -----------------------------------------------------------------

async def test_status_cells(app):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)
        available, _, rented_by_me = screen.bikes[0], screen.bikes[1], screen.bikes[2]

        assert screen.status_cell(available).plain == "Available"
        assert screen.status_cell(rented_by_me).plain == "Rented by you"

        other = rented_by_me.__class__(
            id=4, code="BK-004", location="X", is_available=False, rented_by=7
        )
        assert screen.status_cell(other).plain == "Rented"

        app.user = app.user.__class__(pk=2, username="staff", is_staff=True)
        assert screen.status_cell(other).plain == "Rented (user 7)"

        named = other.__class__(
            id=5, code="BK-005", location="X", is_available=False,
            rented_by=7, rented_by_name="Pepik Vomacka",
        )
        assert screen.status_cell(named).plain == "Rented (Pepik Vomacka)"


# --- session handling ----------------------------------------------------------

async def test_logout_returns_to_login_and_revokes_token(app, fake_api):
    async with app.run_test() as pilot:
        await open_bikes(app, pilot)

        await pilot.press("l")
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))

        assert app.user is None
        assert app.client.token is None
        assert fake_api.tokens == {}


async def test_expired_session_sends_user_back_to_login(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)
        fake_api.force_status = 401

        await pilot.press("f5")
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))

        assert "Session expired" in app.screen.last_error
        assert app.user is None


async def test_server_error_while_loading_is_shown(app, fake_api):
    async with app.run_test() as pilot:
        screen = await open_bikes(app, pilot)
        fake_api.offline = True

        await pilot.press("f5")
        await wait_for(pilot, lambda: screen.last_message_is_error)
        assert "Cannot reach the server" in screen.last_message


# --- app wiring ----------------------------------------------------------------

def test_app_builds_its_own_client_from_env(monkeypatch):
    monkeypatch.setenv("BIKESHARING_API_URL", "https://bikes.example.com/api/v1")
    assert BikeSharingApp().client.base_url == "https://bikes.example.com/api/v1"


def test_app_uses_default_url_without_env(monkeypatch):
    monkeypatch.delenv("BIKESHARING_API_URL", raising=False)
    assert BikeSharingApp().client.base_url == "http://127.0.0.1:8000/api/v1"


def test_main_exits_on_unsafe_url(monkeypatch):
    import app as app_module

    monkeypatch.setenv("BIKESHARING_API_URL", "http://example.com/api/v1")
    with pytest.raises(SystemExit) as exit_info:
        app_module.main()
    assert "https" in str(exit_info.value)


def test_main_runs_the_app(monkeypatch):
    import app as app_module

    ran = []
    monkeypatch.setattr(BikeSharingApp, "run", lambda self: ran.append(True))
    monkeypatch.delenv("BIKESHARING_API_URL", raising=False)
    app_module.main()
    assert ran == [True]

async def test_register(app, fake_api):
    async with app.run_test() as pilot:
        await pilot.click("#register")
        screen = app.screen
        for key, value in {
            "first_name": "Adam", "last_name": "Novák", "username": "rider",
            "email": "rider@example.com", "password1": "Example123!",
            "password2": "different",
        }.items():
            screen.query_one("#" + key, Input).value = value
        screen.query_one("#submit", Button).press()
        await pilot.pause()
        # Mismatched passwords should be rejected before contacting the API.
        assert not fake_api.requests
        assert not screen.query_one("#password1", Input).value
        for key in ("password1", "password2"):
            screen.query_one("#" + key, Input).value = "Example123!"
        screen.query_one("#password2", Input).focus()
        await pilot.press("enter")
        await wait_for(pilot, lambda: isinstance(app.screen, BikesScreen) and app.screen.bikes)
        assert app.user.username == "rider"
        assert not app.user.is_staff


async def test_cancel_registration(app):
    async with app.run_test() as pilot:
        await pilot.click("#register")
        await pilot.press("escape")
        await wait_for(pilot, lambda: isinstance(app.screen, LoginScreen))
