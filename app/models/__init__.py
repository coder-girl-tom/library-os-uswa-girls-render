"""SQLAlchemy models for Library OS."""
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

from .user import User
from .book import Book
from .student import Student
from .issue import IssuedRecord, BorrowHistory, StudentFineReport
from .notice import Notice
from .elibrary import ELibraryBook
from .audit import ActivityLog, StudentNote, StudentWishlist, Backup, RevokedToken, RefreshToken

__all__ = [
    'db', 'migrate',
    'User', 'Book', 'Student',
    'IssuedRecord', 'BorrowHistory', 'StudentFineReport',
    'Notice', 'ELibraryBook',
    'ActivityLog', 'StudentNote', 'StudentWishlist',
    'Backup', 'RevokedToken', 'RefreshToken'
]
