"""Student management routes."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from sqlalchemy import or_
from datetime import datetime

from app.models import db, Student, Book, IssuedRecord, BorrowHistory, StudentFineReport, StudentNote, StudentWishlist
from app.utils import login_required, admin_required, log_activity, sanitize_input

students_bp = Blueprint('students', __name__)


@students_bp.route('/students')
@login_required
def list_students():
    page = request.args.get('page', 1, type=int)
    search = sanitize_input(request.args.get('search', ''), max_length=100)
    class_filter = sanitize_input(request.args.get('class', ''), max_length=50)

    query = Student.query
    if search:
        query = query.filter(or_(
            Student.full_name.ilike(f'%{search}%'),
            Student.student_id.ilike(f'%{search}%'),
            Student.email.ilike(f'%{search}%')
        ))
    if class_filter:
        query = query.filter_by(class_name=class_filter)

    students = query.paginate(page=page, per_page=current_app.config.get('ITEMS_PER_PAGE', 20))
    classes = db.session.query(Student.class_name).distinct().all()
    return render_template('students/list.html', students=students, classes=classes,
                           search=search, class_filter=class_filter)


@students_bp.route('/students/add', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        try:
            sid = sanitize_input(request.form.get('student_id', ''), max_length=50)
            if not sid:
                flash('Student ID is required.', 'danger')
                return render_template('students/add.html')

            if Student.query.filter_by(student_id=sid).first():
                flash('Student ID already exists!', 'danger')
                return render_template('students/add.html')

            full_name = sanitize_input(request.form.get('full_name', ''), max_length=150)
            if not full_name:
                flash('Full name is required.', 'danger')
                return render_template('students/add.html')

            student = Student(
                student_id=sid,
                full_name=full_name,
                enrollment_year=datetime.utcnow().year,
                email=sanitize_input(request.form.get('email', ''), max_length=100) or None,
                phone=sanitize_input(request.form.get('phone', ''), max_length=20) or None,
                class_name=sanitize_input(request.form.get('class_name', ''), max_length=50) or None,
                section=sanitize_input(request.form.get('section', ''), max_length=20) or None,
                address=sanitize_input(request.form.get('address', ''), max_length=500) or None
            )
            db.session.add(student)
            db.session.commit()
            log_activity(session['user_id'], 'CREATE', 'Student', student.id,
                         f'Student added: {student.full_name} (ID: {sid})')
            flash(f'Student "{student.full_name}" added!', 'success')
            return redirect(url_for('students.list_students'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding student: {str(e)}', 'danger')

    return render_template('students/add.html')


@students_bp.route('/students/<int:student_id>')
@login_required
def profile(student_id):
    student = Student.query.get_or_404(student_id)
    active_issues = IssuedRecord.query.filter_by(student_id=student_id, is_returned=False).all()
    history = BorrowHistory.query.filter_by(student_id=student_id).order_by(BorrowHistory.issue_date.desc()).all()
    fines = StudentFineReport.query.filter_by(student_id=student_id).order_by(StudentFineReport.issued_date.desc()).all()
    notes = StudentNote.query.filter_by(student_id=student_id).order_by(StudentNote.created_at.desc()).all()
    wishlist = StudentWishlist.query.filter_by(student_id=student_id).order_by(StudentWishlist.added_at.desc()).all()
    all_books = Book.query.order_by(Book.title).all()
    wishlist_book_ids = {w.book_id for w in wishlist}

    return render_template('students/profile.html', student=student,
                           active_issues=active_issues, history=history,
                           fines=fines, notes=notes, wishlist=wishlist,
                           all_books=all_books, wishlist_book_ids=wishlist_book_ids,
                           now=datetime.utcnow())


@students_bp.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    if request.method == 'POST':
        try:
            student.full_name = sanitize_input(request.form.get('full_name', ''), max_length=150)
            student.email = sanitize_input(request.form.get('email', ''), max_length=100) or None
            student.phone = sanitize_input(request.form.get('phone', ''), max_length=20) or None
            student.class_name = sanitize_input(request.form.get('class_name', ''), max_length=50) or None
            student.section = sanitize_input(request.form.get('section', ''), max_length=20) or None
            student.address = sanitize_input(request.form.get('address', ''), max_length=500) or None
            db.session.commit()
            log_activity(session['user_id'], 'UPDATE', 'Student', student.id, f'Student updated: {student.full_name}')
            flash('Student updated successfully!', 'success')
            return redirect(url_for('students.profile', student_id=student_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating student: {str(e)}', 'danger')

    return render_template('students/edit.html', student=student)


@students_bp.route('/students/<int:student_id>/delete', methods=['POST'])
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    name = student.full_name
    try:
        db.session.delete(student)
        db.session.commit()
        log_activity(session['user_id'], 'DELETE', 'Student', student_id, f'Student deleted: {name}')
        flash(f'Student "{name}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting student: {str(e)}', 'danger')
    return redirect(url_for('students.list_students'))


@students_bp.route('/students/<int:student_id>/notes/add', methods=['POST'])
@login_required
def add_note(student_id):
    student = Student.query.get_or_404(student_id)
    content = sanitize_input(request.form.get('content', ''), max_length=2000)
    if not content:
        flash('Note cannot be empty.', 'danger')
        return redirect(url_for('students.profile', student_id=student_id))

    try:
        note = StudentNote(student_id=student_id, user_id=session['user_id'], content=content)
        db.session.add(note)
        db.session.commit()
        log_activity(session['user_id'], 'CREATE', 'StudentNote', note.id,
                     f'Note added for student: {student.full_name}')
        flash('Note added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding note: {str(e)}', 'danger')
    return redirect(url_for('students.profile', student_id=student_id))


@students_bp.route('/students/<int:student_id>/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_note(student_id, note_id):
    from app.models import User
    note = StudentNote.query.get_or_404(note_id)
    user = User.query.get(session['user_id'])
    if note.user_id != session['user_id'] and not user.is_admin():
        flash('You can only delete your own notes.', 'danger')
        return redirect(url_for('students.profile', student_id=student_id))

    try:
        db.session.delete(note)
        db.session.commit()
        flash('Note deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting note: {str(e)}', 'danger')
    return redirect(url_for('students.profile', student_id=student_id))


@students_bp.route('/students/<int:student_id>/wishlist/add', methods=['POST'])
@admin_required
def add_wishlist(student_id):
    student = Student.query.get_or_404(student_id)
    book_id = request.form.get('book_id', type=int)
    wish_note = sanitize_input(request.form.get('wish_note', ''), max_length=255)

    if not book_id:
        flash('Please select a book.', 'danger')
        return redirect(url_for('students.profile', student_id=student_id))

    book = Book.query.get_or_404(book_id)
    existing = StudentWishlist.query.filter_by(student_id=student_id, book_id=book_id).first()
    if existing:
        flash('This book is already on the wishlist.', 'warning')
        return redirect(url_for('students.profile', student_id=student_id))

    try:
        item = StudentWishlist(student_id=student_id, book_id=book_id,
                               added_by=session['user_id'], note=wish_note or None)
        db.session.add(item)
        db.session.commit()
        log_activity(session['user_id'], 'CREATE', 'StudentWishlist', item.id,
                     f'Wishlist: {book.title} added for {student.full_name}')
        flash(f'"{book.title}" added to wishlist!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding to wishlist: {str(e)}', 'danger')
    return redirect(url_for('students.profile', student_id=student_id))


@students_bp.route('/students/<int:student_id>/wishlist/<int:item_id>/delete', methods=['POST'])
@admin_required
def delete_wishlist(student_id, item_id):
    item = StudentWishlist.query.get_or_404(item_id)
    try:
        db.session.delete(item)
        db.session.commit()
        flash('Wishlist item removed.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing wishlist item: {str(e)}', 'danger')
    return redirect(url_for('students.profile', student_id=student_id))
