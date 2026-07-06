# WorkForge

An internal business management system: projects, tasks, categories, comments,
and attachments, built for a small team (5–20 people).

- **Backend:** FastAPI + SQLAlchemy + Postgres, JWT auth
- **Frontend:** React + Vite + Tailwind CSS v4, dark mode by default
- **Database:** Postgres (Neon's free tier in production; local Postgres or a free Neon branch for development)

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

You need a Postgres database to point at - the easiest option is a free
[Neon](https://neon.tech) project even for local development, so you don't
need to install Postgres yourself. Create one and copy its connection
string.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Open .env and set:
#   SECRET_KEY   - generate with: python -c "import secrets; print(secrets.token_hex(32))"
#   DATABASE_URL - your Neon (or local Postgres) connection string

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

## Deploying for Free (no domain, no VPS)

This works with WorkForge's design as-is - the app already runs on Postgres,
which is what a real free deployment needs (more on why below).

1. **Push this repo to GitHub** (a free private repo is fine).
2. **Database - [Neon](https://neon.tech):** free forever, no credit card, no
   expiry. Create a project, copy the connection string.
3. **Backend - [Render](https://render.com):** free web service, no credit
   card. New Web Service → connect your repo → Root Directory `backend` →
   this repo includes `render.yaml` so Render can pick up the build/start
   commands automatically. Set env vars: `SECRET_KEY` (Render can generate
   one), `DATABASE_URL` (your Neon string), `CORS_ORIGINS` (your Vercel URL,
   added after step 4).
4. **Frontend - [Vercel](https://vercel.com):** import the repo; `vercel.json`
   at the root already points Vercel at the `frontend` folder, its build
   output, and the SPA rewrite rule React Router needs. Set env var
   `VITE_API_URL` to your Render backend's URL.
5. **Create the first login:** run `seed_admin.py` against the deployed
   database - either via Render's Shell tab, or locally with `DATABASE_URL`
   temporarily pointed at Neon and `ADMIN_NAME`/`ADMIN_USERNAME`/
   `ADMIN_EMAIL`/`ADMIN_PASSWORD` set as env vars (the script supports both).

**Note on Vercel's Hobby plan:** its terms restrict free usage to
non-commercial, personal projects - defined broadly enough (anyone involved
gaining financially, including a paid employee using the tool) that an
internal company tool arguably doesn't qualify, even with no public traffic.
Enforcement risk for a tiny private team is low, but it's worth knowing if
you'd rather stay strictly within the plan's terms; Vercel's Pro plan or an
alternative like Netlify (whose free tier explicitly allows commercial use)
sidesteps the question entirely.

**Known trade-off:** Render's free tier spins a service down after 15 minutes
of inactivity (first request after that takes 30-60s to wake back up) and
resets its local disk on every spin-down. That's why the database lives on
Neon rather than a local file - but it also means uploaded task attachments
won't survive a spin-down on the free tier. Fine for trying this out with
your team; worth revisiting (e.g. Cloudflare R2 for attachment storage)
before relying on it daily.

## Deliberately Not Built Yet

Per the project brief, these are documented as future modules and the
codebase is organized (separate routers/models per resource, no tangled
cross-dependencies) to make adding them later straightforward rather than
disruptive: Attendance, Leave Management, CRM, WhatsApp integration,
Inventory, Billing/Invoicing, Reports/Analytics, Document Management,
Knowledge Base.

See the chat response this project shipped with for a fuller list of
suggested next steps and trade-offs.
