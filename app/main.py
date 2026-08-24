import os
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .connection_manager import ConnectionManager
from .game.room_manager import RoomManager
from .routes.rooms import create_room_router
from .ws.handlers import handle_disconnect, handle_message

load_dotenv()

CLIENT_URL = os.getenv('CLIENT_URL', '*')

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'] if CLIENT_URL == '*' else [CLIENT_URL],
    allow_methods=['*'],
    allow_headers=['*'],
)

connection_manager = ConnectionManager()
room_manager = RoomManager(connection_manager)

app.include_router(create_room_router(room_manager), prefix='/api/rooms')


@app.get('/health')
def health():
    return {'status': 'ok', 'timestamp': int(time.time() * 1000)}


@app.websocket('/ws')
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    player_id = str(uuid.uuid4())
    await connection_manager.connect(player_id, websocket)
    print(f'[+] {player_id} connected')

    try:
        while True:
            message = await websocket.receive_json()
            await handle_message(player_id, message, room_manager, connection_manager)
    except WebSocketDisconnect:
        await handle_disconnect(player_id, room_manager, connection_manager)
        print(f'[-] {player_id} disconnected')


public_dir = Path(__file__).resolve().parent.parent / 'public'
app.mount('/', StaticFiles(directory=public_dir, html=True), name='static')
