from app.config.default import Config
import os
import dotenv

dotenv.load_dotenv()


class DevelopmentConfig(Config):
    DEBUG = True
    DB_USER = os.getenv('DB_USER_TEST')
    DB_PASS = os.getenv('DB_PASS_TEST')
    DB_HOST = os.getenv('DB_HOST_TEST')
    DB_NAME = os.getenv('DB_NAME_TEST')
    DB_PORT = os.getenv('DB_PORT_TEST')
    SQLALCHEMY_DATABASE_URI = Config.get_db_uri(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_NAME)

    SQLALCHEMY_BINDS = {
        'mysql': Config.get_db_uri(DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_NAME)
    }
