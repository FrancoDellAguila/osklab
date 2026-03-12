# ⚗️ El Laboratorio de OSK — Webapp Multijugador

Juego social de deducción estilo Mafia/Werewolf para 10-18 jugadores.

## Instalación

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Iniciar servidor
python run.py
```

El servidor queda disponible en: **http://localhost:8000**

Todos los jugadores de la misma red local pueden conectarse usando la IP de tu máquina: `http://TU_IP:8000`

---

## Arquitectura

```
laboratorio_osk/
├── run.py                     ← Entrypoint (python run.py)
├── requirements.txt
├── osk/
│   ├── backend/
│   │   ├── main.py            ← FastAPI + WebSocket server
│   │   ├── game_engine.py     ← Motor del juego (lógica central)
│   │   ├── models.py          ← Dataclasses: Player, Role, GameRoom
│   │   └── roles.py           ← Definición de todos los roles
│   ├── game_logic/
│   │   ├── abilities.py       ← Resolución de habilidades nocturnas
│   │   ├── voting.py          ← Lógica de votación
│   │   └── phases.py          ← Transiciones de fase
│   └── frontend/
│       ├── index.html         ← Landing (crear/unirse)
│       ├── lobby.html         ← Sala de espera
│       ├── game.html          ← Partida en curso
│       └── style.css          ← Diseño completo
```

---

## Flujo de partida

1. Un jugador crea sala → obtiene código de 5 letras
2. Resto de jugadores se unen con el código
3. Admin inicia cuando hay ≥10 jugadores
4. Roles asignados aleatoriamente (nadie más los ve)
5. **Noche** → roles con poderes actúan en secreto
6. **Día** → debate público en chat
7. **Votación** → se elimina al jugador con más votos
8. Se repite hasta que ganen los buenos (eliminando al Carmesí) o los malos (igualando/superando en número)

---

## Añadir un nuevo rol

1. Agregar `Role(...)` en `osk/backend/roles.py`
2. Añadirlo al `ROLE_MAP` y a los `ROLE_SETS` apropiados
3. Si tiene habilidad nocturna, añadir su resolución en `osk/game_logic/abilities.py`
4. Si tiene habilidad diurna especial, añadirla en `game_engine.py` y en el frontend

