"""
roles.py - All role definitions for El Laboratorio de OSK
Each role is defined once here; the game engine references them by ID.
Adding a new role = add one Role() entry here + handle its ability in abilities.py
"""

from backend.models import Role, Team

# ─── VILLAINS ──────────────────────────────────────────────────────────────────

EL_CARMESI = Role(
    id="carmesi",
    name="El Carmesí",
    team=Team.EVIL,
    description="Científico brillante que se auto-experimentó hasta perder la cordura.",
    ability_description="Cada noche mata a un jugador. Coordina a sus esbirros. Conoce 2 roles buenos que no están en juego.",
    is_leader=True,
    can_kill=True,
    night_actor=True,
    ability_uses=-1,
)

EL_NEUTRALIZADOR = Role(
    id="neutralizador",
    name="El Neutralizador",
    team=Team.EVIL,
    description="Amigo y colega del Carmesí, atrapado entre la amistad y la locura.",
    ability_description="Anula todas las habilidades de un jugador y le da información falsa.",
    can_neutralize=True,
    night_actor=True,
    ability_uses=-1,
)

EL_SECUESTRADOR = Role(
    id="secuestrador",
    name="El Secuestrador",
    team=Team.EVIL,
    description="Mafioso contratado para silenciar testigos.",
    ability_description="Su objetivo no puede hablar ni votar al día siguiente.",
    can_silence=True,
    night_actor=True,
    ability_uses=-1,
)

EL_DIRECTOR = Role(
    id="director",
    name="El Director del Laboratorio",
    team=Team.EVIL,
    description="Ambicioso y fanático de los experimentos.",
    ability_description="Puede consultar el cuadro del moderador y ver quién es quién.",
    can_see_roles=True,
    night_actor=True,
    ability_uses=-1,
)

LA_SOMBRA_SUPREMA = Role(
    id="sombra",
    name="La Sombra Suprema",
    team=Team.EVIL,
    description="Manifestación oscura creada como reemplazo del Carmesí.",
    ability_description="Si el Villano muere, asume su rol y habilidades.",
    is_shadow=True,
    night_actor=False,
    ability_uses=0,
)

# ─── CIVILIANS ─────────────────────────────────────────────────────────────────

PERIODISTA = Role(
    id="periodista",
    name="Periodista",
    team=Team.GOOD,
    description="Reportero que investiga el laboratorio.",
    ability_description="En la primera noche recibe tres sospechosos (uno es malo).",
    has_one_shot_info=True,
    night_actor=True,
    ability_uses=1,
)

FOTOGRAFO = Role(
    id="fotografo",
    name="Fotógrafo del Diario",
    team=Team.GOOD,
    description="Arriesga su vida para captar pruebas gráficas.",
    ability_description="Una vez descubre si dos jugadores son del mismo equipo.",
    can_investigate_pair=True,
    night_actor=True,
    ability_uses=1,
)

CONTADOR = Role(
    id="contador",
    name="Contador",
    team=Team.GOOD,
    description="Encargado de balances, arrepentido de su rol en los experimentos.",
    ability_description="Una vez puede preguntar cuántos malos siguen vivos.",
    has_evil_count=True,
    night_actor=True,
    ability_uses=1,
)

FANATICO = Role(
    id="fanatico",
    name="Fanático",
    team=Team.GOOD,
    description="Ciudadano obsesionado con el laboratorio.",
    ability_description="Ninguna habilidad especial. Solo vota y debate.",
    night_actor=False,
    ability_uses=0,
)

POLICIA = Role(
    id="policia",
    name="Policía",
    team=Team.GOOD,
    description="Oficial encubierto que organiza interrogatorios clandestinos.",
    ability_description="Una vez organiza un interrogatorio público donde todos deben declarar un rol.",
    has_interrogation=True,
    night_actor=False,
    ability_uses=1,
)

LA_VIUDA_ROJA = Role(
    id="viuda",
    name="La Viuda Roja",
    team=Team.GOOD,
    description="Perdió a su esposo en un experimento fallido; busca venganza.",
    ability_description="Si muere en manos del Villano, puede dejar malherido a alguien que no podrá votar.",
    has_revenge_death=True,
    night_actor=False,
    ability_uses=0,
)

EL_JUEZ = Role(
    id="juez",
    name="El Juez",
    team=Team.GOOD,
    description="Investiga la muerte del ex secretario.",
    ability_description="Si muere por votación, esa noche el Villano provoca dos muertes.",
    has_judge_curse=True,
    night_actor=False,
    ability_uses=0,
)

# ─── LABORATORY STAFF ──────────────────────────────────────────────────────────

INFORMANTE = Role(
    id="informante",
    name="Informante",
    team=Team.GOOD,
    description="Secretario infiltrado para exponer al laboratorio.",
    ability_description="En la primera noche descubre cuántos malos tiene a dos lugares a cada lado.",
    has_one_shot_info=True,
    night_actor=True,
    ability_uses=1,
)

GUARDIAN = Role(
    id="guardian",
    name="Guardián del Archivo",
    team=Team.GOOD,
    description="Ex bibliotecario que custodia los secretos del laboratorio.",
    ability_description="Una vez puede preguntar si un rol está en juego (vivo o muerto).",
    has_role_query=True,
    night_actor=False,
    ability_uses=1,
)

FANTASMA = Role(
    id="fantasma",
    name="Fantasma del Laboratorio",
    team=Team.GOOD,
    description="El ex secretario muerto en los experimentos, ahora atrapado como espíritu.",
    ability_description="Si muere por votación, se vuelve malo con voto doble oculto y no puede morir por el Villano.",
    has_revenge_death=True,
    night_actor=False,
    ability_uses=0,
)

# ─── SUPERHUMANS ───────────────────────────────────────────────────────────────

MEDIUM = Role(
    id="medium",
    name="Médium",
    team=Team.GOOD,
    description="Escapó del laboratorio, marcada por la muerte.",
    ability_description="Protege a un jugador cada noche. Una vez puede ver la carta de un jugador muerto.",
    can_protect=True,
    night_actor=True,
    ability_uses=-1,
)

TELEPATA = Role(
    id="telepata",
    name="Telépata",
    team=Team.GOOD,
    description="Alterado por experimentos cerebrales, captó conexiones invisibles.",
    ability_description="Descubre si entre dos jugadores hay algún malo (sin saber quién).",
    can_investigate_pair=True,
    night_actor=True,
    ability_uses=-1,
)

SUPEROSK = Role(
    id="superosk",
    name="Superosk",
    team=Team.GOOD,
    description="Primera víctima del experimento que creó al Carmesí; juró vengarse.",
    ability_description="Una sola vez puede intentar matar al Villano Supremo. Si está protegido, no muere.",
    can_execute=True,
    night_actor=True,
    ability_uses=1,
)

# ─── ROLE REGISTRY ─────────────────────────────────────────────────────────────
# All available roles, ordered by priority (for night resolution)

ALL_ROLES = [
    EL_CARMESI, EL_NEUTRALIZADOR, EL_SECUESTRADOR, EL_DIRECTOR, LA_SOMBRA_SUPREMA,
    PERIODISTA, FOTOGRAFO, CONTADOR, FANATICO, POLICIA,
    LA_VIUDA_ROJA, EL_JUEZ, INFORMANTE, GUARDIAN, FANTASMA,
    MEDIUM, TELEPATA, SUPEROSK,
]

ROLE_MAP: dict[str, Role] = {r.id: r for r in ALL_ROLES}

# Recommended role sets by player count
ROLE_SETS = {
    6:  ["carmesi", "neutralizador", "sombra", 
         "periodista", "fanatico", "medium"],
    7:  ["carmesi", "neutralizador", "sombra", 
         "periodista", "fotografo", "fanatico", "medium"],
    8:  ["carmesi", "neutralizador", "secuestrador", "sombra", 
         "periodista", "fotografo", "fanatico", "medium"],
    9:  ["carmesi", "neutralizador", "secuestrador", "sombra", 
         "periodista", "fotografo", "contador", "fanatico", "medium"],
    10: ["carmesi", "neutralizador", "secuestrador", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "medium", "superosk"],
    11: ["carmesi", "neutralizador", "secuestrador", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "medium", "superosk"],
    12: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "medium", "superosk"],
    13: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "medium", "superosk"],
    14: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "guardian", "medium", "superosk"],
    15: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "guardian", "viuda", "medium", "superosk"],
    16: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "guardian", "viuda", "juez", "medium", "superosk"],
    17: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "guardian", "viuda", "juez", "medium", "telepata", "superosk"],
    18: ["carmesi", "neutralizador", "secuestrador", "director", "sombra",
         "periodista", "fotografo", "contador", "fanatico", "policia", "informante", "guardian", "viuda", "juez", "fantasma", "medium", "telepata", "superosk"],
}
