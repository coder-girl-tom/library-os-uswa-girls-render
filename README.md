# Library OS — Production Library Management System

A complete, production-ready library management system for schools. Deployed on Render with Neon PostgreSQL.

## Architecture

```
Your Laptop (PyCharm)
    ↓ git push
GitHub Repository
    ↓ auto deploy
Render (Flask App)
    ↓ reads/writes
Neon PostgreSQL (Permanent Data)
    ↓ auto backups (weekly on free tier)
Google Drive (Manual SQL exports)
```

## Quick Start

### 1. Local Development

```bash
# Clone your repository
git clone https://github.com/YOUR_USERNAME/library-os.git
cd library-os

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env .env
# Edit .env with your local settings

# Run locally
python run.py
```

### 2. Environment Variables

Copy `.env.example` to `.env` and fill in:

| Variable | Description | Example |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret (32+ chars) | `your-random-string-here` |
| `JWT_SECRET` | JWT signing secret | `another-random-string` |
| `DATABASE_URL` | Neon PostgreSQL URL | `postgresql://...` |
| `ADMIN_PASSWORD` | First admin password | `ChangeMe123!` |
| `FLASK_ENV` | Environment | `development` or `production` |

### 3. Database Setup (Neon)

1. Go to [neon.tech](https://neon.tech) → Sign up → Create project
2. Copy the connection string
3. Paste into `DATABASE_URL` in your `.env` file
4. Run migrations: `flask db upgrade`

### 4. Deploy to Render

1. Push code to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your GitHub repository
4. Render will read `render.yaml` and auto-configure
5. Add environment variables in Render Dashboard
6. Done — app auto-deploys on every git push

## Features

- **Book Management**: Catalog, search, categories, low-stock alerts
- **Student Management**: Profiles, borrowing history, fines, notes, wishlist
- **Issue/Return**: One-click issue, automatic fine calculation, damage tracking
- **Reports**: Dashboard charts, top borrowers, overdue tracking, fine reports
- **Admin Panel**: User management, backup system, settings
- **E-Library**: PDF upload and viewer for digital books
- **Noticeboard**: School announcements with pin feature
- **Security**: Password hashing, JWT tokens, secure headers, no search indexing

## Backup Strategy

### Primary: Neon PostgreSQL Auto-Backups
- **Free tier**: Weekly automatic backups (7-day retention)
- **Paid tier**: Daily backups with longer retention
- Neon stores backups independently — your data survives even if Render fails

### Secondary: Manual Export to Google Drive
1. Go to Admin → Backups → Click "Export SQL"
2. Download the `.sql` file
3. Upload to your Google Drive folder
4. Do this weekly for extra safety

### Restore from Backup
1. Go to Neon Console → Backups → Select backup → Restore
2. Or use pg_restore with your downloaded SQL file

## Update Workflow

```
1. Edit code in PyCharm
2. Test locally: python run.py
3. git add . && git commit -m "your changes"
4. git push origin main
5. Render auto-deploys (takes ~2 minutes)
6. School refreshes the website → gets latest version
```

**No rebuilding. No copying files. No manual deployment.**

## Default Login

After first deployment:
- **Username**: `admin` (or whatever you set in `ADMIN_USERNAME`)
- **Password**: Check Render environment variables for `ADMIN_PASSWORD`
- **Change immediately** after first login in Settings

## Security Checklist

- [ ] Changed default admin password
- [ ] Set strong `SECRET_KEY` and `JWT_SECRET`
- [ ] Enabled `SESSION_COOKIE_SECURE` in production
- [ ] Set `ROBOTS_NOINDEX=true` (blocks search engines)
- [ ] No public registration (admin-only user creation)
- [ ] All passwords hashed with bcrypt
- [ ] Database on Neon (not local)
- [ ] Backups configured

## Support

- **Issues**: Check logs in Render Dashboard
- **Database**: Check Neon Console for connection status
- **Documentation**: See `BACKUP_GUIDE.md` and `DEPLOYMENT.md`
