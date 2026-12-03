# Bike Sharing — Frontend (Next.js GUI)

Web client of the bike-sharing project. It talks only to the Django REST API (`/api/v1/`); it never touches the database.

Stack: Next.js 16 (App Router, Turbopack), React 19, Tailwind CSS 4, daisyUI 5 (the only UI library used).

> Next.js 16 has breaking changes compared to older versions. Before writing code, read the docs shipped in `node_modules/next/dist/docs/` (see `AGENTS.md`).

## Setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The frontend **must** run on port 3000: the Django CORS allowlist only accepts `localhost:3000` and `127.0.0.1:3000`.

### Environment variables

`.env*` files are git-ignored: create your own `frontend/.env.local`.

| Variable | Default | Purpose |
|----------|---------|---------|
| `NEXT_PUBLIC_DJANGO_ADMIN_URL` | `http://127.0.0.1:8000/admin-uC45f5/` | Target of the "Django admin" button shown to staff users |

## Project structure

| Path | Content |
|------|---------|
| `app/layout.tsx` | Root layout with the header (navbar: logo, Login, Rentals) |
| `app/page.tsx` | Dynamic homepage (guest / customer / admin) |
| `app/login/page.tsx` | Login page |
| `app/rentals/page.tsx` | Rentals page |
| `app/_components/RentalPanel.tsx` | Bike table shared by the homepage and `/rentals` |
| `lib/auth.ts` | `useUser()` hook: reads the logged-in user from `sessionStorage` |

## Done so far

- [x] daisyUI 5 installed and enabled (`@plugin "daisyui"` in `app/globals.css`).
- [x] Header with logo (link to `/`) and two links: **Login** (`/login`) and **Rentals** (`/rentals`).
- [x] `/login`: centered card with username and password inputs and a submit button. The submit is blocked on purpose (no GET submit, so the password never ends up in the URL), but it is **not connected** to the backend yet.
- [x] Homepage `/` changes with the user:
  - guest: hero banner with a button to the login page;
  - customer: the rentals panel is shown right away;
  - admin (`isStaff`): rentals panel plus a **Django admin** button.
- [x] `/rentals`: empty bike table (columns Code, Location, Status, Actions) with a "No bikes to show yet." row.
- [x] `useUser()` in `lib/auth.ts`: returns `undefined` during the server render, `null` for a guest, `{ username, isStaff }` for a logged-in user (sessionStorage key `user`).

### Testing the three homepage states without the backend

Run in the browser console, then reload the page:

```js
sessionStorage.setItem("user", JSON.stringify({ username: "demo", isStaff: false })) // customer
sessionStorage.setItem("user", JSON.stringify({ username: "demo", isStaff: true }))  // admin
sessionStorage.removeItem("user")                                                    // guest
```

## TODO — frontend

- [ ] **API client** (one module): base URL from `NEXT_PUBLIC_API_BASE_URL` (e.g. `http://127.0.0.1:8000/api/v1`), `Authorization: Token <key>` header added in one place, readable messages for 400 (validation), 401 (session expired → logout and go to `/login`), 403 (not allowed), 409 (bike already rented / cannot be deleted).
- [ ] **Login**: `POST /api/v1/auth/login/` with `{ username, password }`; on success store token and user in `sessionStorage` and go to `/`; on error show a generic message in a daisyUI `alert` (never "user does not exist"); disable the button while the request runs.
  - The `storage` event does not fire in the same tab: after saving the user, notify `useUser()` (e.g. dispatch an event) or navigate so the page re-reads it.
  - Update the TODO comments in `app/login/page.tsx` and `lib/auth.ts`: they still mention `/api/v1/auth/token/`, but the backend uses `/api/v1/auth/login/`.
- [ ] **Logout**: button in the header (`POST /api/v1/auth/logout/`, then clear `sessionStorage`). Show **Login** only to guests.
- [ ] **Guard on `/rentals`**: redirect guests to `/login` (client-side, because the user lives in `sessionStorage`). This is UX only: the real protection is the backend.
- [ ] **Rentals table**: load bikes from `GET /api/v1/bikes/`; status badge; **Rent** button when `is_available`; **Return** button when `rented_by` is the current user or the user is staff; reload after each action and every 10–15 s.
- [ ] **Admin controls** (staff only): add-bike form (client hint for `^BK-[0-9]{3,6}$`, the backend still validates) and delete with confirmation. Hiding buttons is not authorization.
- [ ] **Security headers**: strict Content-Security-Policy in `next.config.ts` (mitigates XSS, important because the token is in `sessionStorage`). Never use `dangerouslySetInnerHTML`.
- [ ] **Template leftovers**: `app/globals.css` still has the create-next-app colors and the Arial font, which cover the daisyUI theme; `layout.tsx` still loads the Geist fonts and has the title "Create Next App"; unused SVGs in `public/`.
- [ ] **Decide**: do we need a registration page? The backend exposes `/api/v1/auth/registration/`, but the specification does not include it.

## TODO — waiting on the backend

- [ ] **Bike endpoints**: `backend/bikes/urls.py` is still empty. The GUI needs:

  | Method | Endpoint | Who | Expected result |
  |--------|----------|-----|-----------------|
  | GET | `/api/v1/bikes/` | authenticated | list with `id`, `code`, `location`, `is_available`, `rented_by` |
  | POST | `/api/v1/bikes/` | staff | 201, 400 on invalid code/location |
  | POST | `/api/v1/bikes/{id}/rent/` | authenticated | 200, 409 if already rented |
  | POST | `/api/v1/bikes/{id}/return/` | renter or staff | 200, 403 if not the renter |
  | DELETE | `/api/v1/bikes/{id}/` | staff | 204, 409 if currently rented |

- [ ] **Role of the user (`is_staff`)**: the GUI needs it to show the admin controls. Today `POST /api/v1/auth/login/` (dj-rest-auth) returns only `{ "key": "..." }`, and `GET /api/v1/auth/user/` by default returns `pk`, `username`, `email`, `first_name`, `last_name`, without `is_staff`. Needed: a custom `USER_DETAILS_SERIALIZER` (in `REST_AUTH` settings) that adds `is_staff` (read-only).
- [ ] **Permissions on bike views**: the default permission is `IsAdminUser`. The list/rent/return views must set `IsAuthenticated` (and the owner check for return), otherwise customers get 403.
- [ ] **`rented_by` format**: agree whether the list returns the user id or the username. The GUI must compare it with the logged-in user to show **Return**.
- [ ] **Login throttling** on `/api/v1/auth/login/`.
- [ ] **Demo data**: bike fixture and `seed_demo` command (one staff user, one customer), so everyone can test the GUI with the same data.
- [ ] **Admin URL**: final value of the Django admin path (planned to come from `ADMIN_URL` in `backend/.env`) to set in `NEXT_PUBLIC_DJANGO_ADMIN_URL`.
- [ ] **Specification**: rev 1.1 still lists `POST /api/v1/auth/token/`; the implemented endpoint is `/api/v1/auth/login/`. Align the document.
