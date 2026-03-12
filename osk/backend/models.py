"""
models.py - Data models for El Laboratorio de OSK
Defines core data structures used throughout the game.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


class Team(str, Enum):
    GOOD = "buenos"
    EVIL = "malos"


class Phase(str, Enum):
    LOBBY = "lobby"
    NIGHT = "noche"
    DAY = "dia"
    VOTING = "votacion"
    GAME_OVER = "fin"


class PlayerStatus(str, Enum):
    ALIVE = "vivo"
    DEAD = "muerto"
    ZOMBIE = "zombie"  # Dead but still has one vote


@dataclass
class Role:
    id: str
    name: str
    team: Team
    description: str
    ability_description: str
    is_leader: bool = False          # El Carmesí
    is_shadow: bool = False          # La Sombra Suprema (takes over if leader dies)
    can_kill: bool = False           # Kills at night
    can_neutralize: bool = False     # Blocks abilities
    can_silence: bool = False        # Prevents speech/voting next day
    can_see_roles: bool = False      # Sees the moderator board
    can_protect: bool = False        # Protects a player
    can_investigate_pair: bool = False   # Checks if 2 players share a team
    can_execute: bool = False        # One-shot kill attempt on villain
    has_one_shot_info: bool = False  # Gets info first night only
    has_revenge_death: bool = False  # Effect triggers on death
    has_judge_curse: bool = False    # Double kill if voted out
    has_role_query: bool = False     # Can ask if a role exists
    has_evil_count: bool = False     # Can ask how many evils remain
    has_interrogation: bool = False  # Forces public role declarations
    ability_uses: int = -1           # -1 = unlimited, 0 = passive, N = N uses
    night_actor: bool = False        # Participates in night phase


@dataclass
class Player:
    id: str                          # WebSocket session ID
    name: str
    role: Optional[Role] = None
    status: PlayerStatus = PlayerStatus.ALIVE
    can_vote: bool = True
    can_speak: bool = True
    is_protected: bool = False
    is_neutralized: bool = False
    ability_uses_remaining: int = -1
    zombie_vote_used: bool = False   # Zombie already used their single vote
    is_admin: bool = False           # Room creator / game master


@dataclass
class GameRoom:
    code: str
    players: Dict[str, Player] = field(default_factory=dict)
    phase: Phase = Phase.LOBBY
    round_number: int = 0
    night_actions: Dict[str, Any] = field(default_factory=dict)  # role_id -> target_id
    votes: Dict[str, str] = field(default_factory=dict)          # voter_id -> target_id
    messages: List[Dict] = field(default_factory=list)
    villain_messages: List[Dict] = field(default_factory=list)
    night_log: List[str] = field(default_factory=list)           # What happened at night
    winner: Optional[Team] = None
    admin_id: Optional[str] = None
    shadow_active: bool = False      # True if La Sombra Suprema took over
    pending_double_kill: bool = False  # Judge curse active
