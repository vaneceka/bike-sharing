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

- migrate because `db.sqlite3` is not in git everyone creates their own at the momemt
- Poetry creates the virtual environment in `backend/.venv`. Select it as interpreter in your IDE
- When creating the superuser, don't use `admin` as username and use a generated password

## Project Structure

- bikesharing_api/ - project config 
- bikes/ - bikes app (model, views, urls)

## Useful URLs

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8000/swagger/ | Interactive API Documentation |
| http://127.0.0.1:8000/redoc/ | API Documentation |
| http://127.0.0.1:8000/api/v1/bikes/ | Bikes endpoint (not implemented yet) |


## Important to know
Frontend needs to run on port 3000 because CORS only allows localhost:3000 und 127.0.0.1:3000

At the beginning everyone is creating their own superuser and their own sqlitedb. Before we launch we will create a shared Database. 

## Token Authentification 

Working on it coming soon