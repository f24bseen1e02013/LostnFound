# Frontend (React + Bootstrap 5)

Owners: Moazzam Javed (React logic and API), Sudais ur Rehman (Bootstrap and UI/themes).

## Run it
Needs Node 18+ and the backend running on port 8000 (`uvicorn app.main:app --reload` inside `backend/`).

```
cd frontend
npm install
copy .env.example .env      (macOS/Linux: cp .env.example .env)
npm run dev                 # http://localhost:5173
```

## Layout
| Path | What | Owner |
|---|---|---|
| `src/api.js` | every backend call, token handling, upload with progress, auth'd image fetch | Moazzam |
| `src/auth.jsx`, `router.jsx`, `hooks.js` | login state, tiny hash router (`#/path`), data-loading hook | Moazzam |
| `src/pages/*` | screens (browse, report, claims, notifications, feedback, admin) | Moazzam |
| `src/components/*` | navbar, cards, forms, modal, badges | Sudais |
| `src/theme/tokens.css` | semantic design tokens, one block per theme | Sudais |
| `src/theme/components.css` | Bootstrap restyled using only tokens, plus per-theme structure | Sudais |
| `src/theme/themes.js` | list of themes (id, name, description) | Sudais |

## Themes
Modern Dark (default), Clean Light, Midnight, Classic, Terminal. Pick one under **Appearance**; it applies immediately and is saved in `localStorage` (`lf-theme`). `index.html` sets it before first paint, falling back to Modern Dark.

Add a theme: copy a `[data-theme="..."]` block in `tokens.css`, change the values, add one entry to `themes.js`. Components never use raw colours, only `var(--lf-*)` tokens.
