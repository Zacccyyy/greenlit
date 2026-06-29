class GameState:
    def __init__(self, player_name: str):
        self.player_name = player_name

        self.hp      = 100
        self.max_hp  = 100
        self.sanity  = 100
        self.max_san = 100

        # -1.0 ruthless → +1.0 selfless
        self.moral = 0.0

        # item_name -> {"desc": str, "uses": int|None}
        self.inventory: dict = {}

        # story flags
        self.flags: dict = {}

        # npc_id -> {"trust": 0-3, "alive": bool, "plant": bool, "dead_known": bool}
        self.npcs: dict = {
            "yuna_park":            {"trust": 0, "alive": True,  "plant": True,  "dead_known": False},
            "marcus_webb":          {"trust": 0, "alive": False, "plant": False, "dead_known": False},
            "dr_voss":              {"trust": 0, "alive": True,  "plant": True,  "dead_known": False},
            "jin":                  {"trust": 0, "alive": True,  "plant": False, "dead_known": False},
            "dr_reyes":             {"trust": 0, "alive": True,  "plant": True,  "dead_known": False},
            "dr_moran":             {"trust": 0, "alive": True,  "plant": True,  "dead_known": False},
            "specimen_k_basement":  {"trust": 0, "alive": True,  "plant": True,  "dead_known": False},
        }

        # per-NPC conversation history for AI
        self.conversations: dict = {}

        # notes already written to desktop
        self.notes_sent: set = set()

        self.location = "awakening"

        # Integration level for tracked NPCs (0-5)
        self.integration_levels: dict = {
            "yuna_park":   2,
            "dr_voss":     4,
            "dr_reyes":    4,
            "dr_moran":    5,
            "marcus_webb": 0,
        }

        # Phase 2 subject encounter tracking
        self.phase2_encounters: dict = {
            "medical_subject": {"met": False, "mercy": False, "killed_quick": False},
            "okafor":          {"met": False, "mercy": False, "killed_quick": False},
            "arlen":           {"met": False, "mercy": False, "killed_quick": False},
        }

    # ── health ──────────────────────────────────────────────────────────────

    def damage(self, n: int):
        self.hp = max(0, self.hp - n)

    def heal(self, n: int):
        self.hp = min(self.max_hp, self.hp + n)

    def shock(self, n: int):
        self.sanity = max(0, self.sanity - n)
        try:
            from audio import audio as _audio
            _audio.update_heartbeat(self.sanity)
            if n >= 10:
                _audio.play_impact(volume=0.45)
        except Exception:
            pass

    def stabilize(self, n: int):
        self.sanity = min(self.max_san, self.sanity + n)

    def is_alive(self) -> bool:
        return self.hp > 0

    @property
    def sanity_crisis(self) -> bool:
        """Sanity at zero — plant hijacks input instead of killing the player."""
        return self.sanity <= 0

    # ── moral ────────────────────────────────────────────────────────────────

    def shift_moral(self, delta: float):
        self.moral = max(-1.0, min(1.0, self.moral + delta))

    # ── inventory ────────────────────────────────────────────────────────────

    def add_item(self, name: str, desc: str, uses: int = None):
        self.inventory[name] = {"desc": desc, "uses": uses}

    def remove_item(self, name: str) -> bool:
        return self.inventory.pop(name, None) is not None

    def has_item(self, name: str) -> bool:
        return name in self.inventory

    def use_item(self, name: str) -> bool:
        """Decrement uses. Remove if exhausted. Returns False if not found."""
        if name not in self.inventory:
            return False
        item = self.inventory[name]
        if item["uses"] is not None:
            item["uses"] -= 1
            if item["uses"] <= 0:
                del self.inventory[name]
        return True

    # ── flags ────────────────────────────────────────────────────────────────

    def flag(self, name: str, value=True):
        self.flags[name] = value

    def get_flag(self, name: str, default=False):
        return self.flags.get(name, default)

    # ── npcs ─────────────────────────────────────────────────────────────────

    def gain_trust(self, npc_id: str, delta: int = 1):
        if npc_id in self.npcs:
            self.npcs[npc_id]["trust"] = min(3, self.npcs[npc_id]["trust"] + delta)

    def trust(self, npc_id: str) -> int:
        return self.npcs.get(npc_id, {}).get("trust", 0)

    def is_plant(self, npc_id: str) -> bool:
        return self.npcs.get(npc_id, {}).get("plant", False)

    # ── integration ──────────────────────────────────────────────────────────

    def integration_level(self, npc_id: str) -> int:
        return self.integration_levels.get(npc_id, 0)

    def set_integration_level(self, npc_id: str, level: int):
        self.integration_levels[npc_id] = max(0, min(5, level))

    # ── endings ──────────────────────────────────────────────────────────────

    def ending_type(self) -> str:
        if (self.get_flag("broadcast_done") and
                self.get_flag("yuna_symbiote_freed") and
                self.get_flag("k_communication_known") and
                self.get_flag("symbiote_absorbed") and
                self.trust("yuna_park") >= 3 and
                self.moral >= 0.4):
            return "first_word"
        if self.get_flag("broadcast_done"):
            return "truth"
        if self.get_flag("sacrificed"):
            return "sacrifice"
        if self.get_flag("consumed"):
            return "become"
        if self.get_flag("escaped"):
            return "escape"
        return "death"
