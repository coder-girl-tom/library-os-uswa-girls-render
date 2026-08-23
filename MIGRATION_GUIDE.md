# Migration Guide — From Old System to New

## What Changed

| Before | After |
|--------|-------|
| Single `app.py` file | Modular Flask app (models, routes, services) |
| SQLite local database | Neon PostgreSQL (cloud) |
| Hardcoded secrets | Environment variables |
| Manual file copying | Git push → auto deploy |
| Local backups only | Neon auto-backups + manual exports |
| No search engine blocking | `X-Robots-Tag: noindex` |

## Migrating Your Data

### Step 1: Export Old Data

If you have an existing SQLite database:

```bash
# Install sqlite3 if needed
# Export each table to CSV
sqlite3 library.db -csv "SELECT * FROM librarians" > users.csv
sqlite3 library.db -csv "SELECT * FROM books" > books.csv
sqlite3 library.db -csv "SELECT * FROM students" > students.csv
sqlite3 library.db -csv "SELECT * FROM issues" > issues.csv
sqlite3 library.db -csv "SELECT * FROM book_copies" > history.csv
sqlite3 library.db -csv "SELECT * FROM fines" > fines.csv
```

### Step 2: Import to Neon PostgreSQL

```bash
# Connect to Neon
psql "your-neon-connection-string"

# In psql, run:
\copy librarians FROM 'users.csv' DELIMITER ',' CSV HEADER;
\copy books FROM 'books.csv' DELIMITER ',' CSV HEADER;
\copy students FROM 'students.csv' DELIMITER ',' CSV HEADER;
\copy issues FROM 'issues.csv' DELIMITER ',' CSV HEADER;
\copy book_copies FROM 'history.csv' DELIMITER ',' CSV HEADER;
\copy fines FROM 'fines.csv' DELIMITER ',' CSV HEADER;
```

### Step 3: Verify

1. Deploy new app to Render
2. Log in as admin
3. Check that student count matches old system
4. Check that book count matches
5. Verify a few student profiles have correct history

### Step 4: Switch Over

1. Train staff on new URL
2. Update any bookmarks
3. Keep old system accessible for 1 week as backup
4. After confirming everything works, shut down old system

## Rollback Plan

If something goes wrong:

1. Keep old SQLite database file safe
2. Old code is in your Git history — can revert anytime
3. Neon allows restoring to any backup point
4. Switch back to old system while fixing issues

## Verification Checklist

- [ ] All students imported correctly
- [ ] All books imported correctly
- [ ] Active issues match old system
- [ ] Fine balances are correct
- [ ] User accounts work (test login)
- [ ] New books can be added
- [ ] New students can be added
- [ ] Issue/return works correctly
- [ ] Reports show accurate data
- [ ] Backup system tested
