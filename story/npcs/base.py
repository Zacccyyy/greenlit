from dataclasses import dataclass, field


@dataclass
class KnowledgeTier:
    """Unlocked when condition(state, trust, is_plant) returns True."""
    condition: object   # callable(state, trust, is_plant) -> bool
    knowledge: str


@dataclass
class NPCDefinition:
    npc_id:            str
    name:              str
    role:              str
    personality:       str
    base_knowledge:    str
    knowledge_tiers:   list = field(default_factory=list)
    plant_knowledge:   str  = ""
    keyword_responses: dict = field(default_factory=dict)  # keyword -> scripted line
    trigger_flags:     dict = field(default_factory=dict)  # keyword -> flag_name
    waiting_line:      str  = ""                           # shown when conversation opens, player types first
    plant_thoughts:    list = field(default_factory=list)  # surface thoughts visible when symbiote_absorbed
