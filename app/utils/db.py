from flask_sqlalchemy import SQLAlchemy

engine_options = {'pool_pre_ping': True, 'pool_size': 20, 'pool_timeout': 90, 'max_overflow': 10, 'pool_recycle': 1800}
db = SQLAlchemy(engine_options=engine_options)
