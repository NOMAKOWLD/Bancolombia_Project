from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_jwt_extended import JWTManager
from app.utils.db import db
from app.utils.caching import cache
from app.models.entities.users import User
import time
import logging

logger = logging.getLogger(__name__)

login = LoginManager()
jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address)
login.login_view = 'auth.login'
csrf = CSRFProtect()


@login.user_loader
def load_user(user_id):
    for _ in range(3):
        try:
            return User.query.get(int(user_id))
        except Exception as e:
            logger.error(f"load_user error: {e}")
            db.session.rollback()
            time.sleep(1)
    return None


def init_extensions(app):
    csrf.init_app(app)
    db.init_app(app)
    cache.init_app(app)
    login.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)
    return csrf
