from app.config.development import DevelopmentConfig
from app.config.production import ProductionConfig

configurations = {
    'development': DevelopmentConfig,
    'production': ProductionConfig
}

Config = configurations['development']
