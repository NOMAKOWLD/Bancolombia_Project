# app/services/cloud_uploader.py
import boto3
from botocore.exceptions import ClientError
import logging
from app.services.data_loader import LocalDataLoader
from app.services.dynamodb import DynamoDBClient
import os
import pandas as pd

logger = logging.getLogger(__name__)

class CloudUploader:
    def __init__(self, table_name=os.getenv('DYNAMODB_TABLE', 'ClientesTable'), region_name='us-east-2'):
        self.table_name = table_name
        self.region_name = region_name

    @staticmethod
    def upload_clients(self):
        """
        Carga datos de clientes desde la base de datos y los sube a DynamoDB
        """
        try:
            df = LocalDataLoader.load_clients_as_dataframe_decimal()
            
            if df.empty:
                logger.warning("DataFrame vacío. No se subirán datos a DynamoDB.")
                return {"status": "warning", "message": "DataFrame vacío, no se subieron datos."}
            
            # Convertir DataFrame a formato compatible con DynamoDB
            items = self._prepare_items(df)
            
            # Subir datos en lotes
            with DynamoDBClient._get_table(self.table_name).batch_writer() as batch:
                for item in items:
                
                    try:
                        batch.put_item(Item=item)
                    except ClientError as e:
                        logger.error(f"Error subiendo item {item.get('id')}: {e.response['Error']['Message']}")
                        logger.error(f"Detalles del item: {item}")
                        raise
                    except Exception as e:
                        logger.error(f"Error inesperado con item {item.get('id')}: {str(e)}")
                        logger.error(f"Detalles del item: {item}")
                        raise
            
            logger.info(f"Subidos {len(items)} clientes a DynamoDB en la tabla {self.table_name}")
            return {"status": "success", "message": f"{len(items)} clientes subidos a DynamoDB."}
            
        except Exception as e:
            logger.exception(f"Error crítico en upload_clients: {str(e)}")
            return {"status": "error", "message": f"Error crítico: {str(e)}"}

    def _prepare_items(self, df):
        """
        Prepara los items para DynamoDB convirtiendo tipos de datos y manejando valores nulos
        """
        # Convertir NaN/None a valores nulos de Python
        df = df.where(pd.notnull(df), None)
        
        items = []
        for _, row in df.iterrows():
            item = {}
            for col in df.columns:
                # DynamoDB no acepta tipos NaN, los convertimos a None
                if pd.isna(row[col]):
                    item[col] = None
                # Convertir tipos especiales
                elif isinstance(row[col], (pd.Timestamp, pd.DatetimeIndex)):
                    item[col] = row[col].isoformat()
                else:
                    item[col] = row[col]
            items.append(item)
        return items