import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'clave_por_defecto')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_NAME = os.getenv('DB_NAME', 'bank')
    DB_USER = os.getenv('DB_USER', 'bankuser')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'securepass')
