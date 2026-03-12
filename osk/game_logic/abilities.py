"""
abilities.py - Resolves night abilities and special effects
Each function takes the GameRoom and returns a list of narrative log strings.
"""

import random
from typing import TYPE_CHECKING, List, Tuple

if TYPE_CHECKING:
    from backend.models import GameRoom, Player


def resolve_night_actions(room: "GameRoom") -> List[str]:
    """
    Process all night actions in the correct order:
    1. Médium (protection)
    2. Telépata (investigation)
    3. Director (board peek)
    4. Neutralizador (block)
    5. Secuestrador (silence)
    6. Info abilities (Periodista, Informante, Fotógrafo, Contador)
    7. Superosk (execute attempt)
    8. El Carmesí (kill)
    Returns a list of narrative messages for the mod log.
    """
    log = []
    actions = room.night_actions
    players = room.players

    # Reset per-night states
    for p in players.values():
        p.is_protected = False
        p.is_neutralized = False
        # Silence was set last night, clear it
        p.can_speak = True
        p.can_vote = True

    # 1. MÉDIUM – protection
    if "medium" in actions:
        target_id = actions["medium"].get("target")
        if target_id and target_id in players:
            players[target_id].is_protected = True
            log.append(f"[MÉDIUM] Protege a {players[target_id].name}.")

    # 2. TELÉPATA – check pair
    # Result delivered privately; log only that it happened
    if "telepata" in actions:
        a_id = actions["telepata"].get("target_a")
        b_id = actions["telepata"].get("target_b")
        if a_id and b_id and a_id in players and b_id in players:
            a, b = players[a_id], players[b_id]
            result = (a.role.team.value != b.role.team.value)  # True = different teams, one could be evil
            actions["telepata"]["result"] = result
            log.append(f"[TELÉPATA] Investigó a {a.name} y {b.name}.")

    # 3. DIRECTOR – sees full board
    # Already handled in WS: they receive the board on request. Log only.
    if "director" in actions:
        log.append("[DIRECTOR] Consultó el cuadro del moderador.")

    # 4. NEUTRALIZADOR – block abilities
    if "neutralizador" in actions:
        target_id = actions["neutralizador"].get("target")
        if target_id and target_id in players:
            players[target_id].is_neutralized = True
            log.append(f"[NEUTRALIZADOR] Neutralizó a {players[target_id].name}.")

    # 5. SECUESTRADOR – silence
    if "secuestrador" in actions:
        target_id = actions["secuestrador"].get("target")
        if target_id and target_id in players:
            players[target_id].can_speak = False
            players[target_id].can_vote = False
            log.append(f"[SECUESTRADOR] Secuestró a {players[target_id].name}.")

    # 6. INFO ABILITIES (Periodista, Informante, Contador, Fotógrafo)
    _resolve_info_abilities(room, log)

    # 7. SUPEROSK – execute attempt
    if "superosk" in actions:
        target_id = actions["superosk"].get("target")
        if target_id and target_id in players:
            target = players[target_id]
            if target.role and target.role.is_leader and not target.role.is_shadow:
                if not target.is_protected:
                    target.status = "dead"
                    log.append(f"[SUPEROSK] ¡Intentó matar al líder! {target.name} ha muerto.")
                else:
                    log.append(f"[SUPEROSK] Intentó matar al líder, pero estaba protegido.")
            else:
                log.append(f"[SUPEROSK] El objetivo no era el Carmesí. El intento falla.")

    # 8. EL CARMESÍ – kill
    _resolve_kill(room, log)

    return log


def _resolve_info_abilities(room: "GameRoom", log: List[str]):
    """Resolve information-gathering abilities."""
    actions = room.night_actions
    players = room.players

    # Fotógrafo – investigate pair (same team check)
    if "fotografo" in actions:
        a_id = actions["fotografo"].get("target_a")
        b_id = actions["fotografo"].get("target_b")
        if a_id and b_id and a_id in players and b_id in players:
            a, b = players[a_id], players[b_id]
            same_team = (a.role.team == b.role.team)
            actions["fotografo"]["result"] = same_team
            log.append(f"[FOTÓGRAFO] Fotografió a {a.name} y {b.name}.")

    # Contador – evil count
    if "contador" in actions:
        evil_count = sum(
            1 for p in players.values()
            if p.role and p.role.team == "malos" and p.status == "vivo"
        )
        actions["contador"]["result"] = evil_count
        log.append(f"[CONTADOR] Contó a los malos.")

    # Periodista – first night: 3 suspects, 1 is evil
    if "periodista" in actions and room.round_number == 1:
        evils = [p.id for p in players.values() if p.role and p.role.team.value == "malos" and p.status == "vivo"]
        goods = [p.id for p in players.values() if p.role and p.role.team.value == "buenos" and p.status == "vivo"]
        suspects = []
        if evils:
            suspects.append(random.choice(evils))
        remaining_goods = [g for g in goods if g not in suspects]
        suspects += random.sample(remaining_goods, min(2, len(remaining_goods)))
        random.shuffle(suspects)
        actions["periodista"]["result"] = suspects
        log.append("[PERIODISTA] Recibió sus tres sospechosos.")

    # Informante – first night: count evils within 2 seats
    if "informante" in actions and room.round_number == 1:
        player_list = list(players.values())
        informante_player = next((p for p in player_list if p.role and p.role.id == "informante"), None)
        if informante_player:
            idx = player_list.index(informante_player)
            n = len(player_list)
            neighbors = [
                player_list[(idx - 2) % n],
                player_list[(idx - 1) % n],
                player_list[(idx + 1) % n],
                player_list[(idx + 2) % n],
            ]
            evil_neighbors = sum(1 for p in neighbors if p.role and p.role.team.value == "malos")
            actions["informante"]["result"] = evil_neighbors
            log.append("[INFORMANTE] Analizó a sus vecinos.")


def _resolve_kill(room: "GameRoom", log: List[str]):
    """Resolve El Carmesí's kill, considering protections."""
    from backend.models import PlayerStatus
    actions = room.night_actions
    players = room.players

    kill_targets = []

    # Normal kill
    if "carmesi" in actions:
        target_id = actions["carmesi"].get("target")
        if target_id:
            kill_targets.append(target_id)

    # Double kill from Judge curse
    if room.pending_double_kill and "carmesi" in actions:
        extra_id = actions["carmesi"].get("extra_target")
        if extra_id:
            kill_targets.append(extra_id)
        room.pending_double_kill = False

    for target_id in kill_targets:
        if target_id not in players:
            continue
        target = players[target_id]
        if target.is_protected:
            log.append(f"[CARMESÍ] Intentó matar a {target.name}, pero estaba protegido.")
            continue
        if target.role and target.role.id == "fantasma" and target.status == PlayerStatus.ZOMBIE:
            log.append(f"[CARMESÍ] No puede matar al Fantasma (es zombie invulnerable).")
            continue
        # Kill
        target.status = PlayerStatus.ZOMBIE  # Becomes zombie first
        log.append(f"[CARMESÍ] Mató a {target.name}.")

        # Viuda Roja revenge
        if target.role and target.role.has_revenge_death and target.role.id == "viuda":
            log.append(f"[VIUDA ROJA] ¡La Viuda Roja cayó! Puede marcar a alguien para que no vote.")
            actions["viuda_revenge"] = {"active": True, "killer_target": target_id}


def resolve_vote_death(room: "GameRoom", eliminated_id: str) -> List[str]:
    """Handle special effects when a player is eliminated by vote."""
    from backend.models import PlayerStatus, Team
    log = []
    players = room.players
    if eliminated_id not in players:
        return log

    player = players[eliminated_id]
    if not player.role:
        return log

    # El Carmesí dies → good team wins
    if player.role.is_leader and not room.shadow_active:
        room.winner = Team.GOOD
        log.append("¡El Carmesí ha sido eliminado! Los buenos ganan.")
        return log

    # La Sombra Suprema takes over if active
    if player.role.is_leader and room.shadow_active:
        log.append("El Carmesí cayó... pero La Sombra Suprema toma el control.")
        shadow = next((p for p in players.values() if p.role and p.role.is_shadow), None)
        if shadow:
            shadow.role = player.role  # Shadow now acts as Carmesí
            room.shadow_active = True

    # Juez curse
    if player.role.has_judge_curse and player.role.id == "juez":
        room.pending_double_kill = True
        log.append("[JUEZ] ¡El Juez fue eliminado! Esta noche el Carmesí mata dos veces.")

    # Fantasma turns evil zombie
    if player.role.id == "fantasma":
        player.status = PlayerStatus.ZOMBIE
        player.role.team = Team.EVIL
        player.can_vote = True  # Zombie vote (counts double for evil)
        log.append("[FANTASMA] El Fantasma vuelve como zombie maligno con voto doble.")
        return log  # Don't fully kill

    # Standard elimination
    player.status = PlayerStatus.ZOMBIE
    log.append(f"{player.name} fue eliminado por votación.")

    return log


def check_victory(room: "GameRoom") -> None:
    """Check if victory conditions are met and set room.winner."""
    from backend.models import PlayerStatus, Team
    players = room.players

    alive = [p for p in players.values() if p.status == PlayerStatus.ALIVE]
    evil_alive = [p for p in alive if p.role and p.role.team == Team.EVIL]
    good_alive = [p for p in alive if p.role and p.role.team == Team.GOOD]

    # Evils win if they equal or outnumber the goods
    if len(evil_alive) >= len(good_alive) and len(evil_alive) > 0:
        room.winner = Team.EVIL

    # Goods win if there are no evils left
    if len(evil_alive) == 0:
        room.winner = Team.GOOD
