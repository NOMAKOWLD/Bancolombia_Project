from app.utils.db import db
from sqlalchemy.ext.declarative import declarative_base
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

Base = declarative_base()


class User(UserMixin, db.Model):
    __bind_key__ = 'mysql'
    __tablename__ = 'users'
    __metadata__ = Base.metadata

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    user = db.Column(db.String(50), nullable=False, unique=True)
    password = db.Column(db.String(500))
    profile = db.Column(db.String(30))
    email = db.Column(db.String(100))
    active = db.Column(db.String(3))
    type_id = db.Column(db.String(10))
    end_date = db.Column(db.Date)
    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    last_failed_login_at = db.Column(db.DateTime, nullable=True)

    @classmethod
    def set_pass_hash(self, password):
        return generate_password_hash(password)

    @classmethod
    def check_pass_hash(self, hashed_password, password):
        return check_password_hash(hashed_password, password)
