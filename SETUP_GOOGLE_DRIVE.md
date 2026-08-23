# Google Drive Backup Setup

This guide sets up the "Backup to Drive Now" button so the librarian
can upload daily backups with one click.

---

## Step 1 — Google Cloud Project

1. Go to https://console.cloud.google.com
2. Create a new project → name it `library-os-backup`
3. In the left menu: **APIs & Services → Library**
4. Search for **Google Drive API** → Enable it

---

## Step 2 — Service Account (recommended — no OAuth popup)

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → Service Account**
   - Name: `library-backup`
   - Click **Create and Continue** → skip roles → Done
3. Click your new service account → **Keys** tab
4. **Add Key → Create New Key → JSON** → Download the file

The JSON file looks like:
```json
{
  "type": "service_account",
  "project_id": "...",
  "private_key_id": "...",
  "private_key": "-----BEGIN RSA PRIVATE KEY-----\n...\n-----END RSA PRIVATE KEY-----\n",
  "client_email": "library-backup@library-os-backup.iam.gserviceaccount.com",
  ...
}
```

---

## Step 3 — Share Your Drive Folder

1. In Google Drive, create a folder called `LibraryOS Backups`
2. Right-click the folder → **Share**
3. Add the `client_email` from the JSON above (e.g. `library-backup@...iam.gserviceaccount.com`)
4. Set permission to **Editor**
5. Copy the folder ID from the URL:
   `https://drive.google.com/drive/folders/`**`1ABC123XYZ...`**

---

## Step 4 — Set Environment Variables on Render

1. Go to Render → your service → **Environment**
2. Add:

   **`GOOGLE_DRIVE_FOLDER_ID`** = the folder ID from Step 3

   **`GOOGLE_DRIVE_CREDENTIALS`** = the entire contents of the JSON file,
   pasted as one line (Render handles this correctly)

3. Click **Save Changes** — Render redeploys automatically

---

## Step 5 — Test It

1. Log in to your app
2. Go to **Admin → Backups**
3. Click **"Backup to Drive Now"**
4. You should see: *"Backup uploaded to Google Drive: 2024-01-15/library_backup_20240115_143022.sql"*
5. Check Google Drive — a new dated folder will appear with the `.sql` file inside

---

## Backup Structure in Google Drive

```
LibraryOS Backups/
├── 2024-01-15/
│   └── library_backup_20240115_143022.sql
├── 2024-01-16/
│   └── library_backup_20240116_090015.sql
└── 2024-01-17/
    └── library_backup_20240117_110300.sql
```

Each day gets its own folder. The librarian should press the button once a day.

---

## Restore from a Backup

```bash
# Download the .sql file from Google Drive
# Run this command (replace with your Neon DATABASE_URL):
psql postgresql://user:pass@host/dbname < library_backup_20240115_143022.sql
```

Or use Neon's dashboard for point-in-time restore (7 days on free tier).
