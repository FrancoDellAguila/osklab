"""
voting.py - Voting phase logic for El Laboratorio de OSK
"""

from typing import Dict, Optional, Tuple, List, TYPE_CHECKING

if TYPE_CHECKING:
    from backend.models import GameRoom


def cast_vote(room: "GameRoom", voter_id: str, target_id: str) -> Tuple[bool, str]:
    """
    Register a vote. Returns (success, message).
    Zombies can only vote once in the entire game.
    """
    from backend.models import PlayerStatus
    players = room.players

    if voter_id not in players:
        return False, "Jugador no encontrado."

    voter = players[voter_id]

    # Check if voter is allowed
    if voter.status == PlayerStatus.DEAD:
        return False, "Los muertos no pueden votar."

    if voter.status == PlayerStatus.ZOMBIE:
        if voter.zombie_vote_used:
            return False, "Ya usaste tu voto único como zombie."
        # Mark zombie vote as consumed after this use
        voter.zombie_vote_used = True

    if not voter.can_vote:
        return False, "Estás silenciado y no puedes votar."

    if target_id not in players:
        return False, "Objetivo no encontrado."

    target = players[target_id]
    if target.status == PlayerStatus.DEAD:
        return False, "No puedes votar por un jugador muerto."

    room.votes[voter_id] = target_id
    return True, f"Voto registrado contra {target.name}."


def tally_votes(room: "GameRoom") -> Dict[str, int]:
    """Return vote counts per target player ID."""
    from backend.models import PlayerStatus
    counts: Dict[str, int] = {}
    players = room.players

    for voter_id, target_id in room.votes.items():
        voter = players.get(voter_id)
        if not voter:
            continue

        # Fantasma zombie has double vote
        weight = 2 if (voter.status == PlayerStatus.ZOMBIE and
                       voter.role and voter.role.id == "fantasma") else 1

        counts[target_id] = counts.get(target_id, 0) + weight

    return counts


def resolve_vote(room: "GameRoom") -> Tuple[Optional[str], str, bool]:
    """
    Determine voting outcome.
    Returns (eliminated_player_id | None, message, is_tie)
    """
    counts = tally_votes(room)
    if not counts:
        return None, "Nadie recibió votos.", False

    max_votes = max(counts.values())
    leaders = [pid for pid, v in counts.items() if v == max_votes]

    if len(leaders) > 1:
        names = [room.players[pid].name for pid in leaders if pid in room.players]
        return None, f"Empate entre: {', '.join(names)}. Nadie es eliminado.", True

    eliminated_id = leaders[0]
    eliminated = room.players.get(eliminated_id)
    name = eliminated.name if eliminated else "Desconocido"
    return eliminated_id, f"{name} fue eliminado con {max_votes} votos.", False


def get_vote_summary(room: "GameRoom") -> List[Dict]:
    """Return a list of {voter, target, votes} for display."""
    players = room.players
    counts = tally_votes(room)
    summary = []

    for target_id, count in sorted(counts.items(), key=lambda x: -x[1]):
        target = players.get(target_id)
        voters = [players[v].name for v, t in room.votes.items()
                  if t == target_id and v in players]
        summary.append({
            "target_id": target_id,
            "target_name": target.name if target else "?",
            "votes": count,
            "voters": voters,
        })

    return summary
