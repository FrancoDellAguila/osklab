"""
game_engine.py - Core game engine for El Laboratorio de OSK
Manages all game rooms, player state, and orchestrates phase transitions.
This module is completely independent of the web framework.
"""

import random
import string
import uuid
from typing import Dict, Optional, List, Any, Tuple

from backend.models import GameRoom, Player, Phase, PlayerStatus, Team
from backend.roles import ROLE_MAP, ROLE_SETS, ALL_ROLES
from game_logic.abilities import resolve_night_actions, resolve_vote_death, check_victory
from game_logic.voting import cast_vote, resolve_vote, get_vote_summary
from game_logic.phases import start_night, start_day, start_voting, end_game


class GameEngine:
    """
    Central engine managing all active game rooms.
    All methods return (success: bool, data: dict) tuples.
    The WebSocket server calls these methods and broadcasts the results.
    """

    def __init__(self):
        self.rooms: Dict[str, GameRoom] = {}  # code → GameRoom

    # ──────────────────────────────────────────────────────────────────
    # LOBBY MANAGEMENT
    # ──────────────────────────────────────────────────────────────────

    def create_room(self, admin_name: str) -> Tuple[bool, Dict]:
        """Create a new game room. Returns (True, {code, player_id})."""
        code = self._generate_code()
        player_id = str(uuid.uuid4())
        room = GameRoom(code=code, admin_id=player_id)
        admin = Player(id=player_id, name=admin_name, is_admin=True)
        room.players[player_id] = admin
        self.rooms[code] = room
        return True, {"code": code, "player_id": player_id}

    def join_room(self, code: str, player_name: str) -> Tuple[bool, Dict]:
        """Join an existing room. Returns (True, {player_id}) or (False, {error})."""
        code = code.upper()
        if code not in self.rooms:
            return False, {"error": "Sala no encontrada."}
        room = self.rooms[code]
        if room.phase != Phase.LOBBY:
            return False, {"error": "La partida ya comenzó."}
        if len(room.players) >= 18:
            return False, {"error": "La sala está llena (máx 18 jugadores)."}
        # Check duplicate name
        if any(p.name.lower() == player_name.lower() for p in room.players.values()):
            return False, {"error": "Ese nombre ya está en uso."}

        player_id = str(uuid.uuid4())
        player = Player(id=player_id, name=player_name)
        room.players[player_id] = player
        return True, {"player_id": player_id, "code": code}

    def get_lobby_state(self, code: str) -> Dict:
        """Return lobby state for broadcast."""
        room = self.rooms.get(code)
        if not room:
            return {}
        return {
            "type": "lobby_state",
            "code": code,
            "player_count": len(room.players),
            "players": [{"id": p.id, "name": p.name, "is_admin": p.is_admin}
                        for p in room.players.values()],
            "can_start": len(room.players) >= 6,
        }

    # ──────────────────────────────────────────────────────────────────
    # GAME START
    # ──────────────────────────────────────────────────────────────────

    def start_game(self, code: str, requester_id: str) -> Tuple[bool, Dict]:
        """Assign roles and start the first night."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        if room.admin_id != requester_id:
            return False, {"error": "Solo el administrador puede iniciar la partida."}

        n = len(room.players)
        if n < 10:
            return False, {"error": f"Se necesitan al menos 6 jugadores (hay {n})."}

        # Pick closest role set
        role_set_key = min(ROLE_SETS.keys(), key=lambda k: abs(k - n))
        role_ids = ROLE_SETS[role_set_key].copy()

        # If more players than roles, add Fanáticos
        while len(role_ids) < n:
            role_ids.append("fanatico")

        role_ids = role_ids[:n]
        random.shuffle(role_ids)

        player_list = list(room.players.values())
        for i, player in enumerate(player_list):
            role = ROLE_MAP[role_ids[i]]
            player.role = role
            player.ability_uses_remaining = role.ability_uses

        # Check if Sombra Suprema is in play
        room.shadow_active = any(p.role and p.role.is_shadow for p in room.players.values())

        # Tell El Carmesí which 2 good roles are NOT in play
        in_play_ids = {p.role.id for p in room.players.values() if p.role}
        all_good_ids = [r.id for r in ALL_ROLES if r.team == Team.GOOD]
        not_in_play = [rid for rid in all_good_ids if rid not in in_play_ids]
        bluff_roles = random.sample(not_in_play, min(2, len(not_in_play)))

        carmesi = next((p for p in room.players.values() if p.role and p.role.is_leader), None)

        messages = start_night(room)

        return True, {
            "type": "game_started",
            "messages": messages,
            "bluff_roles_for_carmesi": bluff_roles,
            "carmesi_id": carmesi.id if carmesi else None,
        }

    # ──────────────────────────────────────────────────────────────────
    # NIGHT ACTIONS
    # ──────────────────────────────────────────────────────────────────

    def submit_night_action(self, code: str, player_id: str, action: Dict) -> Tuple[bool, Dict]:
        """Record a night action from a player."""
        room = self.rooms.get(code)
        if not room or room.phase != Phase.NIGHT:
            return False, {"error": "No es fase de noche."}

        player = room.players.get(player_id)
        if not player or not player.role:
            return False, {"error": "Jugador no encontrado."}

        role_id = player.role.id
        room.night_actions[role_id] = {**action, "player_id": player_id}

        return True, {"type": "action_registered", "role_id": role_id}

    def end_night(self, code: str, requester_id: str) -> Tuple[bool, Dict]:
        """Admin advances from Night to Day. Resolves all night actions."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        if room.admin_id != requester_id:
            return False, {"error": "Solo el administrador puede avanzar la fase."}
        if room.phase != Phase.NIGHT:
            return False, {"error": "No es fase de noche."}

        night_log = resolve_night_actions(room)
        check_victory(room)

        if room.winner:
            msgs = end_game(room)
            return True, {
                "type": "game_over",
                "winner": room.winner.value,
                "messages": msgs,
                "night_log": night_log,
            }

        day_msgs = start_day(room, night_log)
        return True, {
            "type": "day_started",
            "messages": day_msgs,
            "night_log": night_log,
            "alive_players": self._alive_players(room),
        }

    def get_night_result_for_player(self, code: str, player_id: str) -> Dict:
        """Return private night action result for a specific player."""
        room = self.rooms.get(code)
        if not room:
            return {}
        player = room.players.get(player_id)
        if not player or not player.role:
            return {}

        role_id = player.role.id
        action = room.night_actions.get(role_id, {})
        result = action.get("result")

        if result is None:
            return {}

        players = room.players

        # Format result based on role
        if role_id == "telepata":
            return {
                "type": "night_result",
                "role": role_id,
                "message": "Hay al menos un malo entre los dos." if result else "Ninguno de los dos es malo.",
            }
        elif role_id == "fotografo":
            return {
                "type": "night_result",
                "role": role_id,
                "message": "Son del mismo equipo." if result else "Son de equipos distintos.",
            }
        elif role_id == "contador":
            return {
                "type": "night_result",
                "role": role_id,
                "message": f"Quedan {result} malos vivos.",
            }
        elif role_id == "periodista":
            names = [players[pid].name for pid in result if pid in players]
            return {
                "type": "night_result",
                "role": role_id,
                "message": f"Tus sospechosos son: {', '.join(names)} (uno de ellos es malo).",
            }
        elif role_id == "informante":
            return {
                "type": "night_result",
                "role": role_id,
                "message": f"Hay {result} malos en los 2 asientos a cada lado tuyo.",
            }

        return {}

    def get_director_board(self, code: str, player_id: str) -> Dict:
        """Return the full role board for El Director."""
        room = self.rooms.get(code)
        if not room:
            return {}
        player = room.players.get(player_id)
        if not player or not player.role or player.role.id != "director":
            return {"error": "No autorizado."}

        board = [
            {"name": p.name, "role": p.role.name if p.role else "?", "status": p.status.value}
            for p in room.players.values()
        ]
        return {"type": "director_board", "board": board}

    # ──────────────────────────────────────────────────────────────────
    # DAY / CHAT
    # ──────────────────────────────────────────────────────────────────

    def send_message(self, code: str, player_id: str, text: str, channel: str = "public") -> Tuple[bool, Dict]:
        """Post a chat message. Channel: 'public' or 'villain'."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        player = room.players.get(player_id)
        if not player:
            return False, {"error": "Jugador no encontrado."}
        if not player.can_speak and channel == "public":
            return False, {"error": "Estás silenciado."}

        # Villain chat only accessible to evil players
        if channel == "villain":
            if not player.role or player.role.team != Team.EVIL:
                return False, {"error": "No eres un villano."}

        msg = {
            "player_id": player_id,
            "player_name": player.name,
            "text": text,
            "channel": channel,
            "round": room.round_number,
        }

        if channel == "villain":
            room.villain_messages.append(msg)
        else:
            room.messages.append(msg)

        return True, {"type": "new_message", **msg}

    # ──────────────────────────────────────────────────────────────────
    # VOTING
    # ──────────────────────────────────────────────────────────────────

    def start_voting_phase(self, code: str, requester_id: str) -> Tuple[bool, Dict]:
        """Admin starts the voting phase."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        if room.admin_id != requester_id:
            return False, {"error": "Solo el admin puede iniciar la votación."}

        msgs = start_voting(room)
        return True, {"type": "voting_started", "messages": msgs, "alive_players": self._alive_players(room)}

    def vote(self, code: str, voter_id: str, target_id: str) -> Tuple[bool, Dict]:
        """Cast a vote."""
        room = self.rooms.get(code)
        if not room or room.phase != Phase.VOTING:
            return False, {"error": "No es fase de votación."}

        success, msg = cast_vote(room, voter_id, target_id)
        if not success:
            return False, {"error": msg}

        return True, {
            "type": "vote_cast",
            "voter": room.players[voter_id].name,
            "target": room.players[target_id].name,
            "message": msg,
            "vote_summary": get_vote_summary(room),
        }

    def finalize_vote(self, code: str, requester_id: str) -> Tuple[bool, Dict]:
        """Admin closes voting and applies result."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        if room.admin_id != requester_id:
            return False, {"error": "Solo el admin puede cerrar la votación."}

        eliminated_id, message, is_tie = resolve_vote(room)

        extra_msgs = []
        if eliminated_id:
            extra_msgs = resolve_vote_death(room, eliminated_id)
            check_victory(room)

        if room.winner:
            msgs = end_game(room)
            return True, {
                "type": "game_over",
                "winner": room.winner.value,
                "messages": msgs + extra_msgs,
                "vote_message": message,
            }

        # Move to Night
        night_msgs = start_night(room)
        return True, {
            "type": "night_started",
            "vote_message": message,
            "extra_messages": extra_msgs,
            "messages": night_msgs,
            "alive_players": self._alive_players(room),
            "is_tie": is_tie,
        }

    def repeat_vote(self, code: str, requester_id: str) -> Tuple[bool, Dict]:
        """Admin resets votes for a re-vote on tied players."""
        room = self.rooms.get(code)
        if not room:
            return False, {"error": "Sala no encontrada."}
        if room.admin_id != requester_id:
            return False, {"error": "Solo el admin puede repetir la votación."}
        room.votes = {}
        return True, {"type": "vote_reset", "message": "Votación reiniciada. Voten de nuevo."}

    # ──────────────────────────────────────────────────────────────────
    # SPECIAL ABILITIES (DAY)
    # ──────────────────────────────────────────────────────────────────

    def use_guardian_query(self, code: str, player_id: str, queried_role_id: str) -> Tuple[bool, Dict]:
        """Guardián del Archivo: check if a role is in play."""
        room = self.rooms.get(code)
        player = room.players.get(player_id) if room else None
        if not player or not player.role or player.role.id != "guardian":
            return False, {"error": "No tienes esta habilidad."}
        if player.ability_uses_remaining == 0:
            return False, {"error": "Ya usaste tu habilidad."}

        in_play = any(p.role and p.role.id == queried_role_id for p in room.players.values())
        player.ability_uses_remaining = 0

        role_name = ROLE_MAP.get(queried_role_id, {})
        rname = role_name.name if role_name else queried_role_id

        return True, {
            "type": "guardian_result",
            "message": f"El rol '{rname}' {'está' if in_play else 'NO está'} en juego.",
        }

    def use_police_interrogation(self, code: str, player_id: str) -> Tuple[bool, Dict]:
        """Policía starts a public interrogation round."""
        room = self.rooms.get(code)
        player = room.players.get(player_id) if room else None
        if not player or not player.role or player.role.id != "policia":
            return False, {"error": "No tienes esta habilidad."}
        if player.ability_uses_remaining == 0:
            return False, {"error": "Ya usaste tu interrogatorio."}

        player.ability_uses_remaining = 0
        return True, {
            "type": "interrogation_started",
            "message": "¡El Policía inicia un interrogatorio! Cada jugador debe declarar un rol (pueden mentir).",
        }

    def use_superosk_execute(self, code: str, player_id: str, target_id: str) -> Tuple[bool, Dict]:
        """Superosk attempts to kill the villain."""
        room = self.rooms.get(code)
        player = room.players.get(player_id) if room else None
        if not player or not player.role or player.role.id != "superosk":
            return False, {"error": "No tienes esta habilidad."}
        if player.ability_uses_remaining == 0:
            return False, {"error": "Ya usaste tu habilidad."}

        player.ability_uses_remaining = 0
        # Queue for night resolution
        room.night_actions["superosk"] = {"target": target_id}

        return True, {
            "type": "superosk_queued",
            "message": "Superosk intentará ejecutar al objetivo esta noche.",
        }

    # ──────────────────────────────────────────────────────────────────
    # PLAYER INFO
    # ──────────────────────────────────────────────────────────────────

    def get_player_role_info(self, code: str, player_id: str) -> Dict:
        """Return role card data for a specific player."""
        room = self.rooms.get(code)
        if not room:
            return {}
        player = room.players.get(player_id)
        if not player or not player.role:
            return {}

        evil_teammates = []
        if player.role.team == Team.EVIL:
            evil_teammates = [
                {"id": p.id, "name": p.name, "role": p.role.name}
                for p in room.players.values()
                if p.role and p.role.team == Team.EVIL and p.id != player_id
            ]

        return {
            "type": "role_info",
            "role_id": player.role.id,
            "role_name": player.role.name,
            "team": player.role.team.value,
            "description": player.role.description,
            "ability": player.role.ability_description,
            "ability_uses": player.ability_uses_remaining,
            "evil_teammates": evil_teammates,
            "is_admin": player.is_admin,
        }

    def get_game_state(self, code: str) -> Dict:
        """Return public game state for broadcast."""
        room = self.rooms.get(code)
        if not room:
            return {}

        alive = self._alive_players(room)
        return {
            "type": "game_state",
            "phase": room.phase.value,
            "round": room.round_number,
            "alive_players": alive,
            "alive_count": len([p for p in room.players.values() if p.status != PlayerStatus.DEAD]),
            "messages": room.messages[-50:],  # last 50 messages
        }

    # ──────────────────────────────────────────────────────────────────
    # HELPERS
    # ──────────────────────────────────────────────────────────────────

    def _alive_players(self, room: GameRoom) -> List[Dict]:
        return [
            {
                "id": p.id,
                "name": p.name,
                "status": p.status.value,
                "can_speak": p.can_speak,
                "can_vote": p.can_vote and not p.zombie_vote_used,
            }
            for p in room.players.values()
            if p.status != PlayerStatus.DEAD
        ]

    def _generate_code(self) -> str:
        while True:
            code = "".join(random.choices(string.ascii_uppercase, k=5))
            if code not in self.rooms:
                return code


# Singleton engine instance
engine = GameEngine()
