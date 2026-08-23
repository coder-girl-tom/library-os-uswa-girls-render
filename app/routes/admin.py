"""Admin panel routes — users, backups, settings."""
import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app, send_from_directory

from app.models import db, User, Backup
from app.utils import login_required, admin_required, log_activity, validate_password

admin_bp = Blueprint('admin', __name__)


# ─── User Management ─────────────────────────────────────────────────────────

@admin_bp.route('/admin/users')
@admin_required
def manage_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)


@admin_bp.route('/admin/users/add', methods=['GET', 'POST'])
@admin_required
def add_user():
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            if not username:
                flash('Username is required.', 'danger')
                return render_template('admin/add_user.html')

            if User.query.filter_by(username=username).first():
                flash('Username already exists!', 'danger')
                return render_template('admin/add_user.html')

            password = request.form.get('password', '')
            valid, msg = validate_password(password)
            if not valid:
                flash(msg, 'danger')
                return render_template('admin/add_user.html')

            user = User(
                username=username,
                full_name=request.form.get('full_name', '').strip(),
                role=request.form.get('role', 'LIBRARIAN')
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            log_activity(session['user_id'], 'CREATE', 'User', user.id, f'User created: {user.username}')
            flash(f'User "{user.username}" created successfully!', 'success')
            return redirect(url_for('admin.manage_users'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating user: {str(e)}', 'danger')
    return render_template('admin/add_user.html')


# ─── Backup Management ───────────────────────────────────────────────────────

@admin_bp.route('/admin/backups')
@admin_required
def list_backups():
    backups = Backup.query.order_by(Backup.created_at.desc()).all()
    return render_template('admin/backups.html', backups=backups)


@admin_bp.route('/admin/backups/create', methods=['POST'])
@admin_required
def create_backup():
    from app.services.backup_service import perform_backup
    result = perform_backup()
    if result.get('success'):
        flash('Backup created successfully.', 'success')
    else:
        flash(f"Backup failed: {result.get('message')}", 'danger')
    return redirect(url_for('admin.list_backups'))


@admin_bp.route('/admin/backups/download/<int:backup_id>')
@admin_required
def download_backup(backup_id):
    bk = Backup.query.get_or_404(backup_id)
    backup_dir = os.path.join(current_app.instance_path, 'backups')
    return send_from_directory(backup_dir, bk.filename, as_attachment=True)


# ─── Settings ────────────────────────────────────────────────────────────────

@admin_bp.route('/settings')
@login_required
def settings():
    user = User.query.get(session['user_id'])
    return render_template('admin/settings.html', user=user)


@admin_bp.route('/settings/update-password', methods=['POST'])
@login_required
def update_password():
    user = User.query.get(session['user_id'])
    old_password = request.form.get('old_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')

    if not user.check_password(old_password):
        flash('Old password is incorrect.', 'danger')
    elif new_password != confirm_password:
        flash('New passwords do not match.', 'danger')
    else:
        valid, msg = validate_password(new_password)
        if not valid:
            flash(msg, 'danger')
        else:
            user.set_password(new_password)
            db.session.commit()
            log_activity(user.id, 'PASSWORD_CHANGE', 'User', user.id, 'Password updated')
            flash('Password updated successfully!', 'success')
    return redirect(url_for('admin.settings'))


@admin_bp.route('/settings/update-recovery', methods=['POST'])
@login_required
def update_recovery():
    user = User.query.get(session['user_id'])
    recovery_answer = request.form.get('recovery_answer', '').strip()
    if recovery_answer:
        user.set_recovery_answer(recovery_answer)
        db.session.commit()
        flash('Recovery answer updated!', 'success')
    else:
        flash('Please enter a recovery answer.', 'danger')
    return redirect(url_for('admin.settings'))


# ─── Backup Export (Manual Download for Google Drive) ────────────────────────

@admin_bp.route('/admin/backups/export')
@admin_required
def export_backup():
    """Export full database as downloadable SQL file. Save to Google Drive manually."""
    try:
        from flask import Response
        from sqlalchemy import inspect as sa_inspect, text
        import io

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'library_backup_{timestamp}.sql'
        db_url = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
        is_pg = 'postgresql' in db_url

        out = io.StringIO()
        out.write(f'-- LibraryOS PRO — Full Database Backup\n')
        out.write(f'-- Generated : {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        out.write(f'-- Database  : {"PostgreSQL (Neon)" if is_pg else "SQLite"}\n')
        out.write(f'-- Restore   : psql $DATABASE_URL < this_file.sql\n\n')

        inspector = sa_inspect(db.engine)

        if is_pg:
            # PostgreSQL: generate INSERT statements for every table
            out.write('BEGIN;\n\n')
            for table_name in inspector.get_table_names():
                cols = [c['name'] for c in inspector.get_columns(table_name)]
                with db.engine.connect() as conn:
                    rows = conn.execute(text(f'SELECT * FROM "{table_name}"')).fetchall()
                if not rows:
                    continue
                out.write(f'-- TABLE: {table_name}\n')
                col_list = ', '.join(f'"{c}"' for c in cols)
                for row in rows:
                    vals = []
                    for v in row:
                        if v is None:
                            vals.append('NULL')
                        elif isinstance(v, bool):
                            vals.append('TRUE' if v else 'FALSE')
                        elif isinstance(v, (int, float)):
                            vals.append(str(v))
                        else:
                            vals.append("'" + str(v).replace("'", "''") + "'")
                    out.write(f'INSERT INTO "{table_name}" ({col_list}) VALUES ({", ".join(vals)}) ON CONFLICT DO NOTHING;\n')
                out.write('\n')
            out.write('COMMIT;\n')
        else:
            # SQLite: include CREATE TABLE + INSERT
            out.write('PRAGMA foreign_keys=OFF;\nBEGIN TRANSACTION;\n\n')
            with db.engine.connect() as conn:
                for table_name in inspector.get_table_names():
                    schema_row = conn.execute(
                        text("SELECT sql FROM sqlite_master WHERE type='table' AND name=:t"),
                        {'t': table_name}
                    ).fetchone()
                    if schema_row and schema_row[0]:
                        out.write(f'DROP TABLE IF EXISTS "{table_name}";\n')
                        out.write(schema_row[0] + ';\n\n')
                    rows = conn.execute(text(f'SELECT * FROM "{table_name}"')).fetchall()
                    for row in rows:
                        vals = []
                        for v in row:
                            if v is None:
                                vals.append('NULL')
                            elif isinstance(v, (int, float)):
                                vals.append(str(v))
                            else:
                                vals.append("'" + str(v).replace("'", "''") + "'")
                        out.write(f'INSERT INTO "{table_name}" VALUES ({", ".join(vals)});\n')
                    if rows:
                        out.write('\n')
            out.write('COMMIT;\nPRAGMA foreign_keys=ON;\n')

        sql_bytes = out.getvalue().encode('utf-8')
        log_activity(session['user_id'], 'EXPORT', 'Backup', 0, f'SQL export: {filename}')
        return Response(
            sql_bytes,
            mimetype='application/sql',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'Content-Length': len(sql_bytes)
            }
        )
    except Exception as e:
        flash(f'Export failed: {str(e)}', 'danger')
        return redirect(url_for('admin.list_backups'))


@admin_bp.route('/admin/backups/gdrive', methods=['POST'])
@admin_required
def backup_to_gdrive():
    """
    Backup to Google Drive via OAuth2.
    Requires GOOGLE_DRIVE_CREDENTIALS and GOOGLE_DRIVE_FOLDER_ID env vars.
    The backup is saved as:  LibraryOS_Backup_YYYY-MM-DD/library_backup_YYYYMMDD_HHMMSS.sql
    """
    try:
        import io
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseUpload
        from sqlalchemy import inspect as sa_inspect, text
        import json as _json

        creds_json = os.environ.get('GOOGLE_DRIVE_CREDENTIALS')
        folder_id  = os.environ.get('GOOGLE_DRIVE_FOLDER_ID')
        if not creds_json or not folder_id:
            return jsonify({'success': False, 'error': 'Google Drive not configured. Set GOOGLE_DRIVE_CREDENTIALS and GOOGLE_DRIVE_FOLDER_ID.'}), 400

        creds_info = _json.loads(creds_json)
        creds = Credentials(
            token=creds_info['access_token'],
            refresh_token=creds_info.get('refresh_token'),
            token_uri='https://oauth2.googleapis.com/token',
            client_id=creds_info.get('client_id'),
            client_secret=creds_info.get('client_secret'),
        )
        service = build('drive', 'v3', credentials=creds)

        # Generate SQL dump
        timestamp  = datetime.now()
        date_label = timestamp.strftime('%Y-%m-%d')
        ts_label   = timestamp.strftime('%Y%m%d_%H%M%S')
        filename   = f'library_backup_{ts_label}.sql'

        db_url = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
        inspector = sa_inspect(db.engine)
        out = io.StringIO()
        out.write(f'-- LibraryOS PRO Backup\n-- {timestamp.strftime("%Y-%m-%d %H:%M:%S")}\nBEGIN;\n\n')

        for table_name in inspector.get_table_names():
            cols = [c['name'] for c in inspector.get_columns(table_name)]
            with db.engine.connect() as conn:
                rows = conn.execute(text(f'SELECT * FROM "{table_name}"')).fetchall()
            if not rows:
                continue
            col_list = ', '.join(f'"{c}"' for c in cols)
            for row in rows:
                vals = []
                for v in row:
                    if v is None:
                        vals.append('NULL')
                    elif isinstance(v, bool):
                        vals.append('TRUE' if v else 'FALSE')
                    elif isinstance(v, (int, float)):
                        vals.append(str(v))
                    else:
                        vals.append("'" + str(v).replace("'", "''") + "'")
                out.write(f'INSERT INTO "{table_name}" ({col_list}) VALUES ({", ".join(vals)}) ON CONFLICT DO NOTHING;\n')
            out.write('\n')
        out.write('COMMIT;\n')
        sql_bytes = out.getvalue().encode('utf-8')

        # Find or create a dated sub-folder in Drive
        q = f"name='{date_label}' and '{folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        results = service.files().list(q=q, fields='files(id)').execute()
        items = results.get('files', [])
        if items:
            subfolder_id = items[0]['id']
        else:
            meta = {'name': date_label, 'mimeType': 'application/vnd.google-apps.folder', 'parents': [folder_id]}
            subfolder = service.files().create(body=meta, fields='id').execute()
            subfolder_id = subfolder['id']

        # Upload the SQL file
        file_meta = {'name': filename, 'parents': [subfolder_id]}
        media = MediaIoBaseUpload(io.BytesIO(sql_bytes), mimetype='application/sql', resumable=True)
        uploaded = service.files().create(body=file_meta, media_body=media, fields='id,name,webViewLink').execute()

        log_activity(session['user_id'], 'BACKUP', 'GoogleDrive', 0, f'Uploaded {filename} to Drive folder {date_label}')

        bk = Backup(filename=filename, storage=f'Google Drive / {date_label}', size=len(sql_bytes))
        db.session.add(bk)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Backup uploaded to Google Drive: {date_label}/{filename}',
            'link': uploaded.get('webViewLink', '')
        })

    except ImportError:
        return jsonify({'success': False, 'error': 'Google Drive library not installed. Run: pip install google-api-python-client google-auth'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

