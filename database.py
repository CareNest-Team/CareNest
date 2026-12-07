
import mysql.connector
from mysql.connector import Error
from config import Config

def get_db_connection():
    try:
        return mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            ssl_ca=Config.MYSQL_SSL_CA,
            ssl_verify_cert=True,
            connection_timeout=30
        )

    except Error as exc:
        print("MySQL connection error:", exc)
        raise RuntimeError(
            "Could not connect to the MySQL database."
        ) from exc


def init_db():
    conn = get_db_connection()
    conn.close()
