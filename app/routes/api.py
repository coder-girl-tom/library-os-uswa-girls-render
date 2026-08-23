"""REST API routes for AJAX and external integration."""
from flask import Blueprint, request, jsonify
from sqlalchemy import or_

from app.models import db, Book, Student, IssuedRecord
from app.utils import login_required, api_auth_required, sanitize_input

api_bp = Blueprint('api', __name__)


@api_bp.route('/api/search')
@login_required
def api_search():
    q = sanitize_input(request.args.get('q', ''), max_length=100)
    kind = request.args.get('kind', 'all')

    if len(q) < 2:
        return jsonify({'books': [], 'students': []})

    results = {'books': [], 'students': []}

    if kind in ('books', 'all'):
        books = Book.query.filter(
            or_(
                Book.title.ilike(f'%{q}%'),
                Book.author.ilike(f'%{q}%'),
                Book.isbn.ilike(f'%{q}%')
            )
        ).limit(6).all()
        results['books'] = [
            {'id': b.id, 'title': b.title, 'author': b.author,
             'available': b.available_copies, 'low_stock': b.is_low_stock,
             'out_of_stock': b.is_out_of_stock}
            for b in books
        ]

    if kind in ('students', 'all'):
        students = Student.query.filter(
            or_(
                Student.full_name.ilike(f'%{q}%'),
                Student.student_id.ilike(f'%{q}%')
            )
        ).limit(6).all()
        results['students'] = [
            {'id': s.id, 'name': s.full_name, 'student_id': s.student_id,
             'class_name': s.class_name or ''}
            for s in students
        ]

    return jsonify(results)


@api_bp.route('/api/stats')
@api_auth_required
def api_stats():
    from datetime import datetime
    from sqlalchemy import func

    total_books = Book.query.count()
    total_students = Student.query.count()
    issued = IssuedRecord.query.filter_by(is_returned=False).count()
    overdue = IssuedRecord.query.filter(
        IssuedRecord.is_returned == False,
        IssuedRecord.due_date < datetime.utcnow()
    ).count()

    return jsonify({
        'total_books': total_books,
        'total_students': total_students,
        'books_issued': issued,
        'books_overdue': overdue
    })
