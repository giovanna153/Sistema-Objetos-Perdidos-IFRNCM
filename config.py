import secrets
import os
from urllib.parse import quote_plus
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
SQLITE_DATABASE_PATH = BASE_DIR / 'instance' / 'app.sqlite3'

class Config:
    DB_PASSWORD = os.getenv("DB_PASSWORD", "labinfo")
    DB_USERNAME = os.getenv("DB_USERNAME", "root")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv(
        "DB_NAME",
        "sistema_objetos_perdidos"
    )

     # Configurações do Supabase Storage
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    
    SUAP_URL = os.getenv('SUAP_URL', 'https://suap.ifrn.edu.br')
    SUAP_CLIENT_ID = os.getenv('SUAP_CLIENT_ID')
    SUAP_CLIENT_SECRET = os.getenv('SUAP_CLIENT_SECRET')

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        secrets.token_hex(16)
    )

    CURRENT_DATABASE = os.getenv(
        "CURRENT_DATABASE",
        "sqlite"
    ).lower()

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    if CURRENT_DATABASE == "sqlite":
        SQLALCHEMY_DATABASE_URI = (
            f"sqlite:///{SQLITE_DATABASE_PATH}"
        )

    elif CURRENT_DATABASE == "mysql":
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+mysqlconnector://"
            f"{DB_USERNAME}:{quote_plus(DB_PASSWORD)}"
            f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        )

    elif CURRENT_DATABASE == "postgresql":
        SQLALCHEMY_DATABASE_URI = (
            f"postgresql+psycopg2://"
            f"{DB_USERNAME}:{quote_plus(DB_PASSWORD)}"
            f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            
        )