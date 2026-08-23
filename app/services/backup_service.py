"""Backup service — creates ZIP backups of database and files."""
import os
import zipfile
from datetime import datetime
from flask import current_app

from app.models import db, Backup


def get_backup_folder():
    folder = os.environ.get('LIBRARY_BACKUP_DIR')
    if not folder:
        folder = os.path.join(current_app.instance_path, 'backups')
    os.makedirs(folder, exist_ok=True)
    return folder


def get_db_path():
    uri = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if uri.startswith('sqlite:///'):
        raw = uri[len('sqlite:///'):]
        if not os.path.isabs(raw):
            raw = os.path.join(current_app.instance_path, raw)
        return os.path.abspath(raw)
    return None


def perform_backup():
    """Create a ZIP backup of database and uploaded files."""
    try:
        backup_folder = get_backup_folder()
        db_path = get_db_path()

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f'library_backup_{timestamp}.zip'
        backup_path = os.path.join(backup_folder, backup_name)

        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            if db_path and os.path.exists(db_path):
                zf.write(db_path, 'library.db')

            elib_folder = os.path.join(current_app.instance_path, 'elibrary_uploads')
            if os.path.isdir(elib_folder):
                for fname in os.listdir(elib_folder):
                    fpath = os.path.join(elib_folder, fname)
                    if os.path.isfile(fpath):
                        zf.write(fpath, os.path.join('elibrary_uploads', fname))

        size = os.path.getsize(backup_path)
        bk = Backup(filename=backup_name, storage='local', size=size)
        db.session.add(bk)
        db.session.commit()

        _prune_backups()
        return {'success': True, 'path': backup_path, 'stored_name': backup_name}
    except Exception as e:
        return {'success': False, 'message': str(e)}


def _prune_backups():
    """Keep only the 10 most recent backups."""
    try:
        folder = get_backup_folder()
        files = [
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if f.startswith('library_backup_') and f.endswith('.zip')
        ]
        files.sort(key=os.path.getmtime)
        while len(files) > current_app.config.get('BACKUP_RETENTION_COUNT', 10):
            try:
                os.remove(files.pop(0))
            except Exception:
                pass
    except Exception:
        pass
