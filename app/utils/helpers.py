"""General helper utilities."""
import os
from datetime import datetime
from flask import request, current_app


def log_activity(user_id, action, entity_type=None, entity_id=None, description=''):
    """Log an activity to the audit trail."""
    from app.models import db, ActivityLog
    try:
        log = ActivityLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            ip_address=request.remote_addr if request else None,
            user_agent=request.headers.get('User-Agent') if request else None
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and            filename.rsplit('.', 1)[1].lower() in current_app.config.get('ALLOWED_EXTENSIONS', {'pdf'})


def format_file_size(size_bytes):
    """Format bytes to human readable."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def get_pagination(page, per_page=None):
    """Validate and return pagination parameters."""
    if per_page is None:
        per_page = current_app.config.get('ITEMS_PER_PAGE', 20)
    max_per = current_app.config.get('MAX_ITEMS_PER_PAGE', 100)
    per_page = min(max(1, per_page), max_per)
    page = max(1, page)
    return page, per_page
