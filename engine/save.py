import json
from pathlib import Path
from engine.state import GameState

SAVE_DIR = Path.home() / ".greenlit"
SAVE_FILE = SAVE_DIR / "save.json"

# Ghost lines shown as a memory fragment when continuing a saved game
_SCENE_GHOSTS = {
    "corridor":     "The blood on the floor is old. It leads toward the east wing.",
    "lab_wing":     "The smell hits you first. Soil. Copper. Something sweet underneath.",
    "greenhouse":   "The plant fills the room. It is not contained.",
    "control_room": "Four systems are still functional.",
}


def save_game(state: GameState, scene_name: str):
    """Serialize game state to disk. Silent on failure."""
    try:
        SAVE_DIR.mkdir(exist_ok=True)
        data = {
            "scene": scene_name,
            "player_name": state.player_name,
            "hp": state.hp,
            "max_hp": state.max_hp,
            "sanity": state.sanity,
            "max_san": state.max_san,
            "moral": state.moral,
            "inventory": state.inventory,
            "flags": state.flags,
            "npcs": state.npcs,
            "conversations": state.conversations,
            "notes_sent": list(state.notes_sent),
            "location": state.location,
            "reload_count": state.flags.get("reload_count", 0),
        }
        # If the plant has been encountered, it leaves a mark in the save file.
        # Players who open the JSON will find it. It is never explained.
        if state.flags.get("met_plant"):
            data["plant_was_here"] = True
            data["_"] = "still growing."
        SAVE_FILE.write_text(json.dumps(data, indent=2))
    except Exception:
        pass


def load_game() -> tuple:
    """
    Load save from disk.
    Returns (GameState, scene_name, ghost_line) or (None, None, None).
    """
    if not SAVE_FILE.exists():
        return None, None, None
    try:
        data = json.loads(SAVE_FILE.read_text())
        state = GameState(player_name=data["player_name"])
        state.hp = data["hp"]
        state.max_hp = data["max_hp"]
        state.sanity = data["sanity"]
        state.max_san = data["max_san"]
        state.moral = data["moral"]
        state.inventory = data["inventory"]
        state.flags = data["flags"]
        state.npcs = data["npcs"]
        state.conversations = data["conversations"]
        state.notes_sent = set(data["notes_sent"])
        state.location = data["location"]
        # Increment reload count and write it back immediately so the save
        # reflects the true number of times this run has been continued.
        reload_count = data.get("reload_count", 0) + 1
        state.flags["reload_count"] = reload_count
        try:
            data["reload_count"] = reload_count
            SAVE_FILE.write_text(json.dumps(data, indent=2))
        except Exception:
            pass
        ghost = _SCENE_GHOSTS.get(data["scene"], "")
        return state, data["scene"], ghost
    except Exception:
        return None, None, None


def delete_save():
    try:
        SAVE_FILE.unlink(missing_ok=True)
    except Exception:
        pass


def has_save() -> bool:
    return SAVE_FILE.exists()


def peek_reload_count() -> int:
    """Read reload_count from the save file without loading or mutating state."""
    try:
        if not SAVE_FILE.exists():
            return 0
        return json.loads(SAVE_FILE.read_text()).get("reload_count", 0)
    except Exception:
        return 0
