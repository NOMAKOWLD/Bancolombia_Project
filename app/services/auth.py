from flask import flash, redirect, render_template, url_for, request, current_app
from flask_login import current_user, login_user, logout_user
from app.models.entities.users import User
from app.utils.db import db
from itsdangerous import URLSafeTimedSerializer
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

MAX_FAILS = 5
LOCKOUT_DURATION = timedelta(minutes=15)


def login_controller():

    # Get the next page from the URL
    next_page = request.args.get('next', url_for('index.main'))

    # If user is authenticated, redirect to the next page
    if current_user.is_authenticated:
        return redirect(next_page)

    if request.method == "POST":

        username = request.form.get("usern")
        password = request.form.get("scrt")
        next_page = request.form.get('next_page', next_page)
        user = User.query.filter_by(user=username.lower()).first()
        if user and User.check_pass_hash(user.password, password):
            if user.active:
                user.failed_login_attempts = 0
                user.last_failed_login_at = None
                db.session.commit()
                remember = 'remember' in request.form
                login_user(user, remember=remember)
                return redirect(next_page or url_for('index.main'))
            else:
                flash("Account is inactive. Contact support.", 'danger')
        else:
            if user:
                now = datetime.now(timezone.utc)
                if user.failed_login_attempts >= MAX_FAILS and user.last_failed_login_at + LOCKOUT_DURATION > now:
                    flash("Account is locked. Try again later.", 'danger')
                    return redirect(url_for('auth.login'))

                elif not User.check_pass_hash(user.password, password):
                    user.failed_login_attempts += 1
                    user.last_failed_login_at = now
                    db.session.commit()
                    flash("Invalid username or password.", 'warning')

            flash("Invalid username or password.", 'warning')

    return render_template('auth/login.html', next_page=next_page, quote="Hello, World!")


def logout_controller():
    logout_user()
    return redirect(url_for('auth.login'))


# Generate a secure token for password reset
def generate_reset_token(user):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return s.dumps(user.email, salt=current_app.config['SECURITY_PASSWORD_SALT'])


# Verify the token and return the user email
def verify_reset_token(token, expiration=3600):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt=current_app.config['SECURITY_PASSWORD_SALT'], max_age=expiration)
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        return None
    return email
