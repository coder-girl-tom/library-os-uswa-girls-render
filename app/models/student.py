"""Student model."""
from datetime import datetime
from . import db


class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(150), nullable=False, index=True)
    class_name = db.Column(db.String(50), nullable=True, index=True)
    section = db.Column(db.String(20), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    enrollment_year = db.Column(db.Integer, default=lambda: datetime.utcnow().year)
    address = db.Column(db.Text)
    fine_balance = db.Column(db.Float, default=0.0, nullable=False)
    total_fines_paid = db.Column(db.Float, default=0.0, nullable=False)
    books_borrowed = db.Column(db.Integer, default=0, nullable=False)
    books_returned = db.Column(db.Integer, default=0, nullable=False)
    books_overdue = db.Column(db.Integer, default=0, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    issued_records = db.relationship('IssuedRecord', backref='student', lazy=True, cascade='all, delete-orphan')
    borrow_history = db.relationship('BorrowHistory', backref='student', lazy=True, cascade='all, delete-orphan')
    fine_history = db.relationship('StudentFineReport', backref='student', lazy=True, cascade='all, delete-orphan')
    notes = db.relationship('StudentNote', backref='student', lazy=True, cascade='all, delete-orphan')
    wishlist = db.relationship('StudentWishlist', backref='student', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'full_name': self.full_name,
            'class_name': self.class_name,
            'section': self.section,
            'phone': self.phone,
            'email': self.email,
            'enrollment_year': self.enrollment_year,
            'fine_balance': self.fine_balance,
            'books_borrowed': self.books_borrowed,
            'books_returned': self.books_returned,
            'books_overdue': self.books_overdue,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
