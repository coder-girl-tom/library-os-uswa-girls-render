"""User (Librarian) model."""
from datetime import datetime
from flask_bcrypt import Bcrypt
from . import db

bcrypt = Bcrypt()


class User(db.Model):
    __tablename__ = 'librarians'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(150))
    role = db.Column(db.String(50), default='LIBRARIAN', nullable=False)
    recovery_answer_hash = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notes = db.relationship('StudentNote', backref='author', lazy=True, cascade='all, delete-orphan')
    wishlist_additions = db.relationship('StudentWishlist', backref='added_by_user', lazy=True)
    notices = db.relationship('Notice', backref='author', lazy=True, cascade='all, delete-orphan')
    elibrary_uploads = db.relationship('ELibraryBook', backref='uploader', lazy=True)
    activity_logs = db.relationship('ActivityLog', backref='user', lazy=True)

    def set_password(self, password):
        """Hash and store password."""
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        """Verify password against hash."""
        try:
            return bcrypt.check_password_hash(self.password_hash, password)
        except Exception:
            return False

    def set_recovery_answer(self, answer):
        """Hash and store recovery answer."""
        self.recovery_answer_hash = bcrypt.generate_password_hash(answer).decode('utf-8')

    def check_recovery_answer(self, answer):
        """Verify recovery answer."""
        if not self.recovery_answer_hash:
            return False
        try:
            return bcrypt.check_password_hash(self.recovery_answer_hash, answer)
        except Exception:
            return False

    def is_admin(self):
        return self.role == 'ADMIN'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
