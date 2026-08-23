# Backup & Disaster Recovery Guide

## Your Backup Strategy (3-2-1 Rule)

- **3 copies** of your data
- **2 different media types** (Neon cloud + Google Drive)
- **1 offsite** (Google Drive counts as offsite)

## Copy 1: Neon PostgreSQL (Primary)

### What it is
Your live database on Neon. This is your main data store.

### How it works
- **Free tier**: Automatic weekly backups, kept for 7 days
- **Pro tier**: Daily backups, 30-day retention, point-in-time recovery

### How to verify
1. Go to [neon.tech](https://neon.tech) → Your Project
2. Click "Backups" tab
3. You should see recent backup entries

### How to restore
1. Neon Dashboard → Backups → Select backup → "Restore"
2. Or contact Neon support for point-in-time recovery

## Copy 2: Manual SQL Export (Secondary)

### What it is
A `.sql` file you download and save to Google Drive.

### How to create
1. Log in to Library OS as admin
2. Go to **Admin → Backups**
3. Click **"Export SQL"**
4. File downloads to your computer
5. Upload to your **Google Drive** in a folder called "Library OS Backups"

### When to do it
- **Weekly** (every Friday recommended)
- Before major updates
- After adding many new books/students

### How to restore from SQL
```bash
# Using psql (PostgreSQL command line)
psql "your-neon-connection-string" < library_backup_20240115_143022.sql

# Or use Neon Console:
# 1. Go to Neon Dashboard
# 2. SQL Editor
# 3. Paste SQL content
# 4. Run
```

## Copy 3: Local ZIP Backup (Tertiary)

### What it is
A ZIP file containing database + uploaded PDFs, stored in the app.

### How to create
1. Go to **Admin → Backups**
2. Click **"Create Backup"**
3. Download the ZIP file
4. Save to an external drive or cloud storage

### Limitations
- Only works with SQLite (local development)
- For PostgreSQL, use the SQL export instead

## Disaster Recovery Scenarios

### Scenario 1: Accidental Data Deletion
**What happened**: Someone deleted 50 students by mistake.

**Recovery**:
1. Stop all users from making changes
2. Go to Neon Dashboard → Backups
3. Find the most recent backup BEFORE the deletion
4. Click "Restore"
5. **Data loss**: Only changes made after that backup

### Scenario 2: Render Service Failure
**What happened**: Render crashes or you accidentally delete the service.

**Recovery**:
1. Create new Render Web Service
2. Connect same GitHub repository
3. Set same environment variables
4. App rebuilds automatically
5. Database is safe on Neon — no data lost

### Scenario 3: Neon Database Failure
**What happened**: Neon has an outage (rare but possible).

**Recovery**:
1. Wait for Neon to resolve (usually minutes)
2. If prolonged, create new Neon project
3. Restore from your latest SQL export (Google Drive)
4. Update `DATABASE_URL` in Render
5. App reconnects automatically

### Scenario 4: Complete Catastrophe
**What happened**: Both Render AND Neon fail simultaneously.

**Recovery**:
1. Create new Neon project
2. Create new Render service
3. Restore database from Google Drive SQL export
4. Re-upload any lost PDFs (if you saved them)
5. Update environment variables
6. App is back online

## Backup Checklist (Weekly)

- [ ] Log in to Library OS as admin
- [ ] Go to Admin → Backups
- [ ] Click "Export SQL"
- [ ] Upload downloaded file to Google Drive
- [ ] Verify file size is reasonable (not 0 bytes)
- [ ] Check Neon Dashboard → Backups exist
- [ ] Document backup date in a spreadsheet

## Important Reminders

1. **Test your backups**: Every month, try restoring a backup to a test database to make sure it works
2. **Keep old backups**: Don't delete backups immediately — keep 4 weeks worth
3. **Secure your Google Drive**: Use 2FA, don't share the backup folder
4. **Monitor Neon**: Check that automatic backups are running weekly
5. **Document changes**: Keep a log of major data changes (bulk imports, mass deletions)

## Contact for Help

- **Render issues**: [render.com/help](https://render.com/help)
- **Neon issues**: [neon.tech/docs](https://neon.tech/docs)
- **App issues**: Check Render logs or contact your developer
