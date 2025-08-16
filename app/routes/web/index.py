from flask import Blueprint, render_template, redirect
from flask_login import current_user
from app.services.data_loader import LocalDataLoader
import logging

logger = logging.getLogger(__name__)

index = Blueprint('index', __name__)


@index.route('/')
@index.route('/index')
def dashboard_html():
    """Render a test page."""
    logger.debug("TEST route accessed.")

    data = LocalDataLoader().load_clients()
    logger.debug(f"Data loaded: {len(data)}")
    return render_template('dashboards/summary_dashboard.html')





@index.route('/buscar/cliente', methods=['GET'])
def buscar_cliente():
    """Endpoint to search for a client by documento."""
    return render_template("dashboards/buscar_cliente.html")