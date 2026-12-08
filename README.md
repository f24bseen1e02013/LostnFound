# University Lost & Found Portal

Software Construction and Development project, The Islamia University of Bahawalpur.
Requirements: see [`docs/SRS.pdf`](docs/SRS.pdf).

## Stack
- Backend: FastAPI (Python) + SQLAlchemy
- Database: SQLite (development), PostgreSQL (deployment)
- Frontend: React + Bootstrap 5

## Team
| Member | Role |
|---|---|
| Moazzam Javed | Frontend |
| Sudais ur Rehman | Bootstrap / UI |
| Muneeb Khan | Backend |
| Muhammad Mubashir Nawaz | Database |
| Wajeeh ul Hassan | Testing / QA |
| Abdul Ahad | Documentation / Deployment |

## Run the backend
```
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
API docs open at http://127.0.0.1:8000/docs

## Git workflow
1. Never push directly to `main`.
2. Create a branch per task: `git checkout -b backend/auth`
3. Push the branch and open a Pull Request; a teammate reviews and merges.
4. Pull `main` often to avoid conflicts.
5. Never commit `.env` files, passwords or tokens.
