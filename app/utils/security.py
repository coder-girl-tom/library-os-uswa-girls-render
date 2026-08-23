"""Security utilities — JWT, password validation, headers."""
import os
import re
import jwt
from datetime import datetime, timedelta
from uuid import uuid4
from flask import current_app


def generate_jwt(user_id):
    """Generate a short-lived access token."""
    jti = str(uuid4())
    iat = datetime.utcnow()
    exp = iat + timedelta(seconds=current_app.config.get('JWT_EXP_DELTA_SECONDS', 3600))
    payload = {
        'user_id': user_id,
        'jti': jti,
        'iat': iat,
        'exp': exp,
        'type': 'access'
    }
    token = jwt.encode(
        payload,
        current_app.config['JWT_SECRET'],
        algorithm=current_app.config['JWT_ALGORITHM']
    )
    return token


def decode_jwt(token):
    """Decode and validate a JWT, checking revocation."""
    try:
        data = jwt.decode(
            token,
            current_app.config['JWT_SECRET'],
            algorithms=[current_app.config['JWT_ALGORITHM']]
        )
        jti = data.get('jti')
        if jti:
            from app.models import RevokedToken
            revoked = RevokedToken.query.filter_by(jti=jti).first()
            if revoked:
                return None
        return data
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def revoke_jti(jti, user_id=None):
    """Revoke a JWT by its JTI."""
    from app.models import db, RevokedToken
    if not RevokedToken.query.filter_by(jti=jti).first():
        rt = RevokedToken(jti=jti, user_id=user_id)
        db.session.add(rt)
        db.session.commit()


def validate_password(password):
    """Validate password against configured policy."""
    min_len = current_app.config.get('MIN_PASSWORD_LENGTH', 8)
    if len(password) < min_len:
        return False, f'Password must be at least {min_len} characters'
    if current_app.config.get('REQUIRE_NUMBERS') and not re.search(r'\d', password):
        return False, 'Password must contain at least one number'
    if current_app.config.get('REQUIRE_SPECIAL_CHARS') and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, 'Password must contain at least one special character'
    return True, 'Password valid'


def sanitize_input(text, max_length=500):
    """Basic input sanitization."""
    if not text:
        return ''
    text = str(text).strip()
    if len(text) > max_length:
        text = text[:max_length]
    # Remove potentially dangerous characters for SQL injection (defense in depth)
    text = text.replace('\x00', '')
    return text


def set_security_headers(response):
    """Add security headers to every response."""
    csp = (
        "default-src 'self'; "
        "script-src 'self' https: 'unsafe-inline' 'unsafe-eval'; "
        "style-src 'self' https: 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self' data:; "
        "object-src 'self'; "
        "frame-src 'self'; "
        "connect-src 'self';"
    )
    response.headers['Content-Security-Policy'] = csp
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
    response.headers['X-XSS-Protection'] = '1; mode=block'

    if current_app.config.get('SESSION_COOKIE_SECURE'):
        response.headers['Strict-Transport-Security'] = 'max-age=63072000; includeSubDomains; preload'

    # Prevent search engine indexing if configured
    if current_app.config.get('ROBOTS_NOINDEX'):
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'

    return response
