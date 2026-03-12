"""
phases.py - Game phase transitions for El Laboratorio de OSK
"""

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from backend.models import GameRoom


def start_night(room: "GameRoom") -> List[str]:
    """Transition to Night phase. Returns narrative messages."""
    from backend.models import Phase
    room.phase = Phase.NIGHT
    room.night_actions = {}
    room.round_number += 1
    messages = [
        f"🌑 Noche {room.round_number} — El laboratorio se sume en la oscuridad...",
        "Todos cierran los ojos. Solo las sombras actúan.",
    ]
    return messages


def start_day(room: "GameRoom", night_log: List[str]) -> List[str]:
    """Transition to Day phase. Returns narrative messages."""
    from backend.models import Phase
    room.phase = Phase.DAY
    room.votes = {}

    messages = [
        f"☀️ Amanecer — Día {room.round_number}",
        "El laboratorio despierta. El moderador narra los fragmentos que recuerda...",
    ]
    messages += night_log
    return messages


def start_voting(room: "GameRoom") -> List[str]:
    """Transition to Voting phase."""
    from backend.models import Phase
    room.phase = Phase.VOTING
    room.votes = {}
    return [
        "🗳️ ¡Es hora de votar! Decidan quién debe ser eliminado.",
        "Los jugadores vivos (y zombies con voto) pueden emitir su voto.",
    ]


def end_game(room: "GameRoom") -> List[str]:
    """Transition to Game Over state."""
    from backend.models import Phase, Team
    room.phase = Phase.GAME_OVER
    if room.winner == Team.GOOD:
        return [
            "🏆 ¡LOS BUENOS GANAN!",
            "El Carmesí ha sido detenido. El laboratorio de OSK cierra sus puertas.",
        ]
    else:
        return [
            "💀 ¡LOS MALOS GANAN!",
            "El Carmesí controla el laboratorio. OSK cae en la oscuridad.",
        ]
