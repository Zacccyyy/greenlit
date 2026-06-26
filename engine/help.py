from engine.display import typewrite, blank, separator, C


def show_scene_help(scene: str, state):
    separator('═')
    typewrite("  HELP — what you can do here:", color=C.CYAN, speed='instant')
    blank()

    builders = {
        "awakening":    _help_awakening,
        "corridor":     _help_corridor,
        "lab_wing":     _help_lab_wing,
        "greenhouse":   _help_greenhouse,
        "control_room": _help_control_room,
    }
    fn = builders.get(scene)
    if fn:
        fn(state)
    else:
        typewrite("  Explore your surroundings. Look at things. Talk to people.", color=C.DGRAY, speed='instant')

    blank()
    typewrite("  Type anything naturally — the game understands most plain English.",
              color=C.DGRAY, speed='instant')
    separator('═')
    blank()


def show_npc_help(npc):
    separator('─')
    typewrite(f"  Talking to {npc.name} — topics you can ask about:", color=C.CYAN, speed='instant')
    blank()
    topics = sorted(npc.keyword_responses.keys(), key=len, reverse=True)
    seen = set()
    for kw in topics:
        base = kw.lower()
        if base not in seen:
            seen.add(base)
            typewrite(f"  · {kw}", color=C.DGRAY, speed='instant')
    blank()
    typewrite("  Type 'leave', 'bye', or 'done' to end the conversation.", color=C.DGRAY, speed='instant')
    separator('─')
    blank()


# ── per-scene help ─────────────────────────────────────────────────────────────

def _help_awakening(state):
    if not state.has_item("lab coat"):
        typewrite("  examine yourself        — look at your own body", color=C.WHITE, speed='instant')
        typewrite("  examine the shelves     — search the industrial shelving", color=C.WHITE, speed='instant')
    typewrite("  look in the mirror      — examine your reflection", color=C.WHITE, speed='instant')
    typewrite("  look at the 77          — the number scratched in the floor", color=C.WHITE, speed='instant')
    if state.has_item("lab coat"):
        typewrite("  check inventory        — see what you're carrying", color=C.WHITE, speed='instant')
        typewrite("  go / leave / open door — step out into the corridor", color=C.WHITE, speed='instant')


def _help_corridor(state):
    typewrite("  approach the figure     — walk toward the person at the far end", color=C.WHITE, speed='instant')
    if not state.get_flag("knows_quarantine_sign"):
        typewrite("  examine the wall        — read the notice taped to the wall", color=C.WHITE, speed='instant')
    if not state.get_flag("flashlight_found"):
        typewrite("  search the alcove       — look in the shadowed side passage", color=C.WHITE, speed='instant')
    if state.get_flag("blood_trail_started"):
        typewrite("  follow the blood trail  — trace it east toward the lab wing", color=C.WHITE, speed='instant')
    typewrite("  check inventory        — see what you're carrying", color=C.WHITE, speed='instant')


def _help_lab_wing(state):
    typewrite("  enter the green room    — go into the lab with the glowing light", color=C.WHITE, speed='instant')
    if not state.get_flag("lab_journals_read"):
        typewrite("  read the journals       — examine the lab notebooks on the bench", color=C.WHITE, speed='instant')
    if state.get_flag("marcus_appeared") and not state.get_flag("marcus_gone"):
        typewrite("  talk to Marcus          — speak to the security officer", color=C.WHITE, speed='instant')
    if state.get_flag("jin_sound_heard") and not state.get_flag("jin_fled"):
        typewrite("  search the storage room — something moved in there", color=C.WHITE, speed='instant')
    if state.get_flag("knows_experiment"):
        typewrite("  go to the greenhouse    — Greenhouse B is east", color=C.WHITE, speed='instant')
    typewrite("  check inventory        — see what you're carrying", color=C.WHITE, speed='instant')


def _help_greenhouse(state):
    typewrite("  move deeper             — approach the central stalk", color=C.WHITE, speed='instant')
    if not state.get_flag("plant_spoke_truth"):
        typewrite("  speak to it             — address the plant directly", color=C.WHITE, speed='instant')
    if not state.get_flag("has_auth_document"):
        typewrite("  examine the roots       — look at the root cluster near the base", color=C.WHITE, speed='instant')
    typewrite("  go to the control room  — Dr. Voss is there", color=C.WHITE, speed='instant')
    typewrite("  leave                   — turn back toward the exit", color=C.WHITE, speed='instant')


def _help_control_room(state):
    typewrite("  talk to Dr. Voss        — she is at the main console", color=C.WHITE, speed='instant')
    if state.get_flag("knows_greenlit") and not state.get_flag("voss_confronted"):
        typewrite("  confront Voss           — you found the authorization form — your name is on it",
                  color=C.YELLOW, speed='instant')
    typewrite("  emergency broadcast     — transmit all logs and data to the outside world",
              color=C.WHITE, speed='instant')
    typewrite("  containment lockdown    — seal the greenhouse permanently", color=C.WHITE, speed='instant')
    typewrite("  vent purge              — flood all corridors with fire suppressant",
              color=C.WHITE, speed='instant')
    typewrite("  core destruct           — arm the station self-destruct (5-minute timer)",
              color=C.DRED, speed='instant')
    if state.has_item("keycard LEVEL 4"):
        typewrite("  examine the panel       — restricted console on the side wall (Level 4)",
                  color=C.DGRAY, speed='instant')
    typewrite("  check inventory        — see what you're carrying", color=C.WHITE, speed='instant')
