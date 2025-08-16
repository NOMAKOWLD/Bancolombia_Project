from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from app.models.entities.users import User
from app.utils.extensions import csrf

api_auth = Blueprint('api_auth', __name__)


@api_auth.route("/api/login", methods=["POST"])
@csrf.exempt
def api_login():
    username = request.json.get("username")
    password = request.json.get("password")
    user = User.query.filter_by(user=username).first()
    if user and User.check_pass_hash(user.password, password):
        access_token = create_access_token(identity=str(user.id))
        return jsonify(access_token=access_token)
    return jsonify({"msg": "Bad credentials"}), 401


