
import os
import pymysql
from dotenv import load_dotenv

# Load .env from the project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)


def get_db_connection():

    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    if not db_user or not db_password:
        raise RuntimeError(
            "DB_USER or DB_PASSWORD is missing from the .env file."
        )

    connection = pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=db_user,
        password=db_password,
        database=os.getenv("DB_NAME", "codefix"),
        cursorclass=pymysql.cursors.DictCursor
    )

    return connection
