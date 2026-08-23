# LibraryOS PRO — Deployment Guide
## GitHub → Render → Neon PostgreSQL

---

## ⚠️ Before you do anything else

This project's `.env` file ships with a **live Neon connection string** pre-filled in it for
convenience during setup. Treat that password as already public — **reset it from your Neon
dashboard (Settings → Reset password) before storing any real student data**, then update
`DATABASE_URL` locally and in Render with the new value. `.env` itself is already excluded via
`.gitignore` and will never be pushed to GitHub, but the credential inside it should still be
rotated since it was distributed outside of git.

The `migrations/` folder (Alembic/Flask-Migrate schema) is included in this repo and **must be
committed** — Render's build step runs `flask db upgrade`, which fails without it.

## Architecture

```
Your PC (PyCharm)  →  GitHub  →  Render (Flask)  →  Neon (PostgreSQL)
                                      ↓
                              Google Drive (manual daily backup)
```

---

## Step 1 — Neon PostgreSQL (database)

1. Go to https://neon.tech and create a free account
2. Create a new project → name it `library-os`
3. On the dashboard, copy the **Connection string** — looks like:
   ```
   postgresql://user:password@ep-xxx.us-east-2.aws.neon.tech/neondb?sslmode=require
   ```
4. Save this — you'll need it in Step 3

---

## Step 2 — GitHub (code repository)

1. Go to https://github.com and create a new **private** repository
   - Name: `library-os-pro`
   - Private: YES (keeps student data safe)
   - Do NOT initialise with README (you already have one)

2. In PyCharm terminal, from your project folder:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/library-os-pro.git
   git push -u origin main
   ```

   > **Important:** The `.gitignore` already excludes `.env`, `*.db`, and `*.sql`
   > so secrets and data are never pushed to GitHub.

---

## Step 3 — Render (web server)

1. Go to https://render.com and sign up with your GitHub account
2. Click **New → Web Service**
3. Connect your `library-os-pro` GitHub repository
4. Render auto-detects the `render.yaml` — confirm these settings:
   - **Environment:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn wsgi:app --workers 2 --bind 0.0.0.0:$PORT --timeout 60`
5. Under **Environment Variables**, add these:

   | Key | Value |
   |-----|-------|
   | `SECRET_KEY` | (click Generate — use the random value Render gives) |
   | `DATABASE_URL` | (paste your Neon connection string from Step 1) |
   | `ADMIN_PASSWORD` | (your chosen admin password) |
   | `ADMIN_USERNAME` | `admin` |
   | `SESSION_COOKIE_SECURE` | `true` |
   | `APP_NAME` | `Library OS` |
   | `COMPANY_NAME` | `Your School Name` |
   | `GOOGLE_DRIVE_FOLDER_ID` | (from Step 4 below) |
   | `GOOGLE_DRIVE_CREDENTIALS` | (from Step 4 below) |

6. Click **Create Web Service**
7. Render builds and deploys automatically — takes ~2 minutes
8. Your app is live at `https://library-os-pro.onrender.com`

---

## Step 4 — Google Drive Backup

See `SETUP_GOOGLE_DRIVE.md` for the full setup guide.

Short version:
1. Create a Service Account in Google Cloud Console
2. Share your backup folder with the service account email
3. Paste the credentials JSON into `GOOGLE_DRIVE_CREDENTIALS` env var on Render
4. Paste the folder ID into `GOOGLE_DRIVE_FOLDER_ID` env var on Render

---

## Step 5 — First Login

1. Open your Render URL
2. Log in with username `admin` and the `ADMIN_PASSWORD` you set
3. Go to **Settings** → change your password
4. Go to **Admin → Users** → create accounts for librarian staff

---

## Updating the App

```
1. Make changes in PyCharm
2. Test locally (see Local Development below)
3. git add . && git commit -m "describe your change"
4. git push origin main
5. Render automatically redeploys in ~90 seconds
6. School refreshes the page — done
```

No rebuilding executables. No copying files. No reinstalling software.

---

## Local Development

```bash
# 1. Copy environment file
cp .env.example .env
# Edit .env — set SECRET_KEY and leave DATABASE_URL blank for SQLite

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate      # Mac/Linux
.venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run database migrations
flask db upgrade

# 5. Start the app
python run.py
# Opens at http://localhost:5000
# Default login: admin / admin123 (set ADMIN_PASSWORD in .env to change)
```

---

## Database Migrations (schema changes)

When you add or change a model:

```bash
# Generate migration
flask db migrate -m "describe what changed"

# Review the generated file in migrations/versions/
# Apply it
flask db upgrade
```

**On Render**, migrations run automatically on each deploy via the
`flask db upgrade` command in the build step. Existing data is never deleted.

---

## Backup & Restore

### Daily backup (librarian does this)
1. Log in → **Admin → Backups**
2. Click **"Backup to Drive Now"** — uploads a dated `.sql` file to Google Drive
3. Or click **"Download SQL File"** → save it to Google Drive manually

### Restore after disaster
```bash
# 1. Get the .sql file from Google Drive
# 2. Run:
psql $DATABASE_URL < library_backup_20240115.sql
```

### Neon automatic backups
Neon's free tier includes **7-day point-in-time restore** via their dashboard.
Log in to https://neon.tech → your project → Branches → Restore.

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | YES | Random 32+ char secret. Never share. |
| `DATABASE_URL` | YES | Neon PostgreSQL connection string |
| `ADMIN_PASSWORD` | YES | Initial admin account password |
| `ADMIN_USERNAME` | No | Default: `admin` |
| `SESSION_COOKIE_SECURE` | No | Set `true` in production (HTTPS only) |
| `APP_NAME` | No | Shown in sidebar. Default: `Library OS` |
| `COMPANY_NAME` | No | School name in sidebar |
| `CURRENCY_SYMBOL` | No | Default: `PKR` |
| `GOOGLE_DRIVE_CREDENTIALS` | No | JSON credentials for Drive backup |
| `GOOGLE_DRIVE_FOLDER_ID` | No | Drive folder ID for backups |
| `LOW_STOCK_THRESHOLD` | No | Default: `3` |
| `FINE_PER_DAY` | No | Default: `5` (PKR per overdue day) |

---

## Troubleshooting

**App won't start on Render:**
- Check Render logs (Dashboard → your service → Logs)
- Most common: `SECRET_KEY` or `DATABASE_URL` not set

**Database connection error:**
- Neon free tier pauses after 5 min inactivity — first request may be slow
- Check `DATABASE_URL` includes `?sslmode=require`

**Google Drive backup fails:**
- Ensure the service account email has Editor access to the folder
- Check `GOOGLE_DRIVE_CREDENTIALS` is valid JSON (no extra quotes/spaces)

**Login loop:**
- Clear browser cookies
- Check `SESSION_COOKIE_SECURE=true` is only set when using HTTPS

**Migration error on deploy:**
- Check Render build logs
- If "table already exists", the migration may have already run — safe to ignore
