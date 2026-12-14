# Terminal client (TUI) built with Textual + httpx

Talks to the Django REST backend only through its API. No business logic lives here.

## Requirements
- Python 3.13+
- Poetry 2.x
- Backend running on http://127.0.0.1:8000 (see `backend/README.md`, run `seed_demo` for test users)

## Setup & run

```bash
cd tui
poetry install
poetry run python app.py
```

Use another server with `BIKESHARING_API_URL`, for example:

```bash
BIKESHARING_API_URL=https://bikes.example.com/api/v1 poetry run python app.py
```

Plain `http://` is only accepted for `localhost` / `127.0.0.1`, so credentials are never sent unencrypted to a remote host.

## Registration

Choose **Register** on the login screen. Enter your first and last name,
username, email and password twice. Press Enter in the last field to create
your account and open the bike list. Escape returns to login.

## Keys

| Key | Action | Who |
|-----|--------|-----|
| ↑ / ↓ | select a bike | everyone |
| `r` | rent selected bike | everyone |
| `u` | return selected bike | renter or staff |
| `a` | add a bike (form) | staff |
| `d` | delete selected bike (asks first) | staff |
| `F5` | refresh list | everyone |
| `l` | log out (revokes the token) | everyone |
| `q` | quit | everyone |

Demo users from `seed_demo`: `customer` / `customer`, `staff` / `staff`.

## Files

- `client.py` - async `httpx` wrapper (`ApiClient`), turns HTTP errors into `ApiError`
- `app.py` - Textual screens: login, bike table, add-bike form, delete confirmation
- `tests/` - `httpx.MockTransport` tests for the client, Textual Pilot tests for the UI

## Tests

```bash
poetry run pytest --cov=. --cov-branch --cov-report=term-missing
```

The UI tests run against an in-memory fake of the API (`tests/conftest.py`), so the Django server is not needed.

## Notes

- The API uses DRF `TokenAuthentication`, so the header is `Authorization: Token <key>` (not `Bearer`).
- The token is kept in memory only and is never written to disk.
- DRF's token model has one token per user. Logging out in the TUI revokes that token, which also logs the same user out of the web frontend.
