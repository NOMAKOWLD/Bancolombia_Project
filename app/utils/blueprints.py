from app.routes.web.auth import auth
from app.routes.web.index import index
from app.routes.web.eda import eda
from app.routes.api.api_auth import api_auth
from app.routes.api.api_data import api_data


def register_blueprint(app):
    app.register_blueprint(auth)
    app.register_blueprint(index)
    app.register_blueprint(eda)
    app.register_blueprint(api_auth, url_prefix='/api/auth')
    app.register_blueprint(api_data, url_prefix='/api/data')
