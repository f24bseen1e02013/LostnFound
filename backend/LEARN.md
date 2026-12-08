# Learn FastAPI with this project

Read the code in this order. Each file has a numbered LESSON in its header comment.

| # | File | Concept |
|---|---|---|
| 1-2 | `app/security.py` | Password hashing (bcrypt), JWT tokens |
| 3 | `app/schemas.py` | Pydantic: validation in, filtered data out |
| 4 | `app/deps.py` | Dependency injection (`Depends`), current user, role check |
| 5 | `app/routers/auth.py` | Endpoints: path, method, body, status codes |
| 6 | `app/routers/admin.py` | Protecting a route by role |
| 9-11 | `app/routers/reports.py` | Query parameters, building a search query, business rules |
| 12 | `app/uploads.py`, `app/routers/images.py` | Safe file uploads: magic bytes, size limits, random names |
| 13-14 | `app/routers/claims.py`, `notifications.py` | Workflows with states, one commit for many changes, privacy |
| 6, 15 | `app/routers/admin.py`, `dashboard.py` | Admin tools, COUNT queries for dashboards, audit-log activity view |
| - | `app/routers/feedback.py` | Eligibility rules, unique constraints, one-time corrections |
| 7 | `app/main.py` | App setup, routers, CORS, startup |
| 8 | `tests/` | Testing with `TestClient` and a throw-away database |

## Try it
```
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest                                               # all tests should pass
cp .env.example .env
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs, then:
1. `POST /auth/register` -> "Try it out" -> send a student.
2. Click **Authorize** (top right), log in with that email and password.
3. `GET /auth/me` now works. Without logging in it returns 401.
4. `python create_admin.py`, authorize as the admin, call `GET /admin/users`.

## Exercises (do these next, in order)
1. Add `full_name` change: `PATCH /auth/me` (new schema `UserUpdate`).
2. (Done: reports with search, filters and paging. Read `routers/reports.py` and its tests.)
3. Add a filter `?mine=true&status=closed` test of your own, then add `GET /reports/stats` (counts per type).
4. Add `POST /reports/{id}/claims`, then admin `PATCH /claims/{id}` to approve or reject.
5. Write a test for each new endpoint before moving on.

Handy reference: https://fastapi.tiangolo.com/tutorial/
