"""Reports and leaderboard routes."""
from flask import Blueprint, render_template, request, current_app
from datetime import datetime
from sqlalchemy import func

from app.models import db, Book, Student, IssuedRecord, BorrowHistory, StudentFineReport
from app.utils import login_required

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/issued')
@login_required
def issued_books():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'active').strip()

    query = IssuedRecord.query
    if status == 'active':
        query = query.filter_by(is_returned=False)
    elif status == 'overdue':
        query = query.filter(IssuedRecord.is_returned == False,
                             IssuedRecord.due_date < datetime.utcnow())
    elif status == 'returned':
        query = query.filter_by(is_returned=True)

    issued = query.order_by(IssuedRecord.issue_date.desc()).paginate(
        page=page, per_page=current_app.config.get('ITEMS_PER_PAGE', 20)
    )
    return render_template('reports/issued.html', issued=issued, status=status, now=datetime.utcnow())


@reports_bp.route('/reports')
@login_required
def reports_page():
    total_books = Book.query.count()
    total_students = Student.query.count()
    total_issued = IssuedRecord.query.filter_by(is_returned=False).count()
    total_returned = BorrowHistory.query.filter(BorrowHistory.returned_date != None).count()

    top_borrowers = db.session.query(Student, func.count(BorrowHistory.id))\
        .join(BorrowHistory).group_by(Student.id)\
        .order_by(func.count(BorrowHistory.id).desc()).limit(10).all()

    top_books = db.session.query(Book, func.count(BorrowHistory.id))\
        .join(BorrowHistory).group_by(Book.id)\
        .order_by(func.count(BorrowHistory.id).desc()).limit(10).all()

    pending_fines = StudentFineReport.query.filter_by(payment_status='PENDING').all()
    total_pending = sum(f.amount for f in pending_fines)

    overdue_books = IssuedRecord.query.filter(
        IssuedRecord.is_returned == False,
        IssuedRecord.due_date < datetime.utcnow()
    ).all()

    low_stock_books = Book.query.filter(
        Book.available_copies <= current_app.config.get('LOW_STOCK_THRESHOLD', 2),
        Book.status == 'AVAILABLE'
    ).order_by(Book.available_copies.asc()).all()

    return render_template('reports/reports.html',
        total_books=total_books, total_students=total_students,
        total_issued=total_issued, total_returned=total_returned,
        top_borrowers=top_borrowers, top_books=top_books,
        pending_fines=pending_fines, total_pending=total_pending,
        overdue_books=overdue_books, low_stock_books=low_stock_books,
        LOW_STOCK_THRESHOLD=current_app.config.get('LOW_STOCK_THRESHOLD', 2),
        now=datetime.utcnow()
    )


@reports_bp.route('/leaderboard')
@login_required
def leaderboard():
    borrowers = db.session.query(Student, func.count(BorrowHistory.id).label('borrow_count'))\
        .outerjoin(BorrowHistory).group_by(Student.id)\
        .order_by(func.count(BorrowHistory.id).desc()).all()
    return render_template('reports/leaderboard.html', borrowers=borrowers, enumerate=enumerate)
