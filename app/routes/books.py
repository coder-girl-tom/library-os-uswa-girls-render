"""Book management routes."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, current_app
from sqlalchemy import or_

from app.models import db, Book
from app.utils import login_required, admin_required, log_activity, sanitize_input

books_bp = Blueprint('books', __name__)


@books_bp.route('/books')
@login_required
def list_books():
    page = request.args.get('page', 1, type=int)
    search = sanitize_input(request.args.get('search', ''), max_length=100)
    category = sanitize_input(request.args.get('category', ''), max_length=50)
    stock_filter = request.args.get('stock', '').strip()

    query = Book.query
    if search:
        query = query.filter(or_(
            Book.title.ilike(f'%{search}%'),
            Book.author.ilike(f'%{search}%'),
            Book.isbn.ilike(f'%{search}%'),
            Book.accession_number.ilike(f'%{search}%')
        ))
    if category:
        query = query.filter_by(category=category)
    if stock_filter == 'low':
        threshold = current_app.config.get('LOW_STOCK_THRESHOLD', 2)
        query = query.filter(Book.available_copies <= threshold)
    elif stock_filter == 'out':
        query = query.filter(Book.available_copies == 0)

    books = query.paginate(page=page, per_page=current_app.config.get('ITEMS_PER_PAGE', 20))
    categories = db.session.query(Book.category).distinct().all()

    return render_template('books/list.html', books=books, categories=categories,
                           search=search, category=category, stock_filter=stock_filter,
                           LOW_STOCK_THRESHOLD=current_app.config.get('LOW_STOCK_THRESHOLD', 2))


@books_bp.route('/books/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        try:
            accession = sanitize_input(request.form.get('accession_number', ''), max_length=100) or None
            isbn = sanitize_input(request.form.get('isbn', ''), max_length=20) or None
            title = sanitize_input(request.form.get('title', ''), max_length=255)
            author = sanitize_input(request.form.get('author', ''), max_length=150)
            publisher = sanitize_input(request.form.get('publisher', ''), max_length=150) or None
            category = sanitize_input(request.form.get('category', ''), max_length=100) or None
            publication_year = request.form.get('publication_year', type=int) or None
            purchase_price = float(request.form.get('purchase_price', 0) or 0)
            quantity = int(request.form.get('quantity', 1))
            shelf_location = sanitize_input(request.form.get('shelf_location', ''), max_length=100) or None
            description = sanitize_input(request.form.get('description', ''), max_length=5000) or None

            if not title or not author:
                flash('Title and author are required.', 'danger')
                return render_template('books/add.html')

            # Auto-generate accession if not provided
            if not accession:
                from datetime import datetime
                from uuid import uuid4
                accession = f'ACC-{int(datetime.utcnow().timestamp())}-{uuid4().hex[:6]}'

            # Check for duplicate accession or ISBN
            if accession and Book.query.filter_by(accession_number=accession).first():
                flash('Accession number already exists.', 'danger')
                return render_template('books/add.html')
            if isbn and Book.query.filter_by(isbn=isbn).first():
                flash('ISBN already exists.', 'danger')
                return render_template('books/add.html')

            book = Book(
                accession_number=accession,
                isbn=isbn,
                title=title,
                author=author,
                publisher=publisher,
                category=category,
                publication_year=publication_year,
                purchase_price=purchase_price,
                quantity=quantity,
                available_copies=quantity,
                shelf_location=shelf_location,
                description=description
            )
            db.session.add(book)
            db.session.commit()
            log_activity(session['user_id'], 'CREATE', 'Book', book.id, f'Book added: {book.title}')
            flash(f'Book "{book.title}" added successfully!', 'success')
            return redirect(url_for('books.list_books'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding book: {str(e)}', 'danger')

    return render_template('books/add.html')


@books_bp.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    if request.method == 'POST':
        try:
            book.accession_number = sanitize_input(request.form.get('accession_number', ''), max_length=100) or None
            book.title = sanitize_input(request.form.get('title', ''), max_length=255)
            book.author = sanitize_input(request.form.get('author', ''), max_length=150)
            book.isbn = sanitize_input(request.form.get('isbn', ''), max_length=20) or None
            book.publisher = sanitize_input(request.form.get('publisher', ''), max_length=150) or None
            book.category = sanitize_input(request.form.get('category', ''), max_length=100) or None
            book.publication_year = request.form.get('publication_year', type=int) or None
            book.quantity = int(request.form.get('quantity', 1))
            book.available_copies = max(0, min(book.available_copies, book.quantity))
            book.purchase_price = float(request.form.get('purchase_price', 0) or 0)
            book.shelf_location = sanitize_input(request.form.get('shelf_location', ''), max_length=100) or None
            book.description = sanitize_input(request.form.get('description', ''), max_length=5000) or None

            db.session.commit()
            log_activity(session['user_id'], 'UPDATE', 'Book', book.id, f'Book updated: {book.title}')
            flash('Book updated successfully!', 'success')
            return redirect(url_for('books.list_books'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating book: {str(e)}', 'danger')

    return render_template('books/edit.html', book=book)


@books_bp.route('/books/<int:book_id>/delete', methods=['POST'])
@admin_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    title = book.title
    try:
        db.session.delete(book)
        db.session.commit()
        log_activity(session['user_id'], 'DELETE', 'Book', book_id, f'Book deleted: {title}')
        flash(f'Book "{title}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting book: {str(e)}', 'danger')
    return redirect(url_for('books.list_books'))


@books_bp.route('/admin/books/<int:book_id>/enrich', methods=['POST'])
@admin_required
def enrich_book(book_id):
    if not current_app.config.get('FEATURES', {}).get('ai_enrichment'):
        flash('AI enrichment is disabled.', 'warning')
        return redirect(url_for('books.list_books'))

    from app.services.gemini_service import generate_summary_and_tags, generate_embedding
    book = Book.query.get_or_404(book_id)
    try:
        out = generate_summary_and_tags(book.title, book.author, book.description or '')
        import json as _json
        try:
            parsed = _json.loads(out)
            summary = parsed.get('summary') or parsed.get('Summary') or ''
            tags = parsed.get('tags') or parsed.get('Tags') or []
        except Exception:
            summary = out
            tags = []

        book.summary = summary
        book.tags = ','.join(tags) if isinstance(tags, (list, tuple)) else (tags or '')

        try:
            emb = generate_embedding((book.title or '') + '\n' + (book.description or ''))
            book.embedding_json = emb
        except Exception:
            pass

        db.session.commit()
        flash('Book enriched successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Enrichment failed: {str(e)}', 'danger')
    return redirect(url_for('books.list_books'))


@books_bp.route('/admin/books/enrich_batch', methods=['POST'])
@admin_required
def enrich_batch():
    if not current_app.config.get('FEATURES', {}).get('ai_enrichment'):
        flash('AI enrichment is disabled.', 'warning')
        return redirect(url_for('books.list_books'))

    from app.services.gemini_service import generate_summary_and_tags, generate_embedding
    limit = int(request.form.get('limit', 100))
    last_id = int(request.form.get('last_id', 0))

    try:
        books = Book.query.filter(Book.id > last_id).order_by(Book.id).limit(limit).all()
        for b in books:
            try:
                out = generate_summary_and_tags(b.title, b.author, b.description or '')
                import json as _json
                try:
                    parsed = _json.loads(out)
                    summary = parsed.get('summary') or ''
                    tags = parsed.get('tags') or []
                except Exception:
                    summary = out
                    tags = []
                b.summary = summary
                b.tags = ','.join(tags) if isinstance(tags, (list, tuple)) else (tags or '')
                try:
                    emb = generate_embedding((b.title or '') + '\n' + (b.description or ''))
                    b.embedding_json = emb
                except Exception:
                    pass
                db.session.commit()
            except Exception:
                db.session.rollback()

        flash(f'Batch enrichment completed ({len(books)} books).', 'success')
    except Exception as e:
        flash(f'Batch enrichment failed: {str(e)}', 'danger')
    return redirect(url_for('books.list_books'))
