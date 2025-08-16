from flask import render_template


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('error_pages/404.html'), 404

    @app.errorhandler(401)
    def unauthorized(e):
        return render_template('error_pages/401.html'), 401

    @app.errorhandler(500)
    def internal_error(error):
        return "<h1>500</h1>", 500
