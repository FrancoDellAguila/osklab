"""
main.py - Complete FastAPI server for El Laboratorio de OSK
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict

from backend.game_engine import engine

app = FastAPI(title="El Laboratorio de OSK")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


class CreateRequest(BaseModel):
    name: str

class JoinRequest(BaseModel):
    name: str
    code: str


@app.get("/")
async def index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/lobby")
async def lobby():
    return FileResponse(os.path.join(FRONTEND_DIR, "lobby.html"))

@app.get("/game")
async def game():
    return FileResponse(os.path.join(FRONTEND_DIR, "game.html"))

@app.post("/api/create")
async def create_room(req: CreateRequest):
    ok, data = engine.create_room(req.name.strip())
    return data if ok else {"error": data.get("error")}

@app.post("/api/join")
async def join_room(req: JoinRequest):
    ok, data = engine.join_room(req.code.strip().upper(), req.name.strip())
    return data if ok else {"error": data.get("error")}


# ─── CONNECTION MANAGER ───────────────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.rooms: Dict[str, Dict[str, WebSocket]] = {}

    async def connect(self, code, player_id, ws):
        await ws.accept()
        if code not in self.rooms:
            self.rooms[code] = {}
        self.rooms[code][player_id] = ws

    def disconnect(self, code, player_id):
        if code in self.rooms:
            self.rooms[code].pop(player_id, None)
            if not self.rooms[code]:
                del self.rooms[code]

    async def send_to(self, code, player_id, data):
        ws = self.rooms.get(code, {}).get(player_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception:
                pass

    async def broadcast(self, code, data, exclude=None):
        for pid, ws in list(self.rooms.get(code, {}).items()):
            if pid == exclude:
                continue
            try:
                await ws.send_json(data)
            except Exception:
                pass

    async def broadcast_evil(self, code, data):
        room = engine.rooms.get(code)
        if not room:
            return
        from backend.models import Team
        evil_ids = {pid for pid, p in room.players.items() if p.role and p.role.team == Team.EVIL}
        for pid in evil_ids:
            await self.send_to(code, pid, data)


manager = ConnectionManager()


@app.websocket("/ws/{code}/{player_id}")
async def websocket_endpoint(ws: WebSocket, code: str, player_id: str):
    await manager.connect(code, player_id, ws)
    role_info = engine.get_player_role_info(code, player_id)
    if role_info:
        await manager.send_to(code, player_id, role_info)
    lobby_state = engine.get_lobby_state(code)
    if lobby_state:
        await manager.broadcast(code, lobby_state)

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await manager.send_to(code, player_id, {"type": "error", "message": "JSON inválido."})
                continue
            await _handle_message(code, player_id, msg.get("type", ""), msg)
    except WebSocketDisconnect:
        manager.disconnect(code, player_id)
        room = engine.rooms.get(code)
        name = room.players[player_id].name if room and player_id in room.players else "?"
        await manager.broadcast(code, {"type": "player_disconnected", "player_id": player_id, "player_name": name})


async def _handle_message(code, player_id, msg_type, msg):
    if msg_type == "start_game":
        ok, data = engine.start_game(code, player_id)
        if not ok:
            await manager.send_to(code, player_id, {"type": "error", **data}); return
        await manager.broadcast(code, {"type": "game_started", "messages": data["messages"]})
        for pid in engine.rooms[code].players:
            await manager.send_to(code, pid, engine.get_player_role_info(code, pid))
        if data.get("carmesi_id"):
            await manager.send_to(code, data["carmesi_id"], {
                "type": "carmesi_bluff_roles",
                "message": "Roles buenos NO en juego (puedes usarlos para mentir):",
                "roles": data["bluff_roles_for_carmesi"],
            })
        await manager.broadcast(code, engine.get_game_state(code))

    elif msg_type == "night_action":
        ok, data = engine.submit_night_action(code, player_id, msg.get("action", {}))
        await manager.send_to(code, player_id, {"type": "action_registered", "message": "Acción registrada."} if ok else {"type": "error", **data})

    elif msg_type == "end_night":
        ok, data = engine.end_night(code, player_id)
        if not ok:
            await manager.send_to(code, player_id, {"type": "error", **data}); return
        await manager.broadcast(code, data)
        if data["type"] != "game_over":
            for pid in engine.rooms[code].players:
                result = engine.get_night_result_for_player(code, pid)
                if result:
                    await manager.send_to(code, pid, result)
            director = next((p for p in engine.rooms[code].players.values() if p.role and p.role.id == "director"), None)
            if director:
                await manager.send_to(code, director.id, engine.get_director_board(code, director.id))

    elif msg_type == "chat_message":
        text = msg.get("text", "").strip()[:300]
        if not text: return
        channel = msg.get("channel", "public")
        ok, data = engine.send_message(code, player_id, text, channel)
        if not ok:
            await manager.send_to(code, player_id, {"type": "error", **data})
        elif channel == "villain":
            await manager.broadcast_evil(code, data)
        else:
            await manager.broadcast(code, data)

    elif msg_type == "start_voting":
        ok, data = engine.start_voting_phase(code, player_id)
        if ok: await manager.broadcast(code, data)
        else: await manager.send_to(code, player_id, {"type": "error", **data})

    elif msg_type == "cast_vote":
        ok, data = engine.vote(code, player_id, msg.get("target_id"))
        if ok: await manager.broadcast(code, data)
        else: await manager.send_to(code, player_id, {"type": "error", **data})

    elif msg_type == "finalize_vote":
        ok, data = engine.finalize_vote(code, player_id)
        if not ok:
            await manager.send_to(code, player_id, {"type": "error", **data}); return
        await manager.broadcast(code, data)

    elif msg_type == "repeat_vote":
        ok, data = engine.repeat_vote(code, player_id)
        if ok: await manager.broadcast(code, data)
        else: await manager.send_to(code, player_id, {"type": "error", **data})

    elif msg_type == "guardian_query":
        ok, data = engine.use_guardian_query(code, player_id, msg.get("role_id"))
        await manager.send_to(code, player_id, data if ok else {"type": "error", **data})

    elif msg_type == "police_interrogation":
        ok, data = engine.use_police_interrogation(code, player_id)
        if ok: await manager.broadcast(code, data)
        else: await manager.send_to(code, player_id, {"type": "error", **data})

    elif msg_type == "superosk_execute":
        ok, data = engine.use_superosk_execute(code, player_id, msg.get("target_id"))
        await manager.send_to(code, player_id, data if ok else {"type": "error", **data})

    elif msg_type == "get_state":
        await manager.send_to(code, player_id, engine.get_game_state(code))

    elif msg_type == "get_role":
        role_info = engine.get_player_role_info(code, player_id)
        if role_info: await manager.send_to(code, player_id, role_info)

    else:
        await manager.send_to(code, player_id, {"type": "error", "message": f"Tipo desconocido: {msg_type}"})
