import threading
import mysql.connector


class DBConnection:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, host="localhost", port=3306, user="root",
                 password="", database="autoparts"):
        if self._initialized:
            return
        self._config = dict(
            host=host, port=port, user=user,
            password=password, database=database,
            autocommit=True,
        )
        self._conn = None
        self._initialized = True

    def connect(self):
        if self._conn is None or not self._conn.is_connected():
            self._conn = mysql.connector.connect(**self._config)
        return self._conn

    def fetch_all(self, query: str, params=None) -> list[dict]:
        with self._lock:
            cursor = self.connect().cursor(dictionary=True)
            try:
                cursor.execute(query, params or ())
                return cursor.fetchall()
            finally:
                cursor.close()

    def fetch_one(self, query: str, params=None) -> dict | None:
        with self._lock:
            cursor = self.connect().cursor(dictionary=True)
            try:
                cursor.execute(query, params or ())
                return cursor.fetchone()
            finally:
                cursor.close()

    def execute_commit(self, query: str, params=None) -> int:
        with self._lock:
            conn = self.connect()
            cursor = conn.cursor()
            try:
                cursor.execute(query, params or ())
                conn.commit()
                return cursor.lastrowid
            finally:
                cursor.close()
