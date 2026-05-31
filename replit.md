# Fidicon ERP

A company ERP system for tracking sales, customers, and sales rep assignments. Python FastAPI backend with vanilla HTML/CSS/JS frontend.

## Run & Operate

- Server starts via `bash artifacts/api-server/erp/start.sh`
- The start script creates a venv, installs deps via `uv`, and runs uvicorn
- Default credentials: admin@company.com / admin123, alice@company.com / password123

## Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy, SQLite (file: `erp.db`)
- **Auth**: JWT tokens via python-jose, bcrypt 4.1.2 for password hashing
- **Frontend**: Vanilla HTML/CSS/JS, Bootstrap 5 CDN, Chart.js CDN — served by Vite dev server
- **Package management**: `uv` with a `.venv` inside `artifacts/api-server/erp/`

## Where things live

- `artifacts/api-server/erp/main.py` — entire FastAPI app (models, routes, seed data)
- `artifacts/erp-frontend/index.html` — dashboard page (Vite root entry)
- `artifacts/erp-frontend/public/` — all other HTML pages (login, customers, sales, users)
- `artifacts/erp-frontend/public/css/style.css` — global styles
- `artifacts/erp-frontend/public/js/` — vanilla JS per page
- `artifacts/api-server/erp/requirements.txt` — Python dependencies
- `artifacts/api-server/erp/start.sh` — startup script (kills old port, sets up venv, runs server)
- `artifacts/api-server/erp/kill_port.py` — helper to free port 8080 before starting
- `artifacts/api-server/erp/erp.db` — SQLite database (auto-created, seeded on first run)

## Architecture decisions

- SQLite used for simplicity — no `DATABASE_URL` env var needed
- JWT stored in `localStorage` on the client, sent as Bearer token
- Password hashing uses `bcrypt` directly (passlib is incompatible with Python 3.12)
- Frontend served by Vite (port 22123) at `/`; API served by FastAPI (port 8080) at `/api`
- Shared proxy routes `/api` → FastAPI, `/` → Vite
- Port-killing script uses multiple strategies (ss, fuser, /proc/net) to handle Replit's process management

## Product

- **Dashboard**: Revenue stats, deal pipeline chart, sales-by-rep leaderboard, recent sales
- **Customers**: Full CRUD — name, company, email, phone, assigned rep, status (active/lead/inactive)
- **Sales**: Deal tracking with amounts, statuses (pending/in-progress/won/lost), sales rep assignment
- **Team**: User management (admin only) — add/edit/remove sales reps and admins

## Gotchas

- `passlib[bcrypt]` is incompatible with Python 3.12 — use `bcrypt` directly
- NixOS Python is read-only — always use a `uv venv` inside the project directory
- `pip install` with `--user` flag fails in NixOS venvs — `uv pip install` works correctly
- The `kill_port.py` script is needed on restart because Replit's workflow manager sometimes leaves orphan uvicorn processes on port 8080
- Seeding only runs when the `users` table is empty — delete `erp.db` to reseed
- Do NOT add `.venv/` to the repo — it's environment-specific

## User preferences

- Local machine runs **Python 3.13.3** — use `uv venv .venv --python 3.13` when setting up locally.
