from flask import Blueprint, jsonify, request, render_template
# from flask_login import login_required
from app.services.data_loader import LocalDataLoader
from app.services.eda import EDAService
from app.utils.caching import cache
import pandas as pd
import logging

logger = logging.getLogger(__name__)
eda = Blueprint('eda', __name__)

def get_service() -> EDAService:
    """
    Devuelve una instancia de EDAService con un DataLoader compatible.
    Si tu DataLoader no tiene load_clients_as_dataframe(), pero sí load_clients(),
    lo adaptamos para que EDAService funcione sin errores.
    """
    dl = LocalDataLoader()

    # Adaptador: garantizar load_clients_as_dataframe()
    if not hasattr(dl, 'load_clients_as_dataframe'):
        if hasattr(dl, 'load_clients'):
            def _as_df():
                data = dl.load_clients()
                # Asegurar DataFrame aunque 'data' sea lista o generador
                return pd.DataFrame(list(data))
            dl.load_clients_as_dataframe = _as_df  # monkey patch
        else:
            # Falla temprano con mensaje claro si el loader no cumple contrato
            raise AttributeError(
                "DataLoader debe exponer load_clients_as_dataframe() o load_clients()."
            )

    # Si tu DataLoader implementa get_engine(), EDAService lo usará para agregar por SQL
    return EDAService(dl)

# --------- Vistas ---------

@eda.route('/eda')
def eda_dashboard():
    return render_template("dashboards/eda_dashboard.html")

@eda.route('/eda/api/summary')
@cache.cached(timeout=3600, query_string=True)
def eda_summary():
    try:
        svc = get_service()
        data = svc.summary()  # dict con N, kpis, analysis_text, etc.
        return jsonify(data)
    except Exception as e:
        logger.exception("Error en /eda/api/summary")
        return jsonify({"error": str(e)}), 500

@eda.route('/eda/api/histogram')
@cache.cached(timeout=3600, query_string=True)
def eda_histogram():
    try:
        bins = int(request.args.get('bins', 12))
        svc = get_service()
        data = svc.histogram(col='mnt_trx_mm', bins=bins)  # {'labels':[], 'counts':[]}
        return jsonify(data)
    except Exception as e:
        logger.exception("Error en /eda/api/histogram")
        return jsonify({"error": str(e)}), 500

@eda.route('/eda/api/categories')
@cache.cached(timeout=3600, query_string=True)
def eda_categories():
    try:
        top = int(request.args.get('top', 12))
        svc = get_service()
        data = svc.top_categories(cat_field='categoria', top=top)  # {'labels':[], 'counts':[]}
        return jsonify(data)
    except Exception as e:
        logger.exception("Error en /eda/api/categories")
        return jsonify({"error": str(e)}), 500

@eda.route('/eda/api/scatter')
@cache.cached(timeout=3600, query_string=True)
def eda_scatter():
    try:
        sample = int(request.args.get('sample', 1000))
        svc = get_service()
        points = svc.scatter_sample(x='mnt_trx_mm', y='num_trx', sample=sample)  # list[dict]
        return jsonify(points)
    except Exception as e:
        logger.exception("Error en /eda/api/scatter")
        return jsonify({"error": str(e)}), 500

@eda.route('/eda/api/table')
@cache.cached(timeout=3600, query_string=True)
def eda_table():
    try        :
        limit = int(request.args.get('limit', 20))
        svc = get_service()
        rows = svc.sample_table(limit=limit)  # list[dict] con columnas esperadas
        return jsonify(rows)
    except Exception as e:
        logger.exception("Error en /eda/api/table")
        return jsonify({"error": str(e)}), 500
