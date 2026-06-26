from __future__ import annotations
from ai.npc import get_client
from engine.display import C, blank, typewrite


def narrator_improvise(action: str, scene: str, state):
    """
    AI-powered fallback for unrecognized player actions.

    Acknowledges the player's action in-universe (something always happens),
    then redirects attention toward interactions that actually exist in the scene.
    Falls back to dead_end() if no API key is configured.
    """
    from engine.parser import dead_end

    client = get_client()
    if client is None:
        dead_end()
        return

    scene_desc, available = _build_context(scene, state)

    if state.moral >= 0.3:
        moral_note = (
            "\nTONE ADJUSTMENT: The narrator's voice is slightly warmer than usual — "
            "more observational, less dissociated. The player has been making harder, kinder choices."
        )
    elif state.moral <= -0.3:
        moral_note = (
            "\nTONE ADJUSTMENT: The narrator's voice is colder than usual — clinical, slightly "
            "dissociated. Describe actions with the precision of a report, not the warmth of a witness."
        )
    else:
        moral_note = ""

    system = (
        f"You are the narrator of a horror text adventure game. "
        f"The player character is {state.player_name}, who woke up inside Meridian Research Station "
        f"with no memory of who they are or what happened here.\n"
        "\n"
        "The player has typed an action that isn't a core story interaction. Your task:\n"
        "1. In 1-2 sentences, describe what happens when they attempt this action. "
        "Something must happen — even if it's small, sensory, or unsettling. "
        "NEVER say 'you can't do that' or 'that doesn't work here.'\n"
        "2. In 1 final sentence, naturally draw their attention toward something real "
        "they can discover or interact with in this scene. Don't list options — "
        "make it feel like the environment is pulling their focus.\n"
        "\n"
        "TONE: Cold. Precise. Unsettling. Short sentences. Second person ('You reach...', 'The station...').\n"
        "NEVER: Mention game mechanics, commands, keywords, menus, or that this is a game.\n"
        "NEVER: Reveal information the player hasn't discovered yet.\n"
        "LENGTH: 2-3 sentences total. Shorter is usually better.\n"
        f"{moral_note}\n"
        "\n"
        f"CURRENT SCENE:\n{scene_desc}\n"
        "\n"
        f"WHAT THE PLAYER CAN ACTUALLY DISCOVER OR DO RIGHT NOW:\n{available}"
    )

    blank()
    try:
        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=120,
            system=system,
            messages=[{"role": "user", "content": f"Player typed: {action}"}],
        )
        full = response.content[0].text
    except Exception:
        dead_end()
        return

    for line in full.split('\n'):
        line = line.strip()
        if line:
            typewrite(f"  {line}", color=C.DGRAY, speed='slow')
    blank()


# ── scene context builders ────────────────────────────────────────────────────

def _build_context(scene: str, state) -> tuple:
    builders = {
        "awakening":    _ctx_awakening,
        "corridor":     _ctx_corridor,
        "lab_wing":     _ctx_lab_wing,
        "greenhouse":   _ctx_greenhouse,
        "control_room": _ctx_control_room,
        "medical_bay":  _ctx_medical_bay,
        "archive":      _ctx_archive,
        "voss_lab":     _ctx_voss_lab,
        "basement":     _ctx_basement,
    }
    fn = builders.get(scene)
    if fn:
        return fn(state)
    return (
        "Meridian Research Station. Something has gone very wrong here.",
        "- Explore the surroundings."
    )


def _ctx_awakening(state) -> tuple:
    desc = (
        "A small concrete room. Emergency lighting — one bulb flickering, casting everything red. "
        "The number '77' is scratched into the floor near where the player was lying. "
        "Industrial shelving lines one wall. A mirror is mounted on another. A door at the far end."
    )
    avail = []
    if not state.has_item("lab coat"):
        avail.append("The shelves — a lab coat and something else are on them, possibly more behind them.")
        if state.get_flag("bandage_removed"):
            avail.append("The player's own body — there is a surgical scar on the left forearm.")
        else:
            avail.append("The player's own body — there is a bloodied bandage wrapped around the left forearm.")
    else:
        avail.append("The shelves have already been searched. A lab coat was found.")
    if not state.get_flag("mirror_memory"):
        avail.append("The mirror on the wall — it hasn't been examined closely yet.")
    if state.has_item("lab coat"):
        avail.append("The door at the far end of the room — it might open now.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_corridor(state) -> tuple:
    desc = (
        "A long station corridor. Emergency lighting pulses red-white. "
        "Old dried blood on the floor leads toward the east wing. "
        "At the far end: a figure, completely still, facing this direction."
    )
    avail = []
    avail.append("The figure at the far end of the corridor — standing perfectly still.")
    if not state.get_flag("knows_quarantine_sign"):
        avail.append("A laminated notice taped to the wall nearby — something is written on it.")
    else:
        avail.append("The quarantine notice has been read.")
    if not state.get_flag("flashlight_found"):
        avail.append("An alcove half in shadow off the main corridor — something may be inside.")
    if state.get_flag("blood_trail_started"):
        avail.append("The blood trail continues east toward the lab wing.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_lab_wing(state) -> tuple:
    found_journals = state.get_flag("lab_journals_read")
    desc = (
        "The lab wing east corridor. Smell of soil, copper, something sweet underneath that doesn't belong. "
        "Dark labs behind glass panes. One door is ajar — green light spills from the gap. "
        "The air feels wrong."
    )
    avail = []
    avail.append("The lab with the green glow — its door is open.")
    if not found_journals:
        avail.append(
            "Journals stacked on a lab bench — most look standard, but one has been stripped of its cover."
        )
    else:
        avail.append("The journals have been read. What's in them cannot be unread.")
    if state.get_flag("marcus_appeared") and not (
            state.get_flag("marcus_dead") or state.get_flag("marcus_spared")
            or state.get_flag("marcus_fled_from")):
        avail.append("A security officer — Marcus Webb — is somewhere nearby in the lab wing.")
    if state.get_flag("jin_sound_heard"):
        avail.append("Something moved in a storage room across the hall. Someone may be hiding inside.")
    if state.get_flag("knows_experiment"):
        avail.append("Greenhouse B is east. The player now understands what is in there.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_greenhouse(state) -> tuple:
    desc = (
        "Greenhouse B. The plant fills the room entirely — roots thread the floor, ceiling, and walls, "
        "some of them moving. A central stalk stands three metres tall where the original planter was. "
        "The plant has already spoken the player's name. The air is warm and wrong."
    )
    avail = []
    avail.append("The central stalk — moving closer reveals more of what the plant has become.")
    if not state.get_flag("plant_spoke_truth"):
        avail.append("The plant responded once. It might respond again if spoken to directly.")
    if not state.get_flag("has_auth_document"):
        avail.append(
            "The root cluster near the base of the central stalk — something is embedded in the root structure."
        )
    else:
        avail.append("The authorization document has already been found in the roots.")
    avail.append("The control room is accessible — Dr. Voss is there.")
    avail.append("The exit door is visible behind the player.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_control_room(state) -> tuple:
    desc = (
        "The station control room. Emergency power only — half the screens are dark and silent. "
        "Four terminal systems are still active: Emergency Broadcast, Containment Lockdown, "
        "Vent Purge, and Core Self-Destruct. "
        "Dr. Elara Voss is seated at the main console. She has been waiting."
    )
    avail = []
    avail.append("Dr. Voss at the main console — she knows more than she has said.")
    if state.get_flag("knows_greenlit") and not state.get_flag("voss_confronted"):
        avail.append(
            "The player knows their name is on the authorization form — "
            "Voss has not yet been confronted with this."
        )
    avail.append("Emergency Broadcast terminal — would transmit all station logs and data to the outside world.")
    avail.append("Containment Lockdown terminal — would seal all greenhouse access points permanently.")
    avail.append("Vent Purge terminal — would flood every corridor with fire suppressant. Lethal to anyone inside.")
    avail.append("Core Self-Destruct terminal — five-minute timer. No known escape route from this room in time.")
    if state.has_item("keycard LEVEL 4") and not state.get_flag("level4_log_read"):
        avail.append("A restricted panel on the side wall — Level 4 access.")
    if state.get_flag("voss_confronted") and state.has_item("keycard LEVEL 4"):
        avail.append("Voss's private lab door — accessible now that you have confronted her.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_medical_bay(state) -> tuple:
    desc = (
        "The Medical Bay. Examination tables, antiseptic smell underneath something organic. "
        "Emergency lighting. A cabinet of patient files. A procedure room at the back."
    )
    avail = []
    if not state.get_flag("yuna_file_read"):
        avail.append("Patient files in the unlocked cabinet — eight folders, Subjects 70-77.")
    if not state.get_flag("phase2_data_found") and state.has_item("keycard LEVEL 3"):
        avail.append("A locked cabinet — Phase 2 trial records. Level 3 keycard required.")
    if not state.get_flag("amnesia_procedure_found"):
        avail.append("The procedure room at the back — a reclining chair, medical equipment, a consent form.")
    if not state.get_flag("reyes_spoken"):
        avail.append("Dr. Reyes is in the corner of the procedure room, facing the wall.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_archive(state) -> tuple:
    desc = (
        "The Station Archive. Cold, dry, orderly. Sixty years of research in the right drawers. "
        "The horror here is administrative."
    )
    avail = []
    if not state.get_flag("phase2_data_found"):
        avail.append("A filing cabinet labeled SUBSTRATE TRIAL — PHASE 2 — CLASSIFIED.")
    if not state.get_flag("photograph_found"):
        avail.append("A framed photograph on the wall above the main filing cabinet.")
    avail.append("General research files — rows of cabinets with decades of botanical and chemical records.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_voss_lab(state) -> tuple:
    desc = (
        "Voss's private lab. Small, personal. A single bench, a single chair. "
        "Someone worked here alone for a long time. The plant has not entered this room."
    )
    avail = []
    avail.append("Seven personal journals on the bench — one month each.")
    if not state.get_flag("voss_unsent_letter_found"):
        avail.append("A folded, unsealed letter on the desk — addressed to the player by name.")
    return desc, "\n".join(f"- {a}" for a in avail)


def _ctx_basement(state) -> tuple:
    desc = (
        "The basement root network sublevel. Older. Darker. Moving more deliberately. "
        "The walls down here have never been concrete. The air carries warmth and age."
    )
    avail = []
    avail.append("The organic walls — root matter shaped into structure, warm to the touch.")
    avail.append("Six integrated figures seated in the root network.")
    if not state.get_flag("okafor_met") and not state.get_flag("granted_mercy_okafor"):
        avail.append("Something moving between the filing cabinets deeper in.")
    if state.get_flag("symbiote_absorbed") and state.get_flag("plant_spoke_truth"):
        avail.append("The oldest root cluster at the centre — if symbiote_absorbed, K might communicate here.")
    return desc, "\n".join(f"- {a}" for a in avail)
