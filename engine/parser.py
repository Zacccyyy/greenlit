import re
import random
import sys
import time


def matches(text, *keywords):
    """True if any keyword appears in text (word-boundary aware).
    'investigate' is always treated as a synonym for 'look', wherever 'look' is checked."""
    t = text.lower()
    for kw in keywords:
        if re.search(r'\b' + re.escape(kw.lower()) + r'\b', t):
            return True
        if kw.lower() == 'look' and re.search(r'\binvestigate\b', t):
            return True
    return False


_DEAD_ENDS = [
    "  Nothing here responds to that.",
    "  The station doesn't care.",
    "  You try. Nothing changes.",
    "  The silence answers you.",
    "  Something about this feels wrong, but not that.",
    "  Nothing shifts.",
]


def dead_end():
    from engine.display import typewrite, C
    typewrite(random.choice(_DEAD_ENDS), color=C.DGRAY, speed='slow')


def try_use_item(choice, state) -> bool:
    """Handle 'use X' / 'heal' / 'bandage' / sedative commands. Returns True if handled."""
    from engine.display import typewrite, blank, C

    is_heal     = matches(choice, 'heal', 'bandage', 'medkit')
    is_use_kit  = matches(choice, 'use') and matches(choice, 'kit', 'first', 'aid',
                                                      'health', 'bandage', 'medkit')
    is_sedative = (matches(choice, 'use', 'inject', 'take') and
                   matches(choice, 'sedative', 'injection', 'syringe'))

    if not (is_heal or is_use_kit or is_sedative):
        return False

    blank()

    if is_sedative:
        if state.has_item('sedative'):
            state.use_item('sedative')
            state.stabilize(25)
            typewrite("  The sedative eases something behind your eyes.", color=C.WHITE, speed='slow')
            typewrite("  The noise pulls back. Not gone. Just quieter.", color=C.DGRAY, speed='slow')
        else:
            typewrite("  You have nothing to sedate yourself with.", color=C.DGRAY, speed='slow')
    elif state.has_item('first aid kit'):
        state.use_item('first aid kit')
        state.heal(25)
        state.stabilize(5)
        typewrite("  You dress the wound. The bleeding slows.", color=C.WHITE, speed='slow')
        if not state.has_item('first aid kit'):
            typewrite("  The kit is empty now.", color=C.DGRAY, speed='slow')
    else:
        typewrite("  You have nothing left to treat yourself with.", color=C.DGRAY, speed='slow')

    try:
        from audio import audio as _audio
        _audio.update_heartbeat(state.sanity)
    except Exception:
        pass

    blank()
    return True


def try_calm_down(choice, state) -> bool:
    """Breathing/grounding for sanity. Three uses per run before the plant notices.
    During a sanity crisis (sanity=0) the cap is bypassed — the player must be able to escape."""
    from engine.display import typewrite, blank, C

    if not matches(choice, 'breathe', 'calm', 'focus', 'meditate', 'ground', 'steady', 'count'):
        return False

    blank()
    count = state.get_flag("calm_used_count", 0)
    in_crisis = state.sanity_crisis

    if count >= 3 and not in_crisis:
        typewrite("  You try to find the quiet.", color=C.DGRAY, speed='slow')
        typewrite("  It isn't there anymore.", color=C.DGRAY, speed='slow')
        if state.get_flag("met_plant"):
            typewrite("  Something hums, just below hearing.", color=C.DGREEN, speed='crawl')
    elif state.sanity >= 85 and not in_crisis:
        typewrite("  You're still intact enough. Save it.", color=C.DGRAY, speed='slow')
    else:
        state.flag("calm_used_count", count + 1)
        state.stabilize(50)
        if in_crisis:
            typewrite("  You find the edge of yourself.", color=C.WHITE, speed='crawl')
            typewrite("  You pull back through it.", color=C.WHITE, speed='crawl')
            typewrite("  You are here. You are here.", color=C.DGRAY, speed='slow')
        else:
            typewrite("  You stop moving.", color=C.DGRAY, speed='slow')
            typewrite("  You close your eyes. Count. Breathe.", color=C.DGRAY, speed='slow')
            typewrite("  Something eases. For now.", color=C.DGRAY, speed='crawl')
        if count == 2 and not in_crisis:
            blank()
            typewrite("  The plant doesn't stop you.", color=C.DGREEN, speed='crawl')
            typewrite("  Of course it doesn't.", color=C.DGREEN, speed='crawl')

    try:
        from audio import audio as _audio
        _audio.update_heartbeat(state.sanity)
    except Exception:
        pass

    blank()
    return True


_HOSTILE_VERBS = (
    'attack', 'hit', 'strike', 'fight', 'stab', 'swing', 'slash',
    'cut', 'punch', 'kick', 'shoot', 'kill', 'hurt', 'lunge', 'charge',
)


def is_hostile_action(choice: str, *npc_keywords: str) -> bool:
    """True if the player's text is a violent verb aimed at one of these NPC keywords."""
    return matches(choice, *_HOSTILE_VERBS) and matches(choice, *npc_keywords)


def npc_deflects_and_flees(state, npc_id: str, display_name: str, fled_flag: str):
    """A non-combat NPC sidesteps a violent action and leaves for good.
    Sets fled_flag so the scene can stop offering to talk to them."""
    from engine.display import typewrite, blank, C

    blank()
    typewrite(f"  {display_name} flinches back before you're close enough to land it.",
              color=C.WHITE, speed='slow')
    typewrite("  Whatever this was, they're not staying for it.", color=C.DGRAY, speed='slow')
    blank()
    typewrite(f"  {display_name} is gone. You don't see them again.", color=C.DGRAY, speed='slow')
    blank()
    state.shift_moral(-0.15)
    if npc_id in state.npcs:
        state.npcs[npc_id]["trust"] = 0
    state.flag(fled_flag)


_COMPANION_FLAGS = {
    "yuna": ("yuna_park", "yuna_accompanying", "Yuna"),
}


def try_companion_status(choice, state) -> bool:
    """'Is Yuna with me?' / 'where is Yuna?' — reports whether a companion NPC
    is currently accompanying the player. Returns True if handled."""
    from engine.display import typewrite, blank, C

    cl = choice.lower()
    if not re.search(r'\bwhere\b', cl) and not re.search(r'\bwith (me|us)\b', cl):
        return False

    for key, (trust_key, accompany_flag, display_name) in _COMPANION_FLAGS.items():
        if not re.search(r'\b' + key + r'\b', cl):
            continue
        blank()
        if state.get_flag(accompany_flag):
            typewrite(f"  {display_name} is right beside you.", color=C.WHITE, speed='slow')
        elif state.trust(trust_key) > 0:
            typewrite(f"  {display_name} isn't with you. You left her behind.",
                      color=C.DGRAY, speed='slow')
        else:
            typewrite("  No one is with you.", color=C.DGRAY, speed='slow')
        blank()
        return True

    return False


def try_focus_context(choice, state) -> bool:
    """'What was that?' style commands elaborate on the most recent event."""
    from engine.display import typewrite, blank, get_last_event, C

    if not matches(choice, 'what was that', 'what happened', 'explain', 'clarify',
                   'what did', 'tell me more', 'more detail',
                   'what just', 'what is going on', 'what was', 'what the'):
        return False

    last = get_last_event()
    if not last:
        blank()
        typewrite("  You're not sure what you're trying to understand.",
                  color=C.DGRAY, speed='slow')
        blank()
        return True

    blank()
    from ai.narrator import narrator_improvise
    narrator_improvise(f"The player wants more detail about: {last}", "greenhouse", state)
    return True


# ── sanity crisis: plant hijacks player input at sanity 0 ─────────────────────

_CRISIS_POOL = [
    {
        "rewrite": "bash your head against the wall to calm the voices",
        "narration": [
            "Your hand finds the wall before you've decided to move.",
            "The impact is white and immediate.",
            "You pull back. The wall is marked. You are marked.",
        ],
        "hp_loss": 10, "san_gain": 14,
    },
    {
        "rewrite": "bite down on your own hand until you feel something real",
        "narration": [
            "Your teeth find the meat of your palm.",
            "Not hard enough to break through. Hard enough to focus on.",
            "The noise pulls back, slightly.",
        ],
        "hp_loss": 6, "san_gain": 10,
    },
    {
        "rewrite": "turn back and walk toward the center of the room",
        "narration": [
            "You were walking away.",
            "You are not walking away.",
            "You don't remember deciding to stop.",
        ],
        "hp_loss": 0, "san_gain": 0,
    },
    {
        "rewrite": "press your palms flat to the floor and count the roots",
        "narration": [
            "You sit. The floor is cold.",
            "You count. You lose the numbers somewhere around twelve.",
            "The cold helps, a little.",
        ],
        "hp_loss": 0, "san_gain": 6,
    },
    {
        "rewrite": "drag your thumbnail across your forearm just to feel the line",
        "narration": [
            "Over the bandage. Slow.",
            "You're trying to locate yourself inside your own skin.",
            "It half-works.",
        ],
        "hp_loss": 4, "san_gain": 9,
    },
    {
        "rewrite": "open your mouth without making sound",
        "narration": [
            "You try to call for help.",
            "What comes out isn't sound.",
            "You close your mouth. Try again. Nothing.",
        ],
        "hp_loss": 0, "san_gain": 0,
    },
    {
        "rewrite": "close your hands around the roots nearest to you",
        "narration": [
            "Your hands close around them before you understand what you're doing.",
            "They are warm.",
            "You release them. The warmth doesn't leave your palms.",
        ],
        "hp_loss": 5, "san_gain": 4,
    },
    {
        "rewrite": "pull your own hair with both hands until you are here",
        "narration": [
            "Both hands. Not gently.",
            "You are briefly, precisely located inside your body.",
            "Then the space at the edge of your vision shifts again.",
        ],
        "hp_loss": 3, "san_gain": 8,
    },
    {
        "rewrite": "sit down against the nearest wall and stay there",
        "narration": [
            "The wall is solid. Some part of you is grateful for that.",
            "The rest of you is somewhere else, and the gap is widening.",
        ],
        "hp_loss": 0, "san_gain": 5,
    },
    {
        "rewrite": "stand still and let it happen",
        "narration": [
            "You stop moving.",
            "Everything else continues.",
            "You are watching from a little further back than usual.",
        ],
        "hp_loss": 0, "san_gain": 0,
    },
    {
        "rewrite": "press your back into the wall and slide down it",
        "narration": [
            "The floor stops you.",
            "You are at the bottom of something.",
            "You are still here. Barely.",
        ],
        "hp_loss": 0, "san_gain": 3,
    },
    {
        "rewrite": "scratch at the wall until your fingers register the surface",
        "narration": [
            "Four fingers. Slow.",
            "You are trying to confirm the room is real.",
            "You find something. You're not sure if it's confirmation.",
        ],
        "hp_loss": 3, "san_gain": 7,
    },
]

# Keywords that bypass the crisis so the player can escape
_CRISIS_PASS_THROUGH = (
    'breathe', 'calm', 'focus', 'meditate', 'ground', 'steady', 'count',
    'use', 'first', 'aid', 'kit', 'bandage', 'heal', 'sedative', 'syringe', 'inject',
)


def crisis_intercept(choice: str, state) -> bool:
    """
    At sanity 0 the plant hijacks the player's input, rewriting their intended action.
    Call immediately after get_input() in every main scene loop.
    Returns True if the crisis consumed this turn — caller should `continue`.
    Calm-down and first-aid inputs pass through so the player can escape the crisis.
    """
    if not state.sanity_crisis:
        return False

    if any(matches(choice, kw) for kw in _CRISIS_PASS_THROUGH):
        return False

    from engine.display import typewrite, blank, separator, C, pause

    action = random.choice(_CRISIS_POOL)

    blank()
    typewrite(f"  You tried to: {choice.strip()[:60]}", color=C.DGRAY, speed='slow')
    blank()
    pause(duration=0.7)

    separator('▓')
    sys.stdout.write(f"\n{C.DRED}> {action['rewrite']}{C.RESET}\n")
    sys.stdout.flush()
    time.sleep(0.5)
    separator('▓')
    blank()

    for line in action['narration']:
        typewrite(f"  {line}", color=C.DRED, speed='slow')

    if action['hp_loss'] > 0:
        state.damage(action['hp_loss'])
        blank()
        typewrite(f"  −{action['hp_loss']} HP.", color=C.RED, speed='fast')

    if action.get('san_gain', 0) > 0:
        state.stabilize(action['san_gain'])
        if state.sanity > 0:
            blank()
            typewrite("  Something anchors you. Briefly.", color=C.WHITE, speed='slow')
            blank()
            try:
                from audio import audio as _a
                _a.update_heartbeat(state.sanity)
            except Exception:
                pass
            return True

    blank()
    typewrite("  type breathe, or calm, or focus.", color=C.DGRAY, speed='crawl')
    blank()

    try:
        from audio import audio as _a
        _a.update_heartbeat(state.sanity)
    except Exception:
        pass

    return True
