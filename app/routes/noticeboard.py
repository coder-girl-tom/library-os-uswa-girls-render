"""Noticeboard routes."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from app.models import db, Notice
from app.utils import login_required, admin_required, log_activity

notice_bp = Blueprint('noticeboard', __name__)


@notice_bp.route('/noticeboard')
@login_required
def noticeboard_page():
    notices = Notice.query.order_by(Notice.is_pinned.desc(), Notice.created_at.desc()).all()
    return render_template('noticeboard.html', notices=notices)


@notice_bp.route('/noticeboard/add', methods=['POST'])
@admin_required
def add_notice():
    title = request.form.get('title', '').strip()
    body = request.form.get('body', '').strip()
    is_pinned = request.form.get('is_pinned') == '1'

    if not title or not body:
        flash('Title and body are required.', 'danger')
        return redirect(url_for('noticeboard.noticeboard_page'))

    notice = Notice(title=title, body=body, is_pinned=is_pinned, author_id=session['user_id'])
    db.session.add(notice)
    db.session.commit()
    log_activity(session['user_id'], 'CREATE', 'Notice', notice.id, f'Notice posted: {title}')
    flash('Notice posted.', 'success')
    return redirect(url_for('noticeboard.noticeboard_page'))


@notice_bp.route('/noticeboard/<int:notice_id>/pin', methods=['POST'])
@admin_required
def pin_notice(notice_id):
    notice = Notice.query.get_or_404(notice_id)
    notice.is_pinned = not notice.is_pinned
    db.session.commit()
    flash('Notice updated.', 'success')
    return redirect(url_for('noticeboard.noticeboard_page'))


@notice_bp.route('/noticeboard/<int:notice_id>/delete', methods=['POST'])
@admin_required
def delete_notice(notice_id):
    notice = Notice.query.get_or_404(notice_id)
    db.session.delete(notice)
    db.session.commit()
    flash('Notice deleted.', 'success')
    return redirect(url_for('noticeboard.noticeboard_page'))
