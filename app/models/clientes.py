from app.utils.db import db
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Clientes(db.Model):
    __bind_key__ = 'mysql'
    __tablename__ = 'clientes_raw'
    __metadata__ = Base.metadata

    documento = db.Column(db.BigInteger, nullable=False)
    tipo_doc = db.Column(db.SmallInteger, nullable=False)
    categoria = db.Column(db.String(255), nullable=False)
    mnt_trx_mm = db.Column(db.Numeric(22,17), nullable=False)
    num_trx = db.Column(db.Integer, nullable=False)
    pct_mnt_tot = db.Column(db.Numeric(18,17), nullable=False)
    pct_num_trx_tot = db.Column(db.Numeric(18,17), nullable=False)
    id = db.Column(db.Integer , primary_key=True, autoincrement=True)

    def __repr__(self):
        return f"<Clientes(documento={self.documento}, tipo_doc={self.tipo_doc}, categoria='{self.categoria}'>"

    def _to_dict(self):
        return {
            'id': self.id,
            'documento': self.documento,
            'tipo_doc': self.tipo_doc,
            'categoria': self.categoria,
            'mnt_trx_mm': self.mnt_trx_mm,
            'num_trx': self.num_trx,
            'pct_mnt_tot': self.pct_mnt_tot,
            'pct_num_trx_tot': self.pct_num_trx_tot
        }
