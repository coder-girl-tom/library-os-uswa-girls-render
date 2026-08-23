"""E-Library digital book routes."""
import os
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, send_from_directory, current_app
from werkzeug.utils import secure_filename
from uuid import uuid4

from app.models import db, ELibraryBook
from app.utils import login_required, admin_required, log_activity, allowed_file

elib_bp = Blueprint('elibrary', __name__)


def get_elibrary_folder():
    folder = os.path.join(current_app.instance_path, 'elibrary_uploads')
    os.makedirs(folder, exist_ok=True)
    return folder


@elib_bp.route('/elibrary')
@login_required
def elibrary_page():
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()

    q = ELibraryBook.query
    if search:
        like = f'%{search}%'
        q = q.filter(db.or_(
            ELibraryBook.title.ilike(like),
            ELibraryBook.author.ilike(like),
            ELibraryBook.description.ilike(like)
        ))
    if category:
        q = q.filter(ELibraryBook.category == category)

    books = q.order_by(ELibraryBook.uploaded_at.desc()).all()
    categories = db.session.query(ELibraryBook.category).filter(ELibraryBook.category != None).distinct().all()
    categories = [c[0] for c in categories if c[0]]

    return render_template('elibrary/list.html', books=books, search=search,
                           category=category, categories=categories)


@elib_bp.route('/elibrary/upload', methods=['POST'])
@admin_required
def upload_book():
    title = request.form.get('title', '').strip()
    author = request.form.get('author', '').strip()
    description = request.form.get('description', '').strip()
    category = request.form.get('category', '').strip()

    if not title:
        flash('Title is required.', 'danger')
        return redirect(url_for('elibrary.elibrary_page'))

    if 'pdf_file' not in request.files:
        flash('No file selected.', 'danger')
        return redirect(url_for('elibrary.elibrary_page'))

    f = request.files['pdf_file']
    if f.filename == '':
        flash('No file selected.', 'danger')
        return redirect(url_for('elibrary.elibrary_page'))

    if not allowed_file(f.filename):
        flash('Only PDF files are allowed.', 'danger')
        return redirect(url_for('elibrary.elibrary_page'))

    original_name = secure_filename(f.filename)
    unique_name = f'{uuid4().hex}_{original_name}'
    save_path = os.path.join(get_elibrary_folder(), unique_name)
    f.save(save_path)
    file_size = os.path.getsize(save_path)

    ebook = ELibraryBook(
        title=title, author=author or None, description=description or None,
        category=category or None, filename=unique_name,
        original_filename=original_name, file_size=file_size,
        uploaded_by=session['user_id']
    )
    db.session.add(ebook)
    db.session.commit()
    log_activity(session['user_id'], 'CREATE', 'ELibraryBook', ebook.id, f'PDF uploaded: {title}')
    flash(f'"{title}" uploaded successfully.', 'success')
    return redirect(url_for('elibrary.elibrary_page'))


@elib_bp.route('/elibrary/<int:book_id>/read')
@login_required
def read_book(book_id):
    book = ELibraryBook.query.get_or_404(book_id)
    return render_template('elibrary/read.html', book=book)


@elib_bp.route('/elibrary/<int:book_id>/file')
@login_required
def book_file(book_id):
    book = ELibraryBook.query.get_or_404(book_id)
    return send_from_directory(get_elibrary_folder(), book.filename,
                               as_attachment=False,
                               download_name=book.original_filename)


@elib_bp.route('/elibrary/<int:book_id>/download')
@login_required
def download_book(book_id):
    book = ELibraryBook.query.get_or_404(book_id)
    return send_from_directory(get_elibrary_folder(), book.filename,
                               as_attachment=True,
                               download_name=book.original_filename)


@elib_bp.route('/elibrary/<int:book_id>/delete', methods=['POST'])
@admin_required
def delete_book(book_id):
    book = ELibraryBook.query.get_or_404(book_id)
    try:
        file_path = os.path.join(get_elibrary_folder(), book.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(book)
        db.session.commit()
        flash(f'"{book.title}" deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting: {str(e)}', 'danger')
    return redirect(url_for('elibrary.elibrary_page'))
