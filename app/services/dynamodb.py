import boto3
from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key, Attr
import logging
import os
import pandas as pd
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

logger = logging.getLogger(__name__)

def _from_decimal(obj: Any) -> Any:
    if isinstance(obj, list):
        return [_from_decimal(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _from_decimal(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    return obj


def _build_projection(fields: Optional[Iterable[str]]):
    if not fields:
        return None, None
    ean, parts = {}, []
    for i, name in enumerate(fields, 1):
        alias = f"#n{i}"
        ean[alias] = name
        parts.append(alias)
    return ",".join(parts), ean


def _build_key_condition(pk=None, sk_eq=None, sk_between=None, sk_begins=None):
    expr = None
    if pk: expr = Key(pk[0]).eq(pk[1])
    if sk_eq: expr = (expr & Key(sk_eq[0]).eq(sk_eq[1])) if expr is not None else Key(sk_eq[0]).eq(sk_eq[1])
    if sk_between:
        n,a,b = sk_between
        e = Key(n).between(a,b)
        expr = (expr & e) if expr is not None else e
    if sk_begins:
        n,prefix = sk_begins
        e = Key(n).begins_with(prefix)
        expr = (expr & e) if expr is not None else e
    return expr


def _build_filter(filters: Optional[List[Tuple[str, str, Any]]]):
    if not filters: return None
    op = {
        "eq": lambda a,v: Attr(a).eq(v),
        "ne": lambda a,v: Attr(a).ne(v),
        "lt": lambda a,v: Attr(a).lt(v),
        "lte": lambda a,v: Attr(a).lte(v),
        "gt": lambda a,v: Attr(a).gt(v),
        "gte": lambda a,v: Attr(a).gte(v),
        "contains": lambda a,v: Attr(a).contains(v),
        "begins_with": lambda a,v: Attr(a).begins_with(v),
        "between": lambda a,v: Attr(a).between(v[0], v[1]),
        "in": lambda a,v: Attr(a).is_in(v),
        "exists": lambda a,_: Attr(a).exists(),
        "not_exists": lambda a,_: Attr(a).not_exists(),
    }
    expr = None
    for name, oper, value in filters:
        if oper not in op: raise ValueError(f"Unsupported filter op: {oper}")
        part = op[oper](name, value)
        expr = part if expr is None else (expr & part)
    return expr


class DynamoDBClient:

    @classmethod
    def _get_dynamodb_client(cls, region_name='us-east-2'):
        return boto3.resource('dynamodb', region_name=region_name)

    @classmethod
    def _get_table(cls, table=os.getenv('DYNAMODB_TABLE', 'ClientesTable'), region_name='us-east-2'):
        dynamodb = cls._get_dynamodb_client(region_name)
        return dynamodb.Table(table)
    

class DynamoDBService:

    @staticmethod
    def run_query(
        *,
        pk: Optional[Tuple[str, Any]] = None,
        sk_eq: Optional[Tuple[str, Any]] = None,
        sk_between: Optional[Tuple[str, Any, Any]] = None,
        sk_begins: Optional[Tuple[str, str]] = None,
        index_name: Optional[str] = None,
        filters: Optional[List[Tuple[str, str, Any]]] = None,
        projection: Optional[List[str]] = None,
        # pagination / limits
        start_key: Optional[Dict[str, Any]] = None,
        per_request_limit: Optional[int] = None,   # applies to each API call
        global_limit: Optional[int] = None,        # hard cap across pages
        page_limit: Optional[int] = None,          # cap number of pages
        consistent_read: bool = False,             # not allowed on GSIs
        allow_scan: bool = False,                  # require explicit opt-in
        # misc
        table_name: Optional[str] = os.getenv('DYNAMODB_TABLE', 'ClientesTable'),
        region_name: str = "us-east-2",
        return_decimal: bool = True,               # keep precision by default
        return_consumed: bool = False,
    ):

        table = DynamoDBClient._get_table(table=table_name, region_name=region_name)

        key_condition = _build_key_condition(pk=pk, sk_eq=sk_eq, sk_between=sk_between, sk_begins=sk_begins)
        filter_expr = _build_filter(filters)
        proj_expr, expr_names = _build_projection(projection)

        kwargs = {}
        if filter_expr is not None: kwargs["FilterExpression"] = filter_expr
        if proj_expr is not None:
            kwargs["ProjectionExpression"] = proj_expr
            kwargs["ExpressionAttributeNames"] = expr_names
        if per_request_limit is not None: kwargs["Limit"] = int(per_request_limit)
        if return_consumed: kwargs["ReturnConsumedCapacity"] = "TOTAL"
        if start_key is not None: kwargs["ExclusiveStartKey"] = start_key

        items = []
        pages = 0
        consumed_total = None
        last_key = None

        try:
            if key_condition is not None:
                if index_name:
                    kwargs["IndexName"] = index_name
                else:
                    kwargs["ConsistentRead"] = bool(consistent_read)

                while True:
                    resp = table.query(KeyConditionExpression=key_condition, **kwargs)
                    items.extend(resp.get("Items", []))
                    if return_consumed:
                        cap = resp.get("ConsumedCapacity", {})
                        consumed_total = (consumed_total or {"CapacityUnits": 0})
                        consumed_total["CapacityUnits"] += cap.get("CapacityUnits", 0)

                    last_key = resp.get("LastEvaluatedKey")
                    pages += 1

                    if global_limit is not None and len(items) >= global_limit:
                        items = items[:global_limit]
                        break
                    if page_limit is not None and pages >= page_limit:
                        break
                    if not last_key:
                        break

                    kwargs["ExclusiveStartKey"] = last_key  # next page
            else:
                if not allow_scan:
                    raise ValueError("Scan is not allowed unless allow_scan=True")

                while True:
                    resp = table.scan(**kwargs)
                    items.extend(resp.get("Items", []))
                    if return_consumed:
                        cap = resp.get("ConsumedCapacity", {})
                        consumed_total = (consumed_total or {"CapacityUnits": 0})
                        consumed_total["CapacityUnits"] += cap.get("CapacityUnits", 0)

                    last_key = resp.get("LastEvaluatedKey")
                    pages += 1

                    if global_limit is not None and len(items) >= global_limit:
                        items = items[:global_limit]
                        break
                    if page_limit is not None and pages >= page_limit:
                        break
                    if not last_key:
                        break

                    kwargs["ExclusiveStartKey"] = last_key

        except ClientError as e:
            logger.error("DynamoDB error: %s", e.response["Error"]["Message"])
            raise
        except Exception as e:
            logger.exception("Unexpected error while querying DynamoDB")
            raise

        payload = items if return_decimal else _from_decimal(items)
        return {
            "items": payload,
            "last_evaluated_key": last_key,
            "consumed_capacity": consumed_total,
            "pages": pages,
        }
        

    