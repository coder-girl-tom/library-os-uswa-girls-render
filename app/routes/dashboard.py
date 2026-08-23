"""Dashboard and main page routes."""
from flask import Blueprint, render_template, redirect, url_for, session
from datetime import datetime, timedelta
from sqlalchemy import extract, func

from app.models import db, Book, Student, IssuedRecord, BorrowHistory, StudentFineReport
from app.utils import login_required

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard.index_dashboard'))
    return redirect(url_for('auth.login'))


@dashboard_bp.route('/dashboard')
@login_required
def index_dashboard():
    total_books = Book.query.count()
    total_students = Student.query.count()
    issued_count = IssuedRecord.query.filter_by(is_returned=False).count()
    overdue_count = IssuedRecord.query.filter(
        IssuedRecord.is_returned == False,
        IssuedRecord.due_date < datetime.utcnow()
    ).count()
    total_fines = db.session.query(func.sum(StudentFineReport.amount)).filter_by(
        payment_status='PENDING'
    ).scalar() or 0.0
    recent_issues = IssuedRecord.query.order_by(IssuedRecord.issue_date.desc()).limit(5).all()

    low_stock_books = Book.query.filter(
        Book.available_copies <= 2,
        Book.status == 'AVAILABLE'
    ).order_by(Book.available_copies.asc()).limit(10).all()

    # Monthly borrowing chart data (last 6 months)
    months_labels = []
    months_data = []
    for i in range(5, -1, -1):
        dt = datetime.utcnow() - timedelta(days=30 * i)
        label = dt.strftime('%b %Y')
        months_labels.append(label)
        count = BorrowHistory.query.filter(
            extract('month', BorrowHistory.issue_date) == dt.month,
            extract('year', BorrowHistory.issue_date) == dt.year
        ).count()
        months_data.append(count)

    # Category distribution
    cat_data = db.session.query(Book.category, func.count(Book.id))\
        .filter(Book.category != None, Book.category != '')\
        .group_by(Book.category)\
        .order_by(func.count(Book.id).desc())\
        .limit(6).all()
    cat_labels = [c[0] for c in cat_data]
    cat_counts = [c[1] for c in cat_data]

    return render_template('dashboard.html',
        total_books=total_books,
        total_students=total_students,
        issued_count=issued_count,
        overdue_count=overdue_count,
        total_fines=total_fines,
        recent_issues=recent_issues,
        low_stock_books=low_stock_books,
        months_labels=months_labels,
        months_data=months_data,
        cat_labels=cat_labels,
        cat_counts=cat_counts,
        now=datetime.utcnow()
    )
