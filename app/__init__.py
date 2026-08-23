"""Library OS — Flask Application Factory."""
import os
from flask import Flask
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect, CSRFError

from config import get_config
from app.models import db, migrate, User
from app.utils.security import set_security_headers

bcrypt = Bcrypt()
csrf = CSRFProtect()


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(get_config())

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    csrf.init_app(app)

    # Exempt JSON API endpoints from CSRF (they use session auth, no forms)
    from app.routes import (
        auth_bp, dashboard_bp, books_bp, students_bp,
        issue_bp, reports_bp, admin_bp, notice_bp, elib_bp, api_bp
    )
    csrf.exempt(api_bp)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(issue_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(notice_bp)
    app.register_blueprint(elib_bp)
    app.register_blueprint(api_bp)

    # Security headers on every response
    @app.after_request
    def after_request(response):
        return set_security_headers(response)

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        from flask import flash, redirect, request, url_for
        flash('Session expired. Please try again.', 'warning')
        return redirect(request.referrer or url_for('auth.login'))

    @app.route('/robots.txt')
    def robots_txt():
        from flask import Response
        return Response('User-agent: *\nDisallow: /\n', mimetype='text/plain')

    # Template globals
    @app.context_processor
    def inject_globals():
        from flask import session
        user = None
        if 'user_id' in session:
            user = User.query.get(session['user_id'])
        return {
            'app_name': app.config.get('APP_NAME', 'Library OS'),
            'app_version': app.config.get('APP_VERSION', '2.0'),
            'company_name': app.config.get('COMPANY_NAME', 'Your School'),
            'currency': app.config.get('CURRENCY_SYMBOL', 'PKR'),
            'current_user': user,
            'has_logo': os.path.exists(os.path.join(app.static_folder, 'uswa-logo.png'))
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    # Initialize database and default admin
    with app.app_context():
        try:
            init_default_admin()
        except Exception:
            db.session.rollback()

    return app


def init_default_admin():
    """Create default admin user if no users exist."""
    if User.query.count() == 0:
        from flask import current_app
        admin_user = current_app.config.get('ADMIN_USERNAME', 'admin')
        admin_pass = current_app.config.get('ADMIN_PASSWORD')

        if not admin_pass:
            import secrets
            admin_pass = secrets.token_urlsafe(12)
            print(f"\n{'='*60}")
            print(f"WARNING: No ADMIN_PASSWORD set!")
            print(f"Generated temporary password: {admin_pass}")
            print(f"Set ADMIN_PASSWORD in your environment variables!")
            print(f"{'='*60}\n")

        admin = User(
            username=admin_user,
            full_name='System Administrator',
            role='ADMIN'
        )
        admin.set_password(admin_pass)
        db.session.add(admin)
        db.session.commit()
        print(f"Default admin created: {admin_user}")


# Import render_template here to avoid circular imports in error handlers
from flask import render_template
