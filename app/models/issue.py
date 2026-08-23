"""Issue/Return and fine models."""
from datetime import datetime
from . import db


class IssuedRecord(db.Model):
    __tablename__ = 'issues'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    returned_date = db.Column(db.DateTime)
    is_returned = db.Column(db.Boolean, default=False, nullable=False, index=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def is_overdue(self):
        return not self.is_returned and datetime.utcnow() > self.due_date

    @property
    def days_overdue(self):
        if self.is_returned:
            if self.returned_date and self.returned_date > self.due_date:
                return (self.returned_date - self.due_date).days
            return 0
        if self.is_overdue:
            return (datetime.utcnow() - self.due_date).days
        return 0

    @property
    def fine_amount(self):
        from flask import current_app
        rate = current_app.config.get('FINE_AMOUNT_PER_DAY', 5)
        return max(0, self.days_overdue * rate)

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'book_id': self.book_id,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'returned_date': self.returned_date.isoformat() if self.returned_date else None,
            'is_returned': self.is_returned,
            'is_overdue': self.is_overdue,
            'days_overdue': self.days_overdue,
            'fine_amount': self.fine_amount,
            'notes': self.notes,
        }


class BorrowHistory(db.Model):
    __tablename__ = 'book_copies'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    issue_date = db.Column(db.DateTime, nullable=False)
    due_date = db.Column(db.DateTime, nullable=False)
    returned_date = db.Column(db.DateTime)
    status = db.Column(db.String(50))
    fine_paid = db.Column(db.Float, default=0.0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'book_id': self.book_id,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'returned_date': self.returned_date.isoformat() if self.returned_date else None,
            'status': self.status,
            'fine_paid': self.fine_paid,
        }


class StudentFineReport(db.Model):
    __tablename__ = 'fines'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    payment_status = db.Column(db.String(50), default='PENDING', nullable=False, index=True)
    issued_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    paid_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'amount': self.amount,
            'description': self.description,
            'payment_status': self.payment_status,
            'issued_date': self.issued_date.isoformat() if self.issued_date else None,
            'paid_date': self.paid_date.isoformat() if self.paid_date else None,
        }
