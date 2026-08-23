"""
Production Configuration for Library OS
All secrets loaded from environment variables. No hardcoded values.
"""
import os
from datetime import timedelta


class Config:
    """Base configuration — all values from environment variables."""

    # Core Flask
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError("SECRET_KEY environment variable is required")

    # Database — PostgreSQL in production, SQLite fallback only for local dev
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///library.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.environ.get('DB_POOL_SIZE', 10)),
        'max_overflow': int(os.environ.get('DB_MAX_OVERFLOW', 20)),
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    # Session Security
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'false').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True

    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600  # 1 hour
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_NAME = 'library_os_session'

    # JWT
    JWT_SECRET = os.environ.get('JWT_SECRET') or SECRET_KEY
    JWT_ALGORITHM = 'HS256'
    JWT_EXP_DELTA_SECONDS = int(os.environ.get('JWT_EXP_DELTA_SECONDS', 3600))
    REFRESH_TOKEN_EXPIRES = int(os.environ.get('REFRESH_TOKEN_EXPIRES', 7 * 24 * 3600))

    # Application
    APP_NAME = os.environ.get('APP_NAME', 'Library OS')
    APP_VERSION = "2.0.0"
    COMPANY_NAME = os.environ.get('COMPANY_NAME', 'Your School')
    SUPPORT_EMAIL = os.environ.get('SUPPORT_EMAIL', 'support@school.edu')

    # Business Logic
    FINE_AMOUNT_PER_DAY = int(os.environ.get('FINE_AMOUNT_PER_DAY', 5))
    CURRENCY_SYMBOL = os.environ.get('CURRENCY_SYMBOL', 'PKR')
    DEFAULT_LOAN_DURATION = int(os.environ.get('DEFAULT_LOAN_DURATION', 10))
    MIN_LOAN_DURATION = int(os.environ.get('MIN_LOAN_DURATION', 1))
    MAX_LOAN_DURATION = int(os.environ.get('MAX_LOAN_DURATION', 30))
    LOW_STOCK_THRESHOLD = int(os.environ.get('LOW_STOCK_THRESHOLD', 2))

    # Pagination
    ITEMS_PER_PAGE = int(os.environ.get('ITEMS_PER_PAGE', 20))
    MAX_ITEMS_PER_PAGE = int(os.environ.get('MAX_ITEMS_PER_PAGE', 100))

    # Security
    MIN_PASSWORD_LENGTH = int(os.environ.get('MIN_PASSWORD_LENGTH', 8))
    REQUIRE_SPECIAL_CHARS = os.environ.get('REQUIRE_SPECIAL_CHARS', 'false').lower() == 'true'
    REQUIRE_NUMBERS = os.environ.get('REQUIRE_NUMBERS', 'false').lower() == 'true'

    # Features
    FEATURES = {
        'digital_books': os.environ.get('FEATURE_DIGITAL_BOOKS', 'true').lower() == 'true',
        'wishlist': os.environ.get('FEATURE_WISHLIST', 'true').lower() == 'true',
        'activity_logging': os.environ.get('FEATURE_ACTIVITY_LOGGING', 'true').lower() == 'true',
        'email_notifications': os.environ.get('FEATURE_EMAIL_NOTIFICATIONS', 'false').lower() == 'true',
        'ai_enrichment': os.environ.get('FEATURE_AI_ENRICHMENT', 'false').lower() == 'true',
    }

    # Email (optional)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'false').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@school.edu')

    # File Uploads
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max upload
    ALLOWED_EXTENSIONS = {'pdf'}

    # Backup
    BACKUP_ENCRYPTION_KEY = os.environ.get('BACKUP_ENCRYPTION_KEY')
    BACKUP_RETENTION_COUNT = int(os.environ.get('BACKUP_RETENTION_COUNT', 10))
    AUTO_BACKUP_ENABLED = os.environ.get('AUTO_BACKUP_ENABLED', 'false').lower() == 'true'

    # Admin defaults (only for first-run initialization)
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')  # Must be set or random generated

    # Search engine blocking
    ROBOTS_NOINDEX = os.environ.get('ROBOTS_NOINDEX', 'true').lower() == 'true'


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False
    SESSION_COOKIE_SECURE = False


class TestingConfig(Config):
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True


config_map = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}


def get_config():
    env = os.environ.get('FLASK_ENV', 'development')
    return config_map.get(env, config_map['default'])
