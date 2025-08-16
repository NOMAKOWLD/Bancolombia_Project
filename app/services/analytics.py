from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Any, List, Optional, Tuple

from app.utils.caching import cache
from app.services.dynamodb import DynamoDBService

# --- small helpers ---
def _to2(x: Decimal | float | int) -> float:
    if isinstance(x, Decimal):
        # round to 2 decimals, but don't quantize super-large ints
        return float(x.quantize(Decimal("0.01")))
    return float(round(x, 2))

def _reservoir_add(sample: List[Dict[str, Any]], item: Dict[str, Any], k: int, seen: int) -> None:
    # Reservoir sampling (Algorithm R)
    if len(sample) < k:
        sample.append(item)
    else:
        import random
        j = random.randint(0, seen)
        if j < k:
            sample[j] = item

def _histogram(values: List[float], bins: int) -> Tuple[List[str], List[int]]:
    if not values:
        return [], []
    vmin, vmax = min(values), max(values)
    if vmin == vmax:
        # single bucket
        return [f"{_to2(vmin)} – {_to2(vmax)}"], [len(values)]
    width = (vmax - vmin) / bins
    counts = [0] * bins
    edges = [vmin + i * width for i in range(bins + 1)]
    # count
    for x in values:
        idx = int((x - vmin) / width)
        if idx == bins:  # include the max at the last bin
            idx = bins - 1
        counts[idx] += 1
    # labels
    labels = [f"{_to2(edges[i])}–{_to2(edges[i+1])}" for i in range(bins)]
    return labels, counts


@dataclass
class Snapshot:
    total_records: int
    sum_mnt: Decimal
    sum_num_trx: int
    sum_by_documento: Dict[str, Decimal]
    unique_docs: int
    unique_categories: int
    sum_by_categoria: Dict[str, Decimal]
    sum_num_trx_by_categoria: Dict[str, int]
    sum_by_tipo_doc: Dict[str, Decimal]
    mnt_values: List[float]                 # for histogram
    scatter_sample: List[Dict[str, Any]]    # [{x, y, documento, categoria}]

    @property
    def kpis(self) -> Dict[str, Any]:
        avg_amount = (self.sum_mnt / self.total_records) if self.total_records else Decimal("0")
        avg_trx = (Decimal(self.sum_num_trx) / self.unique_docs) if self.unique_docs else Decimal("0")
        top_cat, top_val = (None, Decimal("0"))
        if self.sum_by_categoria:
            top_cat, top_val = max(self.sum_by_categoria.items(), key=lambda kv: kv[1])
        if self.sum_num_trx_by_categoria:
            top_cat_trx, top_val_trx = max(self.sum_num_trx_by_categoria.items(), key=lambda kv: kv[1])
        return {
            "total_records": self.total_records,
            "total_amount": _to2(self.sum_mnt),
            "avg_amount": _to2(avg_amount),
            "total_transactions": int(self.sum_num_trx),
            "avg_transactions": float(round(avg_trx, 2)),
            "unique_clients": self.unique_docs,
            "unique_categories": self.unique_categories,
            "top_category": top_cat,
            "top_category_amount": _to2(top_val),
        }


class CloudAnalyticsService:
    """
    Streams the table once, computes multiple aggregates, and caches the snapshot.
    """

    @staticmethod
    @cache.memoize(timeout=3600*3600*10)  # Cache for 1 hour
    def build_snapshot(
        *,
        page_size: int = 2000,
        cap: Optional[int] = None,
        scatter_size: int = 1000,
    ) -> Snapshot:
        # Inicializar todos los acumuladores
        by_doc: Dict[str, Decimal] = defaultdict(Decimal)
        total_records = 0
        sum_mnt = Decimal("0")
        sum_num_trx = 0

        seen_docs = set()
        by_cat: Dict[str, Decimal] = defaultdict(Decimal)
        trx_by_cat: Dict[str, int] = defaultdict(int)
        by_tipo: Dict[str, Decimal] = defaultdict(Decimal)

        mnt_values: List[float] = []
        scatter: List[Dict[str, Any]] = []

        cursor = None
        fetched = 0

        while True:
            resp = DynamoDBService.run_query(
                allow_scan=True,
                projection=["documento","categoria","tipo_doc","mnt_trx_mm","num_trx"],
                per_request_limit=page_size,
                start_key=cursor,
                return_decimal=True
            )
            items = resp["items"]
            if not items:
                break

            for it in items:
                total_records += 1

                doc = it.get("documento")
                cat = it.get("categoria")
                tipo = it.get("tipo_doc")
                mnt = it.get("mnt_trx_mm") or Decimal("0")
                trx = int(it.get("num_trx") or 0)

                # Procesar documento
                if doc is not None:
                    doc_str = str(doc)
                    # Acumular monto por documento
                    by_doc[doc_str] += mnt
                    # Agregar a documentos únicos
                    seen_docs.add(doc_str)

                # Procesar categoría
                if cat is not None:
                    cat_str = str(cat)
                    by_cat[cat_str] += mnt
                    trx_by_cat[cat_str] += trx
                
                # Procesar tipo de documento
                if tipo is not None:
                    tipo_str = str(tipo)
                    by_tipo[tipo_str] += mnt

                # Acumuladores globales
                sum_mnt += mnt
                sum_num_trx += trx

                # Almacenar para histograma
                try:
                    mnt_values.append(float(mnt))
                except Exception:
                    pass

                # Muestreo para scatter plot
                pt = {
                    "x": float(mnt),
                    "y": trx,
                    "documento": doc,
                    "categoria": cat,
                }
                _reservoir_add(scatter, pt, scatter_size, total_records - 1)

            cursor = resp["last_evaluated_key"]
            fetched += len(items)
            if cap is not None and fetched >= cap:
                break
            if not cursor:
                break

        return Snapshot(
            total_records=total_records,
            sum_mnt=sum_mnt,
            sum_num_trx=sum_num_trx,
            sum_by_documento=dict(by_doc),  # AHORA EN LA POSICIÓN CORRECTA
            unique_docs=len(seen_docs),
            unique_categories=len(by_cat),
            sum_by_categoria=dict(by_cat),
            sum_num_trx_by_categoria=dict(trx_by_cat),
            sum_by_tipo_doc=dict(by_tipo),
            mnt_values=mnt_values,
            scatter_sample=scatter,
        )
    # ---- views over the cached snapshot ----
    @staticmethod
    def get_kpis(**kwargs) -> Dict[str, Any]:
        snap = CloudAnalyticsService.build_snapshot(**kwargs)
        return snap.kpis

    @staticmethod
    def by_categoria(**kwargs) -> Dict[str, Any]:
        snap = CloudAnalyticsService.build_snapshot(**kwargs)
        labels = []
        values = []
        for cat, amt in snap.sum_by_categoria.items():
            labels.append(cat)
            values.append(_to2(amt))
        return {"labels": labels, "values": values}

    @staticmethod
    def numtrx_by_categoria(**kwargs) -> Dict[str, Any]:
        snap = CloudAnalyticsService.build_snapshot(**kwargs)
        labels = []
        values = []
        for cat, num in snap.sum_num_trx_by_categoria.items():
            labels.append(cat)
            values.append(_to2(num))
        return {"labels": labels, "values": values}

    @staticmethod
    def sum_by_tipo_doc(**kwargs) -> Dict[str, Any]:
        snap = CloudAnalyticsService.build_snapshot(**kwargs)
        # sort by value desc for consistency
        items = sorted(snap.sum_by_tipo_doc.items(), key=lambda kv: kv[1], reverse=True)
        return {
            "labels": [k for k, _ in items],
            "values": [_to2(v) for _, v in items],
        }

    @staticmethod
    def histogram(bins: int = 12, **kwargs) -> Dict[str, Any]:
        snap = CloudAnalyticsService.build_snapshot(**kwargs)
        labels, counts = _histogram(snap.mnt_values, max(1, int(bins)))
        return {"labels": labels, "counts": counts}

    @staticmethod
    def scatter(sample: int = 1000, **kwargs) -> List[Dict[str, Any]]:
        snap = CloudAnalyticsService.build_snapshot(scatter_size=sample, **kwargs)
        # Already sampled; trim just in case
        return snap.scatter_sample[:sample]

    @staticmethod
    def bust_cache() -> None:
        # If you want a manual way to invalidate between uploads
        cache.delete_memoized(CloudAnalyticsService.build_snapshot)

    @classmethod
    def get_top_clients(cls, top_pct: float = 0.2, **kwargs) -> List[Dict[str, Any]]:
        """Obtiene el top de clientes por porcentaje de monto total"""
        snap = cls.build_snapshot(**kwargs)
        
        # Ordenar clientes por monto total (de mayor a menor)
        sorted_clients = sorted(
            snap.sum_by_documento.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Calcular cantidad de clientes en el top
        n_top = max(1, int(len(sorted_clients) * top_pct))
        
        # Formatear resultados
        top_clients = []
        for doc, mnt_total in sorted_clients[:n_top]:
            top_clients.append({
                "documento": doc,
                "mnt_trx_total": _to2(mnt_total)
            })
        
        return top_clients
