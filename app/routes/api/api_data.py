from flask import Blueprint, jsonify, request
from app.services.cloud_uploader import CloudUploader
from app.services.analytics import CloudAnalyticsService
from app.services.data_loader import CloudDataLoader
from app.utils.extensions import csrf
import logging

logger = logging.getLogger(__name__)

api_data = Blueprint('api_data', __name__)


@api_data.route('/upload_clients', methods=['POST'])
@csrf.exempt
def upload_data_to_cloud():
    response = CloudUploader().upload_clients()
    if isinstance(response, dict):
        logger.debug(f"Respuesta de CloudUploader: {response}")
        return jsonify(response), 200
    else:
        logger.error("Error al subir datos a la nube.")
        return jsonify({"status": "error", "message": "Error al subir datos a la nube."}), 500


@api_data.route('/dashboard/kpis', methods=['GET'])
@csrf.exempt
def get_kpis():
    """Endpoint to get KPIs for the dashboard."""
    data = CloudAnalyticsService.get_kpis()
    if isinstance(data, dict):
        logger.debug(f"Datos de KPIs obtenidos: {data}")
        return jsonify({"status": "success", "data": data}), 200
    else:
        logger.error("Error al obtener KPIs.")
        return jsonify({"status": "error", "message": "Error al obtener KPIs."}), 500

@api_data.route('/cliente/<documento>', methods=['GET'])
@csrf.exempt
def get_cliente(documento):
    """Endpoint to get client data by documento."""
    logger.info(f"Obteniendo datos del cliente con documento: {documento}")
    data = CloudDataLoader.load_cliente(documento)
    if isinstance(data, dict):
        logger.debug(f"Datos del cliente obtenidos: {data}")
        return jsonify({"status": "success", "data": data}), 200
    else:
        logger.error(f"Error al obtener datos del cliente con documento {documento}.")
        logger.error(data)
        return jsonify({"status": "error", "message": f"Error al obtener datos del cliente con documento {documento}."}), 500

@api_data.route('/dashboard/transactions_by_category', methods=['GET'])
@csrf.exempt
def get_category_trx_data():
    """Endpoint to get data for the treemap visualization."""
    data = CloudAnalyticsService.numtrx_by_categoria()
    if isinstance(data, dict):
        logger.debug(f"Datos de treemap obtenidos: {len(data)} registros.")
        return jsonify({"status": "success", "data": data}), 200
    else:
        logger.error("Error al obtener datos de treemap.")
        return jsonify({"status": "error", "message": "Error al obtener datos de treemap."}), 500
    
@api_data.route('/dashboard/by_category', methods=['GET'])
@csrf.exempt
def get_category_data():
    """Endpoint to get data for the treemap visualization."""
    data = CloudAnalyticsService.by_categoria()
    if isinstance(data, dict):
        logger.debug(f"Datos de treemap obtenidos: {len(data)} registros.")
        return jsonify({"status": "success", "data": data}), 200
    else:
        logger.error("Error al obtener datos de treemap.")
        return jsonify({"status": "error", "message": "Error al obtener datos de treemap."}), 500

@api_data.route('/dashboard/by_tipo_doc', methods=['GET'])
@csrf.exempt
def eda_by_tipo_doc():
    """Endpoint to get data by tipo_doc."""
    data = CloudAnalyticsService.sum_by_tipo_doc()
    if isinstance(data, dict):
        logger.debug(f"Datos por tipo_doc obtenidos: {len(data)} registros.")
        return jsonify({"status": "success", "data": data}), 200
    else:
        logger.error("Error al obtener datos por tipo_doc.")
        return jsonify({"status": "error", "message": "Error al obtener datos por tipo_doc."}), 500



@api_data.route('/dashboard/histogram', methods=['GET'])
@csrf.exempt
def eda_histogram():
    bins = int(request.args.get('bins', 12))
    data = CloudAnalyticsService.histogram(bins=bins)
    if isinstance(data, dict):
        logger.debug(f"Datos del histograma obtenidos: {len(data)} registros.")
        return jsonify(data), 200
    else:
        logger.error("Error al obtener datos del histograma.")
        return jsonify({"status": "error", "message": "Error al obtener datos del histograma."}), 500
    
@api_data.route('/dashboard/head_20', methods=['GET'])
@csrf.exempt
def head_20():
    """Endpoint to get the first 20 records for the table view."""
    try:
        df = CloudDataLoader.load_data_as_dataframe()
        if df.empty:
            logger.warning("DataFrame vacío. No se devolverán datos.")
            return jsonify({"status": "warning", "message": "DataFrame vacío, no se devolvieron datos."}), 200
        return jsonify(df.head(20).to_dict(orient='records')), 200
    except Exception as e:
        logger.error(f"Error al cargar datos: {str(e)}")
        return jsonify({"status": "error", "message": f"Error al cargar datos: {str(e)}"}), 500

@api_data.route('/dashboard/scatter', methods=['GET'])
@csrf.exempt
def eda_scatter():
    sample = int(request.args.get('sample', 1000))
    data = CloudAnalyticsService.scatter(sample=sample)
    if isinstance(data, list):
        logger.debug(f"Datos del scatter obtenidos: {len(data)} registros.")
        return jsonify(data), 200
    else:
        logger.error("Error al obtener datos del scatter.")
        return jsonify({"status": "error", "message": "Error al obtener datos del scatter."}), 500

# Optional endpoint to clear cache after a fresh upload
@api_data.route('/dashboard/cache/clear', methods=['POST'])
@csrf.exempt
def eda_cache_clear():
    CloudAnalyticsService.bust_cache()
    return jsonify({"status": "ok"}), 200


@api_data.route('/dashboard/insights', methods=['GET'])
@csrf.exempt
def generate_insights():
    try:
        logger.info("Generando insights analíticos")
        snap = CloudAnalyticsService.build_snapshot()
        
        insights = []
        
        # Insight 1: Regla 80-20 (Pareto)
        if snap.sum_by_documento and snap.sum_mnt > 0:
            total_revenue = snap.sum_mnt
            sorted_clients = sorted(
                snap.sum_by_documento.items(), 
                key=lambda x: x[1], 
                reverse=True
            )
            n_top = max(1, int(len(sorted_clients) * 0.2))
            top_revenue = sum(v for _, v in sorted_clients[:n_top])
            revenue_pct = (top_revenue / total_revenue * 100)
            
            insights.append(
                f"El {len(sorted_clients[:n_top])} clientes (top 20%) "
                f"generan el {revenue_pct:.1f}% de los ingresos totales"
            )
        
        # Insight 2: Categorías con mayor rendimiento
        if snap.sum_by_categoria and snap.sum_mnt > 0:
            top_cat, top_val = max(snap.sum_by_categoria.items(), key=lambda kv: kv[1])
            pct_mnt = (top_val / snap.sum_mnt * 100)
            
            # Obtener porcentaje de transacciones para esta categoría
            pct_trx = (snap.sum_num_trx_by_categoria.get(top_cat, 0) / snap.sum_num_trx * 100)
                
            insights.append(
                f"La categoría '{top_cat}' representa el "
                f"{pct_mnt:.1f}% del monto total con "
                f"{pct_trx:.1f}% de las transacciones"
            )
        
        # Insight 3: Comparación por tipo de documento
        if snap.sum_by_tipo_doc and len(snap.sum_by_tipo_doc) >= 2:
            tipos = list(snap.sum_by_tipo_doc.items())
            tipo1, val1 = tipos[0]
            tipo2, val2 = tipos[1]
            
            if val2 > 0:  # Evitar división por cero
                ratio = val1 / val2
                insights.append(
                    f"Los clientes con documento tipo '{tipo1}' tienen "
                    f"{ratio:.1f}x más volumen de transacciones que "
                    f"los de tipo '{tipo2}'"
                )
        
        # Insight 4: Segmentación de clientes premium
        if snap.sum_by_documento:
            # Definir umbral premium (ej: percentil 90)
            all_values = list(snap.sum_by_documento.values())
            if all_values:
                sorted_vals = sorted(all_values)
                threshold = sorted_vals[int(len(sorted_vals) * 0.9)]  # Percentil 90
                
                premium_clients = [v for v in all_values if v >= threshold]
                premium_pct = (len(premium_clients) / len(all_values) * 100)
                
                insights.append(
                    f"El {premium_pct:.1f}% de los clientes son premium "
                    f"(gasto > ${threshold:.2f})"
                )
        
        logger.debug(f"Insights generados: {insights}")
        return jsonify({"status": "success", "insights": insights}), 200
        
    except Exception as e:
        logger.error(f"Error generando insights: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": "Error al generar insights analíticos"
        }), 500