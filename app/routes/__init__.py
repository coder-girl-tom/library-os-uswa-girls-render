"""Route blueprints registration."""
from .auth import auth_bp
from .dashboard import dashboard_bp
from .books import books_bp
from .students import students_bp
from .issue_return import issue_bp
from .reports import reports_bp
from .admin import admin_bp
from .noticeboard import notice_bp
from .elibrary import elib_bp
from .api import api_bp

__all__ = [
    'auth_bp', 'dashboard_bp', 'books_bp', 'students_bp',
    'issue_bp', 'reports_bp', 'admin_bp', 'notice_bp', 'elib_bp', 'api_bp'
]
