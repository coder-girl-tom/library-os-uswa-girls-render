"""Book catalog model."""
from datetime import datetime
from . import db


class Book(db.Model):
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True)
    accession_number = db.Column(db.String(100), unique=True, nullable=True, index=True)
    isbn = db.Column(db.String(20), unique=True, nullable=True, index=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    author = db.Column(db.String(150), nullable=False, index=True)
    publisher = db.Column(db.String(150), nullable=True)
    category = db.Column(db.String(100), nullable=True, index=True)
    publication_year = db.Column(db.Integer, nullable=True)
    purchase_price = db.Column(db.Float, default=0.0, nullable=False)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    available_copies = db.Column(db.Integer, default=1, nullable=False)
    shelf_location = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(50), default='AVAILABLE', nullable=False, index=True)
    description = db.Column(db.Text)
    summary = db.Column(db.Text)
    tags = db.Column(db.String(500))
    embedding_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    issued_records = db.relationship('IssuedRecord', backref='book', lazy=True, cascade='all, delete-orphan')
    borrow_history = db.relationship('BorrowHistory', backref='book', lazy=True, cascade='all, delete-orphan')
    wishlisted_by = db.relationship('StudentWishlist', backref='book', lazy=True)

    @property
    def is_low_stock(self):
        from flask import current_app
        threshold = current_app.config.get('LOW_STOCK_THRESHOLD', 2)
        return 0 < self.available_copies <= threshold

    @property
    def is_out_of_stock(self):
        return self.available_copies == 0

    def to_dict(self):
        return {
            'id': self.id,
            'accession_number': self.accession_number,
            'isbn': self.isbn,
            'title': self.title,
            'author': self.author,
            'publisher': self.publisher,
            'category': self.category,
            'publication_year': self.publication_year,
            'purchase_price': self.purchase_price,
            'quantity': self.quantity,
            'available_copies': self.available_copies,
            'shelf_location': self.shelf_location,
            'status': self.status,
            'description': self.description,
            'summary': self.summary,
            'tags': self.tags,
            'is_low_stock': self.is_low_stock,
            'is_out_of_stock': self.is_out_of_stock,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
