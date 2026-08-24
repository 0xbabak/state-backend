# Territory Wars — Real-Time Multiplayer Game Backend

A real-time multiplayer strategy game built with **FastAPI** and **WebSocket**, supporting room-based gameplay and low-latency state synchronization. Players join rooms and compete to capture tiles on a 10×10 grid, winning by controlling more than 50% of the territory.

## Features

- **Room-based multiplayer** — create or join rooms, 2–4 players per room
- **Authoritative server architecture** — clients send inputs, the server validates, updates, and broadcasts game state to prevent desynchronization and cheating
- **Low-latency state sync** — game state is broadcast over WebSocket immediately after every action
- **Anti-cheat validation** — server enforces tile ownership, adjacency, and troop limits
- **Troop generation** — each owned tile generates +1 troop every 2 seconds (cap: 50)
- **Win condition** — first player to control 51+ tiles wins

## Tech Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.10+ |
| Web framework | FastAPI |
| Real-time | WebSocket (native, via Starlette/FastAPI) |
| ASGI server | Uvicorn |
| Data validation | Pydantic |

## Project Structure

```
app/
├── schemas.py               # Pydantic models: Tile, Player, GameState, RoomInfo, TroopMoveInput
├── constants.py              # Grid size, win threshold, troop settings
├── connection_manager.py     # Tracks WebSocket connections and room membership, broadcasts to rooms
├── game/
│   ├── input_validator.py    # Validates troop move payloads and adjacency
│   ├── game_room.py          # Room state, game loop, troop combat logic
│   └── room_manager.py       # Creates rooms, routes player actions, triggers broadcasts
├── ws/
│   └── handlers.py           # WebSocket message dispatch (create/join/leave/start/sendTroops)
├── routes/
│   └── rooms.py               # REST GET /api/rooms
└── main.py                    # FastAPI app, WebSocket endpoint, static file serving
public/
└── index.html                 # Frontend (HTML, CSS, vanilla JS over native WebSocket)
run.py                          # Dev entry point
```

## Getting Started

**Prerequisites:** Python 3.10+

```bash
# Create a virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Start the development server (auto-reloads on change)
python run.py

# Or run directly with uvicorn
uvicorn app.main:app --reload --port 3001
```

The server runs on `http://localhost:3001` by default. Open that URL in a browser to play.

## Environment Variables

Create a `.env` file in the project root:

```
PORT=3001
CLIENT_URL=http://localhost:3000
```

## How to Play

1. Enter your name and create or join a room
2. Wait for 2–4 players, then click **Start Game**
3. Each player starts at a corner with 10 troops
4. Click one of your tiles to select it, then click an adjacent tile to send troops
   - **Attack** (enemy/neutral tile) — sends all troops minus 1
   - **Reinforce** (your own tile) — sends half your troops
5. Tiles generate +1 troop every 2 seconds while you own them
6. Capture 51 or more tiles to win

## Authoritative Server Architecture

```
Client                          Server
  │                               │
  │── sendTroops(from, to, n) ───▶│  validate: ownership, adjacency, troop count
  │                               │  update: apply move, resolve combat
  │◀── gameState(tiles, players) ─│  broadcast to all players in room
  │                               │
```

Clients never send positions or compute game state — they only send intent. The server is the single source of truth, which prevents desynchronization and cheating.

## WebSocket Protocol

A single endpoint (`/ws`) carries all real-time traffic as JSON messages of the shape `{ "event": string, "data": any }`, keeping the protocol simple and dependency-free.

**Client → Server**

| Event | Payload | Description |
|---|---|---|
| `createRoom` | `{ name }` | Create a new room |
| `joinRoom` | `{ roomId, playerName }` | Join an existing room |
| `leaveRoom` | — | Leave the current room |
| `getRooms` | — | Request list of open rooms |
| `startGame` | — | Start the game (requires 2+ players) |
| `sendTroops` | `{ fromX, fromY, toX, toY, amount }` | Move troops to an adjacent tile |

**Server → Client**

| Event | Payload | Description |
|---|---|---|
| `roomCreated` | `RoomInfo` | Room was created successfully |
| `roomJoined` | `{ roomId, playerId, playerColor, players }` | Joined a room |
| `roomLeft` | — | Left the room |
| `roomList` | `RoomInfo[]` | List of available rooms |
| `playerJoined` | `Player` | Another player joined |
| `playerLeft` | `playerId` | A player disconnected |
| `gameStarted` | — | Game has begun |
| `gameState` | `GameState` | Full tile and player state update |
| `error` | `string` | Validation or action error |

## REST API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/rooms` | List all active rooms |
| `GET` | `/health` | Server health check |

## Game Constants

| Constant | Value | Description |
|---|---|---|
| Grid size | 10 × 10 | 100 tiles total |
| Win threshold | 51 tiles | > 50% of the map |
| Max players | 4 | Per room |
| Starting troops | 10 | At spawn tile |
| Troop cap | 50 | Per tile |
| Troop generation | Every 2s | +1 per owned tile |
