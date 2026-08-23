"""Authentication routes — login, logout, password recovery, API auth."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app
from uuid import uuid4
from datetime import datetime, timedelta

from app.models import db, User, RefreshToken
from app.utils import log_activity, generate_jwt, decode_jwt, revoke_jti, validate_password

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Username and password are required.', 'danger')
            return render_template('auth/login.html')

        user = User.query.filter_by(username=username, is_active=True).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session.permanent = True
            log_activity(user.id, 'LOGIN', 'User', user.id, f'User {username} logged in')
            flash(f'Welcome back, {user.full_name or username}!', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'LOGOUT', 'User', session['user_id'], 'User logged out')
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/password-recovery', methods=['GET', 'POST'])
def password_recovery():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        recovery_answer = request.form.get('recovery_answer', '').strip()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        user = User.query.filter_by(username=username).first()
        if not user:
            flash('Username not found.', 'danger')
        elif new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
        elif not validate_password(new_password)[0]:
            _, msg = validate_password(new_password)
            flash(msg, 'danger')
        elif user.check_recovery_answer(recovery_answer):
            user.set_password(new_password)
            db.session.commit()
            log_activity(user.id, 'PASSWORD_RECOVERY', 'User', user.id, 'Password recovered via security answer')
            flash('Password reset successfully. Please log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Recovery answer is incorrect.', 'danger')

    return render_template('auth/password_recovery.html')


# ─── API Authentication ──────────────────────────────────────────────────────

@auth_bp.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    user = User.query.filter_by(username=username, is_active=True).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401

    access_token = generate_jwt(user.id)
    refresh_token = str(uuid4())
    refresh_ttl = current_app.config.get('REFRESH_TOKEN_EXPIRES', 7 * 24 * 3600)

    rt = RefreshToken(
        token=refresh_token,
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(seconds=refresh_ttl)
    )
    db.session.add(rt)
    db.session.commit()

    log_activity(user.id, 'API_LOGIN', 'User', user.id, f'User {username} authenticated via API')
    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    })


@auth_bp.route('/api/logout', methods=['POST'])
def api_logout():
    auth = request.headers.get('Authorization', '')
    token = auth.split(' ', 1)[1] if ' ' in auth else auth
    data = decode_jwt(token)

    if data:
        jti = data.get('jti')
        if jti:
            revoke_jti(jti, user_id=data.get('user_id'))

        body = request.get_json() or {}
        rtoken = body.get('refresh_token')
        if rtoken:
            rt = RefreshToken.query.filter_by(token=rtoken).first()
            if rt:
                db.session.delete(rt)
                db.session.commit()

        log_activity(data.get('user_id'), 'API_LOGOUT', 'User', data.get('user_id'), 'User logged out via API')

    return jsonify({'success': True, 'message': 'Logged out'}), 200


@auth_bp.route('/api/refresh', methods=['POST'])
def api_refresh():
    data = request.get_json() or {}
    refresh_token = data.get('refresh_token')

    if not refresh_token:
        return jsonify({'error': 'Refresh token required'}), 400

    rt = RefreshToken.query.filter_by(token=refresh_token).first()
    if rt and rt.expires_at and rt.expires_at > datetime.utcnow():
        user_id = rt.user_id
        db.session.delete(rt)
        db.session.commit()

        new_refresh = str(uuid4())
        refresh_ttl = current_app.config.get('REFRESH_TOKEN_EXPIRES', 7 * 24 * 3600)
        new_rt = RefreshToken(
            token=new_refresh,
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(seconds=refresh_ttl)
        )
        db.session.add(new_rt)
        db.session.commit()

        access_token = generate_jwt(user_id)
        return jsonify({'access_token': access_token, 'refresh_token': new_refresh}), 200

    return jsonify({'error': 'Invalid refresh token'}), 401