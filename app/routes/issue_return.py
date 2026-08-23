"""Issue and return book routes."""
from flask import Blueprint, render_template, request, session, jsonify, current_app
from datetime import datetime, timedelta

from app.models import db, Student, Book, IssuedRecord, BorrowHistory, StudentFineReport
from app.utils import login_required, log_activity

issue_bp = Blueprint('issue', __name__)


@issue_bp.route('/issue-return')
@login_required
def issue_return_page():
    students = Student.query.filter_by(is_active=True).all()
    books = Book.query.filter(Book.available_copies > 0).all()
    issued = IssuedRecord.query.filter_by(is_returned=False).all()

    students_data = [{'id': s.id, 'student_id': s.student_id, 'name': s.full_name, 'class_name': s.class_name or ''} for s in students]
    books_data = [{'id': b.id, 'title': b.title, 'author': b.author or '',
                   'accession_number': b.accession_number or '',
                   'available_copies': b.available_copies,
                   'low_stock': b.is_low_stock} for b in books]
    issued_data = [{'id': i.id, 'student': {'name': i.student.full_name},
                    'book': {'title': i.book.title}} for i in issued]

    return render_template('issue_return.html', students=students_data,
                           books=books_data, issued=issued_data)


@issue_bp.route('/api/issue-book', methods=['POST'])
@login_required
def api_issue_book():
    try:
        data = request.get_json()
        student_id = data.get('student_id')
        book_id = data.get('book_id')
        days = int(data.get('days', current_app.config.get('DEFAULT_LOAN_DURATION', 10)))

        # Validate loan duration
        min_days = current_app.config.get('MIN_LOAN_DURATION', 1)
        max_days = current_app.config.get('MAX_LOAN_DURATION', 30)
        days = max(min_days, min(days, max_days))

        student = Student.query.get(student_id)
        book = Book.query.get(book_id)

        if not student or not book:
            return jsonify({'error': 'Student or book not found'}), 404
        if not student.is_active:
            return jsonify({'error': 'Student account is inactive'}), 400
        if book.available_copies <= 0:
            return jsonify({'error': 'No copies available'}), 400

        existing = IssuedRecord.query.filter_by(
            student_id=student_id, book_id=book_id, is_returned=False
        ).first()
        if existing:
            return jsonify({'error': 'This student already has this book'}), 400

        issue_date = datetime.utcnow()
        due_date = issue_date + timedelta(days=days)

        issued = IssuedRecord(
            student_id=student_id,
            book_id=book_id,
            issue_date=issue_date,
            due_date=due_date
        )
        book.available_copies -= 1
        student.books_borrowed += 1

        db.session.add(issued)
        db.session.commit()

        log_activity(session['user_id'], 'ISSUE', 'IssuedRecord', issued.id,
                     f'Book issued: {book.title} to {student.full_name}')

        return jsonify({
            'success': True,
            'message': 'Book issued successfully!',
            'low_stock_warning': book.is_low_stock,
            'available_copies': book.available_copies,
            'due_date': due_date.isoformat()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@issue_bp.route('/api/return-book', methods=['POST'])
@login_required
def api_return_book():
    try:
        data = request.get_json()
        issued_id = data.get('issued_id')
        condition = data.get('condition', 'good')

        issued = IssuedRecord.query.get(issued_id)
        if not issued or issued.is_returned:
            return jsonify({'error': 'Invalid or already returned'}), 404

        book = issued.book
        student = issued.student

        issued.is_returned = True
        issued.returned_date = datetime.utcnow()
        book.available_copies += 1
        student.books_returned += 1

        history = BorrowHistory(
            student_id=student.id,
            book_id=book.id,
            issue_date=issued.issue_date,
            due_date=issued.due_date,
            returned_date=issued.returned_date
        )

        fine_msg = ''
        currency = current_app.config.get('CURRENCY_SYMBOL', 'PKR')

        # Late fine
        if issued.returned_date > issued.due_date:
            days_late = (issued.returned_date - issued.due_date).days
            fine_rate = current_app.config.get('FINE_AMOUNT_PER_DAY', 5)
            fine_amount = days_late * fine_rate
            history.status = 'LATE'
            history.fine_paid = fine_amount
            student.fine_balance += fine_amount
            student.books_overdue = max(0, student.books_overdue - 1)

            fine_report = StudentFineReport(
                student_id=student.id,
                amount=fine_amount,
                description=f'Late return fine for {book.title}'
            )
            db.session.add(fine_report)
            fine_msg = f' Late fine of {currency} {fine_amount} applied.'
        else:
            history.status = 'ON_TIME'

        # Damage fine
        damage_msg = ''
        if condition and condition != 'good':
            price = book.purchase_price or 0
            if condition == 'minor':
                damage_fee = round(price * 0.2)
                desc = f'Minor damage fine for {book.title}'
            elif condition == 'major':
                damage_fee = round(price * 0.5)
                desc = f'Major damage fine for {book.title}'
            elif condition == 'lost':
                damage_fee = round(price)
                desc = f'Replacement fine for lost book {book.title}'
                book.status = 'LOST'
            else:
                damage_fee = 0
                desc = f'Damage fine for {book.title}'

            if damage_fee > 0:
                history.fine_paid = (history.fine_paid or 0) + damage_fee
                student.fine_balance += damage_fee
                fine_report = StudentFineReport(
                    student_id=student.id,
                    amount=damage_fee,
                    description=desc
                )
                db.session.add(fine_report)
                damage_msg = f' Damage fine of {currency} {damage_fee} applied.'

        db.session.add(history)
        db.session.commit()

        log_activity(session['user_id'], 'RETURN', 'IssuedRecord', issued.id,
                     f'Book returned: {book.title} from {student.full_name}. Condition: {condition}')

        return jsonify({
            'success': True,
            'message': f'Book returned successfully!{fine_msg}{damage_msg}'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
