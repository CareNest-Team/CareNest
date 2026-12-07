import mysql.connector
from mysql.connector import Error
from config import Config

def get_db_connection():
    try:
        return mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE
        )
    except Error as exc:
        raise RuntimeError(
            "Could not connect to MySQL. Check that MySQL Server is running "
            "and your DB_HOST, DB_USER, DB_PASSWORD and DB_NAME values are correct."
        ) from exc

def init_db():
    # Run schema.sql manually in MySQL Workbench before starting the application.
    conn = get_db_connection()
    conn.close()
