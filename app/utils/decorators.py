"""Authentication and authorization decorators."""
from functools import wraps
from flask import session, flash, redirect, url_for, request, jsonify
from .security import decode_jwt


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json or request.headers.get('Accept') == 'application/json':
                return jsonify({'error': 'Authentication required'}), 401
            flash('Please log in first.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('auth.login'))
        from app.models import User
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin():
            flash('Administrator access required.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function


def api_auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth or not auth.startswith('Bearer '):
            return jsonify({'error': 'Authorization header missing or invalid'}), 401
        token = auth.split(' ', 1)[1]
        data = decode_jwt(token)
        if not data:
            return jsonify({'error': 'Invalid or expired token'}), 401
        from app.models import User
        request.jwt_user = User.query.get(data.get('user_id'))
        if not request.jwt_user:
            return jsonify({'error': 'User not found'}), 401
        return f(*args, **kwargs)
    return decorated
