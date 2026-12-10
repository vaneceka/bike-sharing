# REST-Backend built with Django and Django REST Framework 

## Requirements
- Python 3.13+
- Poetry 2.x

## Setup

```bash
cd backend
poetry install
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
poetry run python manage.py runserver
```

- migrate because `db.sqlite3` is not in git everyone creates their own at the moment
- Poetry creates the virtual environment in `backend/.venv`. Select it as interpreter in your IDE
- When creating the superuser, don't use `admin` as username and use a generated password

### Local demo data

From the project root, run:

```bash
cd backend
poetry run python manage.py migrate
poetry run python manage.py seed_demo
```

It creates two available bikes and one bike rented by the demo customer.

| Username | Password | Role |
|----------|----------|------|
| `customer` | `customer` | Customer |
| `staff` | `staff` | Staff |

These credentials are for local development. Rerunning the command restores
the documented passwords for both demo accounts and preserves bike states.

## Project Structure

- `bikesharing_api/` - project config 
- `bikes/` - bikes app (model, views, urls)

## Useful URLs

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8000/swagger/ | Interactive API Documentation |
| http://127.0.0.1:8000/redoc/ | API Documentation |
| http://127.0.0.1:8000/api/v1/bikes/ | Bikes endpoint (not implemented yet) |


## Important to know
Frontend needs to run on port 3000 because CORS only allows localhost:3000 and 127.0.0.1:3000

At the beginning everyone is creating their own superuser and their own sqlitedb. Before we launch we will create a shared Database. 

## Token Authentification 

- API uses Token auth: Login -> log in (or register) to get a token, then send it in the header of every request:

- Authorization: Token your-token

Login-Example: 
```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "YOUR-USERNAME", "password": "YOUR-PW"}'
```

```bash
curl http://127.0.0.1:8000/api/v1/auth/user/ -H "Authorization: Token YOUR-TOKEN"
```

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/registration/` | POST | Create a new account (returns a token) |
| `/api/v1/auth/login/` | POST | Log in with username and password (returns a token) |
| `/api/v1/auth/logout/` | POST | Log out and delete the token |
| `/api/v1/auth/user/` | GET, PATCH | Show the logged-in user (incl. read-only `is_staff`) / update own name |
| `/api/v1/auth/password/change/` | POST | Change the password (logged in) |
| `/api/v1/auth/password/reset/` | POST | Request a password reset email |
| `/api/v1/auth/password/reset/confirm/` | POST | Set a new password with the reset link data |

### Permissions

The default permission is `IsAdminUser` (restrictive by default, see slides).
This means every view is **admin-only** unless it sets its own permissions.

When you create a new view, always set `permission_classes` explicitly, for example:

```python
from rest_framework import permissions

class BikeViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
```

Otherwise normal users get **403 Forbidden**. Don't test only with your superuser, because it is allowed to do everything.