from app.utils.db import db
from app.utils.caching import cache
from app.models.clientes import Clientes
from app.services.dynamodb import DynamoDBClient, DynamoDBService
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP
import logging
import boto3
import os
from collections import defaultdict
from botocore.exceptions import ClientError


logger = logging.getLogger(__name__)

_DECIMAL_SCALES = {
    "mnt_trx_mm":      Decimal("0.00000000000000001"),
    "pct_mnt_tot":     Decimal("0.00000000000000001"),
    "pct_num_trx_tot": Decimal("0.00000000000000001"),
}

def _to_decimal(val, q: Decimal | None):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    # Use str() to avoid binary float artifacts
    d = Decimal(str(val))
    return d.quantize(q, rounding=ROUND_HALF_UP) if q else d


class LocalDataLoader:
    @staticmethod
    @cache.memoize(timeout=3600*3600*10)  
    def load_clients():
        """
        Load data from the database and cache it.
        """
        try:
            # Fetch all clients from the database
            clients = Clientes.query.all()
            logger.info(f"Loaded {len(clients)} clients from the database.")
        
        except Exception as e:
            logger.error(f"Error loading clients: {e}")
            clients = []
        
        return clients
    
    @classmethod
    def load_clients_as_dataframe_decimal(cls):
        """
        Load clients data as a Pandas DataFrame.
        """
        clients = cls.load_clients()
        if not clients:
            logger.warning("No clients data found.")
            return pd.DataFrame()
        

        # Convert the list of clients to a DataFrame
        data = [x._to_dict() for x in clients]
        df = pd.DataFrame(data)

        df = df.where(pd.notnull(df), None)

        # Convert decimal columns to Decimal with 17 dp to match your schema
        for col, q in _DECIMAL_SCALES.items():
            if col in df.columns:
                # Keep object dtype so Series stores Python Decimals
                df[col] = df[col].astype("object").map(lambda v: _to_decimal(v, q))

        return df
    
    @classmethod
    def load_clients_as_dataframe(cls):
        """
        Load clients data as a Pandas DataFrame.
        """
        clients = cls.load_clients()
        if not clients:
            logger.warning("No clients data found.")
            return pd.DataFrame()

        # Convert the list of clients to a DataFrame
        data = [x._to_dict() for x in clients]
        df = pd.DataFrame(data)

        return df   
        


class CloudDataLoader:
    
    @staticmethod
    @cache.memoize(timeout=3600*3600*10)  
    def load_data():
        """Load clients from DynamoDB as _DynamoClient objects"""
        table = DynamoDBClient._get_table()
        clients = []
        
        try:
            # Initial scan
            response = table.scan()
            clients.extend(response.get('Items', []))
            
            # Handle pagination
            while 'LastEvaluatedKey' in response:
                response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
                clients.extend(response.get('Items', []))
            
            logger.info(f"Loaded {len(clients)} clients from DynamoDB table")
            return clients
            
        except ClientError as e:
            logger.error(f"DynamoDB ClientError: {e.response['Error']['Message']}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error loading from DynamoDB: {str(e)}")
            return []

   
    @classmethod
    def load_data_as_dataframe(cls):
        """Load clients as raw DataFrame without decimal formatting"""
        clients = cls.load_data()
        if not clients:
            logger.warning("No clients data found in DynamoDB.")
            return pd.DataFrame()

        return pd.DataFrame([client for client in clients])

    @staticmethod
    def load_cliente(documento):
        """Load 'categoria' data from DynamoDB"""
        resp = DynamoDBService.run_query(pk=("documento",int(documento)),index_name='documento-index' ,projection=["documento","tipo_doc","categoria","mnt_trx_mm","num_trx","pct_mnt_tot","pct_num_trx_tot"], per_request_limit=200, page_limit=5, return_consumed=True)
        logger.info(f"Loaded 'categoria' data for documento {documento}: {resp}")
        logger.info(resp)
        if not resp:
            logger.warning("No 'categoria' data found in DynamoDB.")
            return {"success": False, "message": "No data found."}
        return {"success": True, "data": resp}

    
    