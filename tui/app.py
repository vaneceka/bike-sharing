"""Terminal UI for the Bike Sharing API (Textual).

Screens
-------
LoginScreen   username / password -> token
RegisterScreen  create an account and sign in
BikesScreen   table of bikes with rent / return / add / delete actions
AddBikeScreen modal form to create a bike (staff only)
ConfirmScreen modal yes/no question (used before deleting)

All rules are enforced by the backend. The TUI only shows what the server
answers, so for example a normal user pressing "a" or "d" is stopped here
for convenience, but the server would reject the request with 403 anyway.
"""

from __future__ import annotations

import os

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label

from client import DEFAULT_BASE_URL, ApiClient, ApiError, Bike, User


class LoginScreen(Screen):
    DEFAULT_CSS = """
    LoginScreen { align: center middle; }
    #login-box {
        width: 50; height: auto;
        border: round $primary; padding: 1 2;
    }
    #login-box Button { margin-top: 1; width: 100%; }
    #login-error { color: $error; height: auto; margin-top: 1; }
    """

    def __init__(self, notice: str = "") -> None:
        super().__init__()
        self.notice = notice
        self.last_error = notice

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="login-box"):
            yield Label("Bike Sharing - log in")
            yield Input(placeholder="Username", id="username")
            yield Input(placeholder="Password", password=True, id="password")
            yield Button("Log in", id="login", variant="primary")
            yield Button("Register", id="register")
            yield Label(self.notice, id="login-error")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#username", Input).focus()

    def show_error(self, message: str) -> None:
        self.last_error = message
        self.query_one("#login-error", Label).update(message)

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "username":
            self.query_one("#password", Input).focus()
        else:
            await self.do_login()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "register":
            self.app.switch_screen(RegisterScreen())
        elif event.button.id == "login":
            await self.do_login()

    async def do_login(self) -> None:
        username = self.query_one("#username", Input).value.strip()
        password_input = self.query_one("#password", Input)
        password = password_input.value

        if not username or not password:
            self.show_error("Enter username and password.")
            return

        self.show_error("")
        try:
            user = await self.app.client.login(username, password)
        except ApiError as error:
            password_input.value = ""
            self.show_error(str(error))
            return

        self.app.user = user
        self.app.switch_screen(BikesScreen())


class RegisterScreen(Screen):
    BINDINGS = [("escape", "back", "Back to login")]
    DEFAULT_CSS = """
    RegisterScreen { align: center middle; }
    #register-box {
        width: 54; max-width: 100%; height: auto; max-height: 100%;
        border: round $primary; padding: 0 2;
    }
    #register-box Horizontal { height: 3; }
    #register-box Button { width: 1fr; min-width: 0; }
    #register-error { color: $error; height: auto; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll(id="register-box"):
            yield Label("Create an account")
            yield Input(placeholder="First name", id="first_name", max_length=150)
            yield Input(placeholder="Last name", id="last_name", max_length=150)
            yield Input(placeholder="Username", id="username", max_length=150)
            yield Input(placeholder="Email", id="email", max_length=254)
            yield Input(placeholder="Password", password=True, id="password1")
            yield Input(placeholder="Repeat password", password=True, id="password2")
            yield Label("", id="register-error")
            with Horizontal():
                yield Button("Back", id="back")
                yield Button("Register", id="submit", variant="primary")
        yield Footer()

    def action_back(self) -> None:
        self.app.switch_screen(LoginScreen())

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        # Enter moves to the next field or submits the form from the last field.
        if event.input.id == "password2":
            await self.register()
        else:
            self.focus_next()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        # Back returns to login. Register submits the form.
        if event.button.id == "back":
            self.action_back()
        elif event.button.id == "submit":
            await self.register()

    async def register(self) -> None:
        # Input IDs match the API fields. Spaces in passwords must be preserved.
        fields = {}
        for field in self.query(Input):
            if field.password:
                fields[field.id] = field.value
            else:
                fields[field.id] = field.value.strip()
        error_label = self.query_one("#register-error", Label)
        if not all(fields.values()):
            error_label.update("Fill in all fields.")
        elif fields["password1"] != fields["password2"]:
            error_label.update("Passwords do not match.")
        else:
            try:
                self.app.user = await self.app.client.register(**fields)
            except ApiError as error:
                error_label.update(Text(str(error)))
            else:
                self.app.switch_screen(BikesScreen())
                return
        # Keep the other fields so the user only needs to retype passwords.
        for field in self.query(Input):
            if field.password:
                field.value = ""
        error_label.call_after_refresh(error_label.scroll_visible)


class AddBikeScreen(ModalScreen):
    """Form that returns ``(code, location)`` or ``None`` when cancelled."""

    DEFAULT_CSS = """
    AddBikeScreen { align: center middle; }
    #add-dialog {
        width: 50; height: auto;
        border: thick $primary; background: $surface; padding: 1 2;
    }
    #add-buttons { height: auto; margin-top: 1; }
    #add-buttons Button { margin-right: 2; }
    #add-error { color: $error; height: auto; }
    """

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="add-dialog"):
            yield Label("Add a new bike")
            yield Input(placeholder="Code, e.g. BK-123", max_length=16, id="code")
            yield Input(placeholder="Location", max_length=100, id="location")
            yield Label("", id="add-error")
            with Horizontal(id="add-buttons"):
                yield Button("Add", id="add", variant="primary")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#code", Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

    def submit(self) -> None:
        code = self.query_one("#code", Input).value.strip()
        location = self.query_one("#location", Input).value.strip()
        if not code or not location:
            self.query_one("#add-error", Label).update(
                "Code and location are required."
            )
            return
        self.dismiss((code, location))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "code":
            self.query_one("#location", Input).focus()
        else:
            self.submit()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add":
            self.submit()
        else:
            self.dismiss(None)


class ConfirmScreen(ModalScreen):
    """Yes/no dialog that returns ``True`` or ``False``."""

    DEFAULT_CSS = """
    ConfirmScreen { align: center middle; }
    #confirm-dialog {
        width: 50; height: auto;
        border: thick $warning; background: $surface; padding: 1 2;
    }
    #confirm-buttons { height: auto; margin-top: 1; }
    #confirm-buttons Button { margin-right: 2; }
    """

    BINDINGS = [
        Binding("y", "answer(True)", "Yes"),
        Binding("n,escape", "answer(False)", "No"),
    ]

    def __init__(self, question: str) -> None:
        super().__init__()
        self.question = question

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm-dialog"):
            yield Label(self.question)
            with Horizontal(id="confirm-buttons"):
                yield Button("Yes (y)", id="yes", variant="error")
                yield Button("No (n)", id="no")

    def action_answer(self, answer: bool) -> None:
        self.dismiss(answer)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")


class BikesScreen(Screen):
    BINDINGS = [
        Binding("r", "rent", "Rent"),
        Binding("u", "return_bike", "Return"),
        Binding("a", "add_bike", "Add (staff)"),
        Binding("d", "delete_bike", "Delete (staff)"),
        Binding("f5", "refresh", "Refresh"),
        Binding("l", "logout", "Log out"),
        Binding("q", "app.quit", "Quit"),
    ]

    DEFAULT_CSS = """
    #whoami { padding: 0 1; }
    #status { padding: 0 1; height: auto; }
    #status.error { color: $error; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.bikes: list[Bike] = []
        self.last_message = ""
        self.last_message_is_error = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("", id="whoami")
        yield DataTable(id="bikes", cursor_type="row", zebra_stripes=True)
        yield Label("", id="status")
        yield Footer()

    async def on_mount(self) -> None:
        user = self.app.user
        if user is not None:
            role = "staff" if user.is_staff else "customer"
            self.query_one("#whoami", Label).update(
                f"Logged in as {user.username} ({role})"
            )
        self.query_one("#bikes", DataTable).add_columns(
            "ID", "Code", "Location", "Status"
        )
        await self.load_bikes()

    # --- helpers --------------------------------------------------------

    def say(self, message: str, error: bool = False) -> None:
        self.last_message = message
        self.last_message_is_error = error
        status = self.query_one("#status", Label)
        status.update(message)
        status.set_class(error, "error")

    def status_cell(self, bike: Bike) -> Text:
        if bike.is_available:
            return Text("Available", style="green")
        user = self.app.user
        if user is not None and bike.rented_by == user.pk:
            return Text("Rented by you", style="yellow")
        if user is not None and user.is_staff and bike.rented_by is not None:
            renter = bike.rented_by_name or f"user {bike.rented_by}"
            return Text(f"Rented ({renter})", style="red")
        return Text("Rented", style="red")

    def selected_bike(self) -> Bike | None:
        row = self.query_one("#bikes", DataTable).cursor_row
        if 0 <= row < len(self.bikes):
            return self.bikes[row]
        return None

    def render_table(self) -> None:
        table = self.query_one("#bikes", DataTable)
        previous_row = table.cursor_row
        table.clear()
        for bike in self.bikes:
            table.add_row(
                str(bike.id), bike.code, bike.location, self.status_cell(bike)
            )
        if self.bikes:
            table.move_cursor(row=min(previous_row, len(self.bikes) - 1))

    async def load_bikes(self, announce: bool = True) -> None:
        try:
            self.bikes = await self.app.client.list_bikes()
        except ApiError as error:
            self.handle_error(error)
            return
        self.render_table()
        if announce:
            self.say(f"{len(self.bikes)} bike(s) loaded.")

    def handle_error(self, error: ApiError) -> None:
        if error.status_code == 401:
            self.app.user = None
            self.app.client.token = None
            self.app.switch_screen(
                LoginScreen("Session expired. Please log in again.")
            )
            return
        self.say(str(error), error=True)

    async def run_action(self, call, success: str) -> None:
        """Run an API call, show the result and reload the table."""
        try:
            await call
        except ApiError as error:
            self.handle_error(error)
            return
        self.say(success)
        await self.load_bikes(announce=False)

    def require_staff(self) -> bool:
        user = self.app.user
        if user is None or not user.is_staff:
            self.say("Only staff can do this.", error=True)
            return False
        return True

    # --- actions --------------------------------------------------------

    async def action_refresh(self) -> None:
        await self.load_bikes()

    async def action_rent(self) -> None:
        bike = self.selected_bike()
        if bike is None:
            self.say("No bike selected.", error=True)
            return
        await self.run_action(
            self.app.client.rent_bike(bike.id), f"Rented {bike.code}."
        )

    async def action_return_bike(self) -> None:
        bike = self.selected_bike()
        if bike is None:
            self.say("No bike selected.", error=True)
            return
        await self.run_action(
            self.app.client.return_bike(bike.id), f"Returned {bike.code}."
        )

    def action_add_bike(self) -> None:
        if not self.require_staff():
            return
        self.app.push_screen(AddBikeScreen(), self.on_add_result)

    async def on_add_result(self, result: tuple[str, str] | None) -> None:
        if result is None:
            return
        code, location = result
        await self.run_action(
            self.app.client.create_bike(code, location), f"Created {code}."
        )

    def action_delete_bike(self) -> None:
        if not self.require_staff():
            return
        bike = self.selected_bike()
        if bike is None:
            self.say("No bike selected.", error=True)
            return

        async def on_answer(confirmed: bool | None) -> None:
            if confirmed:
                await self.run_action(
                    self.app.client.delete_bike(bike.id), f"Deleted {bike.code}."
                )

        self.app.push_screen(ConfirmScreen(f"Delete bike {bike.code}?"), on_answer)

    async def action_logout(self) -> None:
        await self.app.client.logout()
        self.app.user = None
        self.app.switch_screen(LoginScreen())


class BikeSharingApp(App):
    TITLE = "Bike Sharing"

    def __init__(
        self, client: ApiClient | None = None, base_url: str | None = None
    ) -> None:
        super().__init__()
        self.client = client or ApiClient(
            base_url or os.environ.get("BIKESHARING_API_URL", DEFAULT_BASE_URL)
        )
        self.user: User | None = None

    def on_mount(self) -> None:
        self.push_screen(LoginScreen())

    async def on_unmount(self) -> None:
        await self.client.aclose()


def main() -> None:
    try:
        app = BikeSharingApp()
    except ValueError as error:  # unsafe API URL (plain http to a remote host)
        raise SystemExit(f"Error: {error}") from error
    app.run()


if __name__ == "__main__":
    main()
