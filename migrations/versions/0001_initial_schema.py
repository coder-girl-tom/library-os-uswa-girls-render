"""Initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-07-12 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # ── librarians (User) ────────────────────────────────────────────────
    op.create_table(
        'librarians',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(length=100), nullable=False, index=True, unique=True),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=150)),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='LIBRARIAN'),
        sa.Column('recovery_answer_hash', sa.String(length=255)),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
    )

    # ── books ────────────────────────────────────────────────────────────
    op.create_table(
        'books',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('accession_number', sa.String(length=100), nullable=True, unique=True, index=True),
        sa.Column('isbn', sa.String(length=20), nullable=True, unique=True, index=True),
        sa.Column('title', sa.String(length=255), nullable=False, index=True),
        sa.Column('author', sa.String(length=150), nullable=False, index=True),
        sa.Column('publisher', sa.String(length=150), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True, index=True),
        sa.Column('publication_year', sa.Integer(), nullable=True),
        sa.Column('purchase_price', sa.Float(), nullable=False, server_default='0'),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('available_copies', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('shelf_location', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='AVAILABLE', index=True),
        sa.Column('description', sa.Text()),
        sa.Column('summary', sa.Text()),
        sa.Column('tags', sa.String(length=500)),
        sa.Column('embedding_json', sa.Text()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
    )

    # ── students ─────────────────────────────────────────────────────────
    op.create_table(
        'students',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.String(length=50), nullable=False, unique=True, index=True),
        sa.Column('full_name', sa.String(length=150), nullable=False, index=True),
        sa.Column('class_name', sa.String(length=50), nullable=True, index=True),
        sa.Column('section', sa.String(length=20), nullable=True),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('email', sa.String(length=100), nullable=True),
        sa.Column('enrollment_year', sa.Integer()),
        sa.Column('address', sa.Text()),
        sa.Column('fine_balance', sa.Float(), nullable=False, server_default='0'),
        sa.Column('total_fines_paid', sa.Float(), nullable=False, server_default='0'),
        sa.Column('books_borrowed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('books_returned', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('books_overdue', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
    )

    # ── issues (IssuedRecord) ────────────────────────────────────────────
    op.create_table(
        'issues',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False, index=True),
        sa.Column('book_id', sa.Integer(), sa.ForeignKey('books.id'), nullable=False, index=True),
        sa.Column('issue_date', sa.DateTime(), nullable=False),
        sa.Column('due_date', sa.DateTime(), nullable=False),
        sa.Column('returned_date', sa.DateTime()),
        sa.Column('is_returned', sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )

    # ── book_copies (BorrowHistory) ─────────────────────────────────────
    op.create_table(
        'book_copies',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False, index=True),
        sa.Column('book_id', sa.Integer(), sa.ForeignKey('books.id'), nullable=False, index=True),
        sa.Column('issue_date', sa.DateTime(), nullable=False),
        sa.Column('due_date', sa.DateTime(), nullable=False),
        sa.Column('returned_date', sa.DateTime()),
        sa.Column('status', sa.String(length=50)),
        sa.Column('fine_paid', sa.Float(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )

    # ── fines (StudentFineReport) ───────────────────────────────────────
    op.create_table(
        'fines',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False, index=True),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('payment_status', sa.String(length=50), nullable=False, server_default='PENDING', index=True),
        sa.Column('issued_date', sa.DateTime(), nullable=False),
        sa.Column('paid_date', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )

    # ── notices ──────────────────────────────────────────────────────────
    op.create_table(
        'notices',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('is_pinned', sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
        sa.Column('author_id', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
    )

    # ── elibrary_books ───────────────────────────────────────────────────
    op.create_table(
        'elibrary_books',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(length=255), nullable=False, index=True),
        sa.Column('author', sa.String(length=150), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True, index=True),
        sa.Column('filename', sa.String(length=300), nullable=False),
        sa.Column('original_filename', sa.String(length=300), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('uploaded_by', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
    )

    # ── audit_logs (ActivityLog) ────────────────────────────────────────
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=True),
        sa.Column('action', sa.String(length=255), nullable=False, index=True),
        sa.Column('entity_type', sa.String(length=50), nullable=True, index=True),
        sa.Column('entity_id', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text()),
        sa.Column('ip_address', sa.String(length=100)),
        sa.Column('user_agent', sa.String(length=255)),
        sa.Column('timestamp', sa.DateTime(), nullable=False, index=True),
    )

    # ── student_notes ────────────────────────────────────────────────────
    op.create_table(
        'student_notes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime()),
    )

    # ── student_wishlist ─────────────────────────────────────────────────
    op.create_table(
        'student_wishlist',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False, index=True),
        sa.Column('book_id', sa.Integer(), sa.ForeignKey('books.id'), nullable=False, index=True),
        sa.Column('added_by', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=False),
        sa.Column('note', sa.String(length=255)),
        sa.Column('added_at', sa.DateTime(), nullable=False),
    )

    # ── backups ──────────────────────────────────────────────────────────
    op.create_table(
        'backups',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('storage', sa.String(length=50), server_default='local'),
        sa.Column('size', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )

    # ── revoked_tokens ───────────────────────────────────────────────────
    op.create_table(
        'revoked_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('jti', sa.String(length=64), nullable=False, unique=True, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=True),
        sa.Column('revoked_at', sa.DateTime(), nullable=False),
    )

    # ── refresh_tokens ───────────────────────────────────────────────────
    op.create_table(
        'refresh_tokens',
        sa.Column('token', sa.String(length=64), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('librarians.id'), nullable=False, index=True),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table('refresh_tokens')
    op.drop_table('revoked_tokens')
    op.drop_table('backups')
    op.drop_table('student_wishlist')
    op.drop_table('student_notes')
    op.drop_table('audit_logs')
    op.drop_table('elibrary_books')
    op.drop_table('notices')
    op.drop_table('fines')
    op.drop_table('book_copies')
    op.drop_table('issues')
    op.drop_table('students')
    op.drop_table('books')
    op.drop_table('librarians')
