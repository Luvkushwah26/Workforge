# WorkForge

An internal business management system: projects, tasks, categories, comments,
and attachments, built for a small team (5–20 people).

- **Backend:** FastAPI + SQLAlchemy + SQLite, JWT auth
- **Frontend:** React + Vite + Tailwind CSS v4, dark mode by default
- **Storage:** SQLite for V1 (swap to Postgres later by changing one line)

---

## Project Structure

```
WorkForge/
  backend/
    app/
      models/       SQLAlchemy tables: users, projects, categories, tasks, comments, attachments
      schemas/       Pydantic request/response shapes
      routers/       API endpoints, one file per resource
      auth/          Password hashing, JWT issuing/verification, role checks
      utils/         Small shared helpers (default category seed list)
      config.py      Settings loaded from .env
      database.py    Engine/session setup
      main.py        App entrypoint - wires routers, CORS, uploads, startup
    seed_admin.py    Interactive script to create the first admin account
    requirements.txt
    .env.example
  frontend/
    src/
      layouts/        DashboardLayout (sidebar + content shell)
      pages/           One file per screen (Dashboard, Tasks, Projects, ...)
      components/      Reusable UI pieces (buttons, badges, modal, avatar...)
      services/        Thin axios wrappers, one file per API resource
      context/         AuthContext (current user, login/logout)
      hooks/           useAuth
      utils/           Formatting helpers, priority/status display metadata
    .env.example
  uploads/            Task attachment files land here at runtime
```

---

## Getting Started

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Open .env and set SECRET_KEY to a real random value:
python -c "import secrets; print(secrets.token_hex(32))"

python seed_admin.py            # create your first admin login
uvicorn app.main:app --reload   # http://localhost:8000
```

Interactive API docs are available at `http://localhost:8000/docs` once the
server is running - useful for exploring endpoints or testing without the
frontend.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

If your backend runs somewhere other than `localhost:8000`, copy
`.env.example` to `.env` in `frontend/` and set `VITE_API_URL`.

Log in with the admin account you created via `seed_admin.py`.

---

## What's Implemented (V1)

- **Auth:** JWT login/logout, protected routes, role-based permissions (admin / manager / member)
- **Dashboard:** my tasks, pending, completed, overdue counts, open-task list, recent activity feed
- **Users:** team directory, admin can add/remove members and set roles
- **Projects:** create, list, delete (admin/manager)
- **Categories:** six seeded defaults, admin can add/remove custom ones
- **Tasks:** full CRUD, priority, status, deadline, search by title/project/assignee, filter by project/category/status/priority/assignee
- **Comments:** per-task discussion thread
- **Attachments:** upload/download images, PDFs, ZIPs, and common documents (10 MB limit, extension-checked)
- **Profile page:** your info, assigned tasks, completed tasks, recent activity

## Deliberately Not Built Yet

Per the project brief, these are documented as future modules and the
codebase is organized (separate routers/models per resource, no tangled
cross-dependencies) to make adding them later straightforward rather than
disruptive: Attendance, Leave Management, CRM, WhatsApp integration,
Inventory, Billing/Invoicing, Reports/Analytics, Document Management,
Knowledge Base.

See the chat response this project shipped with for a fuller list of
suggested next steps and trade-offs.
