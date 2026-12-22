# main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from typing import List
import json

app = FastAPI()

# Serve the frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")

class LobbyManager:
    def __init__(self):
        self.active_lobbies = {}

    async def connect(self, lobby_id: str, player_id: str, websocket: WebSocket):
        await websocket.accept()
        if lobby_id not in self.active_lobbies:
            self.active_lobbies[lobby_id] = {}
        self.active_lobbies[lobby_id][player_id] = websocket
        
        # Broadcast new player joined
        await self.broadcast(lobby_id, player_id, {"action": "join", "player": player_id})

    def disconnect(self, lobby_id: str, player_id: str):
        if lobby_id in self.active_lobbies and player_id in self.active_lobbies[lobby_id]:
            del self.active_lobbies[lobby_id][player_id]

    async def broadcast(self, lobby_id: str, sender_id: str, message: dict):
        if lobby_id in self.active_lobbies:
            for pid, ws in self.active_lobbies[lobby_id].items():
                if pid != sender_id:
                    try:
                        await ws.send_json(message)
                    except:
                        pass

manager = LobbyManager()

@app.websocket("/ws/{lobby_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, lobby_id: str, player_id: str):
    await manager.connect(lobby_id, player_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # data contains { "x": 0, "y": 0, "z": 0, "rot": 0, "vehicle": "car" }
            data["player"] = player_id
            await manager.broadcast(lobby_id, player_id, data)
    except WebSocketDisconnect:
        manager.disconnect(lobby_id, player_id)
        await manager.broadcast(lobby_id, player_id, {"action": "leave", "player": player_id})
