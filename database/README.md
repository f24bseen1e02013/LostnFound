# Database

PostgreSQL schema for the portal. Owner: Muhammad Mubashir Nawaz.

| File | Purpose |
|---|---|
| `schema.sql` | Creates enums, tables, constraints and indexes |
| `seed.sql` | Sample data for development |
| `queries.sql` | Example queries for search, claims and the admin dashboard |
| `ER_DIAGRAM.md` | Entity relationship diagram and rules |

## Setup
```
createdb lostfound
psql -d lostfound -f database/schema.sql
psql -d lostfound -f database/seed.sql
```
Then set `DATABASE_URL=postgresql://user:password@localhost/lostfound` in `backend/.env`
(add `psycopg2-binary` to `backend/requirements.txt`).
`schema.sql` must stay in sync with `backend/app/models.py`.
