from typing import Dict, Any, List
import pandas as pd
import numpy as np

class EDAService:
    def __init__(self, data_loader):
        self.data_loader = data_loader

    def _get_engine(self):
        try:
            return self.data_loader.get_engine()
        except Exception:
            return None

    def summary(self) -> Dict[str, Any]:
        engine = self._get_engine()
        if engine is not None:
            with engine.connect() as conn:
                # Total filas
                N = int(conn.execute("SELECT COUNT(*) FROM clientes_raw").scalar() or 0)

                # Conteo de nulos corregido
                nulls_q = """
                SELECT
                  SUM(CASE WHEN documento IS NULL THEN 1 ELSE 0 END) as documento_null,
                  SUM(CASE WHEN tipo_doc IS NULL THEN 1 ELSE 0 END) as tipo_doc_null,
                  SUM(CASE WHEN categoria IS NULL OR categoria = '' THEN 1 ELSE 0 END) as categoria_null,
                  SUM(CASE WHEN mnt_trx_mm IS NULL THEN 1 ELSE 0 END) as mnt_trx_mm_null,
                  SUM(CASE WHEN num_trx IS NULL THEN 1 ELSE 0 END) as num_trx_null,
                  SUM(CASE WHEN pct_mnt_tot IS NULL THEN 1 ELSE 0 END) as pct_mnt_tot_null,
                  SUM(CASE WHEN pct_num_trx_tot IS NULL THEN 1 ELSE 0 END) as pct_num_trx_tot_null
                FROM clientes_raw;
                """
                row = conn.execute(nulls_q).fetchone()
                null_counts = {
                    'documento': int(row[0]), 'tipo_doc': int(row[1]),
                    'categoria': int(row[2]), 'mnt_trx_mm': int(row[3]),
                    'num_trx': int(row[4]), 'pct_mnt_tot': int(row[5]),
                    'pct_num_trx_tot': int(row[6])
                }

                # Agregados numéricos
                agg_q = """
                SELECT
                  COALESCE(SUM(mnt_trx_mm),0) as total_mnt,
                  COALESCE(AVG(mnt_trx_mm),0) as avg_mnt,
                  COALESCE(SUM(num_trx),0) as total_trx
                FROM clientes_raw;
                """
                agg = conn.execute(agg_q).fetchone()
                total_mnt = float(agg[0])
                avg_mnt = float(agg[1])
                total_trx = int(agg[2])

                # Categorías top
                top_cat_q = """
                SELECT categoria, COALESCE(SUM(mnt_trx_mm),0) as s
                FROM clientes_raw
                GROUP BY categoria
                ORDER BY s DESC
                LIMIT 5;
                """
                top = [{'category': r[0] or 'N/A', 'value': float(r[1] or 0)} 
                       for r in conn.execute(top_cat_q).fetchall()]

                # Conteo de categorías únicas
                uniq_cat_q = "SELECT COUNT(DISTINCT categoria) FROM clientes_raw;"
                uniq_cat = int(conn.execute(uniq_cat_q).scalar() or 0)
                median_mnt = None  # No se calcula en SQL

        else:
            df = self.data_loader.load_clients_as_dataframe()
            N = int(df.shape[0])
            
            # Convertir todos los conteos a int nativo
            null_counts = {}
            if 'documento' in df:
                null_counts['documento'] = int(df['documento'].isnull().sum())
            if 'tipo_doc' in df:
                null_counts['tipo_doc'] = int(df['tipo_doc'].isnull().sum())
            if 'categoria' in df:
                null_counts['categoria'] = int(((df['categoria'].isnull()) | (df['categoria'] == '')).sum())
            if 'mnt_trx_mm' in df:
                null_counts['mnt_trx_mm'] = int(df['mnt_trx_mm'].isnull().sum())
            if 'num_trx' in df:
                null_counts['num_trx'] = int(df['num_trx'].isnull().sum())
            if 'pct_mnt_tot' in df:
                null_counts['pct_mnt_tot'] = int(df['pct_mnt_tot'].isnull().sum())
            if 'pct_num_trx_tot' in df:
                null_counts['pct_num_trx_tot'] = int(df['pct_num_trx_tot'].isnull().sum())

            # Convertir valores numéricos a float nativo
            total_mnt = float(df['mnt_trx_mm'].sum()) if 'mnt_trx_mm' in df else 0.0
            avg_mnt = float(df['mnt_trx_mm'].mean()) if 'mnt_trx_mm' in df else 0.0
            total_trx = int(df['num_trx'].sum()) if 'num_trx' in df else 0
            
            # Convertir valores en top_categories
            top = []
            if 'categoria' in df and 'mnt_trx_mm' in df:
                s = df.groupby('categoria')['mnt_trx_mm'].sum()
                top = [{
                    'category': 'N/A' if (pd.isnull(cat) or (cat == '')) else cat,
                    'value': float(val)  # Convertir a float nativo
                } for cat, val in s.nlargest(5).items()]
            
            uniq_cat = int(df['categoria'].nunique()) if 'categoria' in df else 0
            median_mnt = float(df['mnt_trx_mm'].median()) if 'mnt_trx_mm' in df else None

            
            # Top categorías
            top = []
            if 'categoria' in df and 'mnt_trx_mm' in df:
                # Manejo de valores faltantes y vacíos
                s = df.groupby('categoria')['mnt_trx_mm'].sum()
                top = [{
                    'category': 'N/A' if pd.isnull(cat) or (cat == '') else cat,
                    'value': float(val)
                } for cat, val in s.nlargest(5).items()]
            
            # Conteo de categorías únicas
            uniq_cat = df['categoria'].nunique() if 'categoria' in df else 0
            median_mnt = float(df['mnt_trx_mm'].median()) if 'mnt_trx_mm' in df else None

        # KPIs y texto de análisis
        kpis = [
            {'label': 'Registros', 'value': N},
            {'label': 'Total monto', 'value': round(total_mnt, 2)},
            {'label': 'Categoría top', 'value': f"{top[0]['category']} ({round(top[0]['value'], 2)})" if top else 'N/A'}
        ]
        analysis_text = (
            f"Registros: {N}. Top categorías: {', '.join([t['category'] for t in top])}.\n"
            f"Media de monto: {round(avg_mnt, 2)}. Mediana: {round(median_mnt, 2) if median_mnt else 'N/A'}."
        )

        return {
            'N': N,
            'null_counts': null_counts,
            'unique_counts': {'categoria': int(uniq_cat), 'documento': int(df['documento'].nunique()) if 'documento' in df else 0},
            'total_mnt': total_mnt,
            'avg_mnt': avg_mnt,
            'median_mnt': median_mnt,
            'total_trx': total_trx,
            'top_categories': top,
            'kpis': kpis,
            'analysis_text': analysis_text
        }


    def histogram(self, col: str = 'mnt_trx_mm', bins: int = 12) -> Dict[str, Any]:
        """
        Devuelve {'labels': [...], 'counts': [...]} calculado en el server.
        """
        engine = self._get_engine()
        if engine is not None:
            with engine.connect() as conn:
                min_v = conn.execute(f"SELECT MIN({col}) FROM clientes_raw").scalar()
                max_v = conn.execute(f"SELECT MAX({col}) FROM clientes_raw").scalar()
                if min_v is None or max_v is None:
                    return {'labels': [], 'counts': []}
                min_v = float(min_v); max_v = float(max_v)
                if min_v == max_v:
                    cnt = int(conn.execute(f"SELECT COUNT(*) FROM clientes_raw WHERE {col} = {repr(min_v)}").scalar() or 0)
                    return {'labels': [f"{min_v:.2f} - {max_v:.2f}"], 'counts': [cnt]}

                bin_size = (max_v - min_v) / bins
                labels = []
                counts = []
                for i in range(bins):
                    a = min_v + i * bin_size
                    b = min_v + (i + 1) * bin_size
                    # build SQL (inclusive last bin)
                    if i < bins - 1:
                        q = f"SELECT COUNT(*) FROM clientes_raw WHERE {col} >= {a} AND {col} < {b}"
                    else:
                        q = f"SELECT COUNT(*) FROM clientes_raw WHERE {col} >= {a} AND {col} <= {b}"
                    c = int(conn.execute(q).scalar() or 0)
                    labels.append(f"{a:.2f} - {b:.2f}")
                    counts.append(c)
                return {'labels': labels, 'counts': counts}

        # pandas fallback
        df = self.data_loader.load_clients_as_dataframe()
        if col not in df.columns:
            return {'labels': [], 'counts': []}
        arr = df[col].dropna().astype(float)
        if arr.empty:
            return {'labels': [], 'counts': []}
        counts, bin_edges = np.histogram(arr, bins=bins)
        labels = [f"{bin_edges[i]:.2f} - {bin_edges[i+1]:.2f}" for i in range(len(counts))]
        return {'labels': labels, 'counts': counts.tolist()}

    def top_categories(self, cat_field: str = 'categoria', top: int = 12) -> Dict[str, List]:
        engine = self._get_engine()
        if engine is not None:
            with engine.connect() as conn:
                rows = conn.execute(
                    f"SELECT {cat_field} as cat, COUNT(*) as c FROM clientes_raw GROUP BY {cat_field} ORDER BY c DESC LIMIT {top}"
                ).fetchall()
                labels = [r[0] or 'N/A' for r in rows]
                counts = [int(r[1]) for r in rows]
                return {'labels': labels, 'counts': counts}
        df = self.data_loader.load_clients_as_dataframe()
        if cat_field not in df.columns:
            return {'labels': [], 'counts': []}
        vc = df[cat_field].fillna('N/A').astype(str).value_counts().head(top)
        return {'labels': vc.index.tolist(), 'counts': vc.values.tolist()}

    def scatter_sample(self, x: str = 'mnt_trx_mm', y: str = 'num_trx', sample: int = 1000) -> List[Dict[str, Any]]:
        """
        Devuelve una muestra pequeña de puntos para el scatter.
        """
        engine = self._get_engine()
        if engine is not None:
            with engine.connect() as conn:
                # Nota: ORDER BY RAND() es lento en tablas grandes; usar LIMIT como alternativa
                # Aquí usamos LIMIT simple que devolverá las primeras filas (puedes mejorar con una estrategia de muestreo)
                rows = conn.execute(
                    f"SELECT documento, categoria, {x}, {y} FROM clientes_raw WHERE {x} IS NOT NULL AND {y} IS NOT NULL LIMIT {int(sample)}"
                ).fetchall()
                points = []
                for r in rows:
                    try:
                        points.append({'documento': r[0], 'categoria': r[1], 'x': float(r[2]), 'y': int(r[3])})
                    except Exception:
                        continue
                return points
        # pandas fallback: sample randomly (works para ~150k)
        df = self.data_loader.load_clients_as_dataframe()
        if x not in df.columns or y not in df.columns:
            return []
        df2 = df[['documento', 'categoria', x, y]].dropna()
        if df2.shape[0] > sample:
            df2 = df2.sample(n=sample, random_state=42)
        # normalize types
        records = []
        for _, r in df2.iterrows():
            try:
                records.append({'documento': r['documento'], 'categoria': r['categoria'], 'x': float(r[x]), 'y': int(r[y])})
            except Exception:
                continue
        return records

    def sample_table(self, limit: int = 20) -> List[Dict[str, Any]]:
        engine = self._get_engine()
        cols = ['documento','tipo_doc','categoria','mnt_trx_mm','num_trx','pct_mnt_tot','pct_num_trx_tot']
        if engine is not None:
            with engine.connect() as conn:
                rows = conn.execute(f"SELECT {','.join(cols)} FROM clientes_raw LIMIT {int(limit)}").fetchall()
                return [ dict(zip(cols, list(r))) for r in rows ]
        df = self.data_loader.load_clients_as_dataframe()
        # ensure cols exist
        missing = [c for c in cols if c not in df.columns]
        if missing:
            # return available columns if some are missing
            cols = [c for c in cols if c in df.columns]
        return df[cols].head(limit).to_dict('records')
