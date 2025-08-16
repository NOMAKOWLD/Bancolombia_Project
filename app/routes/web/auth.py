from flask import Blueprint
from flask_login import login_required
from app.services.auth import login_controller, logout_controller
from app.utils.extensions import limiter


auth = Blueprint('auth', __name__)


@auth.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    return login_controller()


@auth.route('/logout')
@login_required
def logout():
    return logout_controller()
