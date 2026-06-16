# This module will serve our frontend files and establish the 
# real-time WebSocket connection to feed coordinates to our 3D globe.

import os
import sys

# Crucial Windows fix: Explicitly force the root directory into Python's runtime search paths
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from src.database.client import QuestDBClient

app = FastAPI(title="Real-Time Satellite Tracker API")
# Enable Cross-Origin Resource Sharing (CORS) so your frontend browser can talk to your backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """Simple API health check endpoint."""
    return {"status": "online", "cluster": "QuestDB connected"}

@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """
    Establishes a persistent, live WebSocket tunnel with the frontend browser.
    Continuously fetches the latest coordinates from QuestDB and streams them out.
    """
    await websocket.accept()
    print(f"Frontend browser client connected to telemetry stream.")

    # initilize db connection
    db = QuestDBClient()
    try:
        db.connect()
    except Exception as e:
        await websocket.close(code=1011, reason="db connection failed")
        return
    
    try:
        while True:
            # SQL Query to pull the absolute latest coordinate frame for each unique satellite
            latest_position_query = """
            SELECT name, latitude, longitude, altitude_km, recorded_at
            FROM satellite_telemetry
            LATEST BY name;
            """

            telemetry_data = []
            if db.conn:
                with db.conn.cursor() as cur:
                    cur.execute(latest_position_query)
                    rows = cur.fetchall()
                    for row in rows:
                        telemetry_data.append({
                            "name": row[0],
                            "latitude": row[1],
                            "longitude": row[2],
                            "altitude": row[3],
                            "timestamp": str(row[4])
                        })


            # Send the data payload down the WebSocket channel to the browser as JSON
            if telemetry_data:
                await websocket.send_json(telemetry_data)

            # Tick every 1 second to update the map layout in real-time
            await asyncio.sleep(1)
    
    except WebSocketDisconnect:
        print("Frontend browser client disconnected from stream.")
    finally:
        db.close()