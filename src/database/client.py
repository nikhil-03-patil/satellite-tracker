# src/database/client.py
import socket
import psycopg
from datetime import datetime, timezone
from typing import List, Dict, Any

class QuestDBClient:
    """Manages the connection lifecycle and high-speed ingestion routines into QuestDB."""

    def __init__(self):
        # Postgres wire port (8812) is used for schema creation and analytical SELECT queries
        self.conn_str = "host=localhost port=8812 user=admin password=quest_space_secret dbname=qdb"
        self.conn = None
        
        # InfluxDB Line Protocol (ILP) parameters over raw TCP port (9009) for firehose ingestion
        self.ilp_host = "localhost"
        self.ilp_port = 9009
        self.ilp_socket = None

    def connect(self):
        """Establishes dual connections to the database cluster (SQL query channel + ILP ingestion channel)."""
        try:
            # 1. Connect to Postgres Wire Protocol
            if not self.conn:
                self.conn = psycopg.connect(self.conn_str)
                self.conn.autocommit = True
                
            # 2. Open a persistent TCP Socket for ILP high-speed writes
            if not self.ilp_socket:
                self.ilp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.ilp_socket.connect((self.ilp_host, self.ilp_port))
                
            print("🚀 Successfully linked into QuestDB Storage Cluster (SQL + High-Speed ILP Ingestion).")
        except Exception as e:
            print(f"❌ Database cluster connection breakdown: {e}")
            raise

    def init_schema(self):
        """Creates our time-series telemetry table layout if it doesn't exist."""
        if not self.conn:
            self.connect()
            
        create_table_query = """
        CREATE TABLE IF NOT EXISTS satellite_telemetry (
            name SYMBOL,
            latitude DOUBLE,
            longitude DOUBLE,
            altitude_km DOUBLE,
            recorded_at TIMESTAMP
        ) TIMESTAMP(recorded_at) PARTITION BY DAY;
        """
        with self.conn.cursor() as cur:
            cur.execute(create_table_query)
            print("📋 Satellite telemetry storage schema synchronized successfully.")

    def bulk_insert_ilp(self, dataset: List[Dict[str, Any]]):
        """
        Sends a massive bundle of satellite records over the raw TCP socket in a single flush.
        """
        if not self.ilp_socket:
            self.connect()

        lines = []
        now_ns = int(datetime.now(timezone.utc).timestamp() * 1e9)

        for record in dataset:
            clean_name = record["name"].replace(" ", "_").replace(",", "").replace("=", "")
            line = f"satellite_telemetry,name={clean_name} latitude={record['latitude']},longitude={record['longitude']},altitude_km={record['altitude_km']} {now_ns}\n"
            lines.append(line)

        payload = "".join(lines)
        try:
            self.ilp_socket.sendall(payload.encode("utf-8"))
        except Exception as e:
            print(f"⚠️ High-speed ILP chunk drop: {e}. Attempting reconnect...")
            self.ilp_socket = None

    def close(self):
        """Gracefully tears down connection threads."""
        if self.conn:
            self.conn.close()
        if self.ilp_socket:
            self.ilp_socket.close()
            self.ilp_socket = None
        print("🔌 DB Connection channels closed cleanly.")