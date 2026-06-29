import time
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, memory_flash, status_bar, horror_flash, C
)
from engine.desktop import send_note
from engine.parser import matches, dead_end, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from engine.combat import run_combat, mr_fluffy
from ai.narrator import narrator_improvise
from assets.art import AWAKENING, MIRROR


def awakening_scene(state, events):
    """The player wakes up. Nothing makes sense yet."""
    audio.play_ambient("awakening")
    audio.play_lights_flicker_start()
    clear()
    blank(3)

    typewrite("Cold.", speed='crawl', color=C.DGRAY)
    pause(duration=1.2)
    typewrite("Hard floor.", speed='crawl', color=C.DGRAY)
    pause(duration=1.0)
    typewrite("Fluorescent light. One of them is flickering.", speed='slow', color=C.DGRAY)
    pause(duration=1.5)

    blank()
    typewrite("You are lying on a concrete floor.", speed='normal', color=C.WHITE)
    typewrite("You are not wearing anything.", speed='normal', color=C.WHITE)
    typewrite("You do not know where you are.", speed='slow', color=C.WHITE)
    typewrite("You do not know who you are.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.0)

    typewrite("Something is written on the floor near your hand.", speed='normal', color=C.DGRAY)
    blank()
    typewrite("          77", speed='slow', color=C.DRED)
    blank()
    typewrite("You don't know what it means.", speed='normal', color=C.DGRAY)
    blank()

    pause()

    # ── initial exploration ─────────────────────────────────────────────────
    return _explore_room(state, events)


def _lights_cut_out():
    """Power-down sequence triggered after the player leaves the break room."""
    blank()
    audio.play_lights_power_down()
    from engine.display import horror_flash
    horror_flash("THE LIGHTS GO OUT.")
    time.sleep(2.5)
    typewrite("  They come back on. Dimmer than before.", color=C.DGRAY, speed='slow')
    blank()


def _explore_room(state, events):
    examined = set()

    # Schedule first timed horror event: distant banging at T+40s
    def _distant_bang():
        audio.play_distant_bang()
        blank()
        separator('·')
        typewrite("  Something bangs. Distant. Once.", color=C.DRED, speed='slow')
        typewrite("  Then silence.", color=C.DGRAY, speed='slow')
        separator('·')
        blank()

    events.schedule("distant_bang", 40, _distant_bang)

    # Show orientation hint once on arrival
    _hint_room(state, examined)

    while True:
        if not state.is_alive():
            return None

        separator()
        status_bar(state)
        blank()

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if choice.strip() == 'HELP':
            from engine.help import show_scene_help
            show_scene_help('awakening', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  look at yourself. examine the room. look at the mirror.",
                      color=C.DGRAY, speed='slow')
            continue

        # Specific objects first — checked before generic look/examine
        if matches(choice, 'bandage', 'wrap', 'dressing', 'wound'):
            if matches(choice, 'remove', 'take', 'unwrap', 'rip', 'pull', 'peel',
                       'open', 'undo', 'under', 'beneath', 'off', 'lift'):
                _try_remove_bandage(state)
            elif '1' not in examined:
                examined.add('1')
                _examine_self(state)
            else:
                _examine_bandage(state)

        elif matches(choice, 'myself', 'self', 'body', 'arm', 'scar', 'hands', 'me') and '1' not in examined:
            examined.add('1')
            _examine_self(state)

        elif matches(choice, 'myself', 'self', 'body', 'arm', 'scar', 'me') and '1' in examined:
            typewrite("  You've already taken stock of yourself.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'mirror', 'reflection', 'glass', 'face'):
            examined.add('3')
            _examine_mirror(state)

        elif matches(choice, 'shelf', 'shelves', 'coat', 'jacket', 'labcoat', 'lab coat',
                         'supplies', 'phone', 'clothing', 'cabinet', 'get', 'take', 'grab', 'pick') \
                and not matches(choice, 'take stock', 'get out', 'take off', 'grab door') \
                and '2' not in examined:
            examined.add('2')
            _examine_room(state)

        elif matches(choice, 'shelf', 'shelves', 'coat', 'labcoat', 'lab coat', 'supplies', 'phone') \
                and not matches(choice, 'take stock', 'get out') and '2' in examined:
            typewrite("  You've already searched the shelves.", color=C.DGRAY, speed='slow')

        elif matches(choice, '77', 'number', 'floor', 'writing', 'written', 'mark', 'ground'):
            typewrite("  77. Scratched into the concrete.", color=C.DGRAY, speed='slow')
            typewrite("  You don't know who wrote it. Or when.", color=C.DGRAY, speed='slow')
            typewrite("  You were lying next to it when you woke.", speed='slow', color=C.DGRAY)

        elif matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            if state.has_item("lab coat"):
                _show_items(state)
            else:
                typewrite("  You have nothing yet.", color=C.DGRAY, speed='slow')

        elif (matches(choice, 'locked', 'office', 'private', 'quarters', 'director',
                         'other door', 'side door', 'reader', 'panel', 'small door', 'card reader') or
              (matches(choice, 'right') and matches(choice, 'door', 'go', 'enter', 'open'))):
            _try_director_quarters(state)

        elif (matches(choice, 'break', 'common', 'area', 'locker', 'kitchen', 'food', 'rec',
                     'cage', 'fluffy', 'rabbit', 'bat', 'left door') or
              (matches(choice, 'left') and matches(choice, 'door', 'go', 'enter', 'open'))):
            result = _break_room(state, events)
            if result is not None:
                return result

        elif (matches(choice, 'door') and state.get_flag("break_room_cleared") and
              not matches(choice, 'left', 'right', 'corridor', 'main', 'locked', 'card',
                          'reader', 'director', 'quarters', 'office')):
            result = _door_disambiguation(state, events)
            if result is not None:
                return result

        elif matches(choice, 'leave', 'exit', 'go', 'out', 'open', 'corridor') and state.get_flag("break_room_cleared"):
            events.cancel_all()
            return _leave_room(state)

        elif (matches(choice, 'leave', 'exit', 'go', 'out', 'open', 'door') and
              not state.get_flag("break_room_cleared")):
            typewrite("  Something still keeps you here.", color=C.DGRAY, speed='slow')

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        # Generic look/examine — catch-all for hint when no specific target is found
        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what', 'room'):
            _hint_room(state, examined)

        else:
            narrator_improvise(choice, "awakening", state)


def _hint_room(state, examined):
    blank()
    typewrite("  Small room. Concrete. Emergency light makes everything red.", speed='slow', color=C.DGRAY)
    blank()
    if '1' not in examined:
        typewrite("  You haven't looked at yourself yet. There's a bandage on your arm.", color=C.WHITE, speed='slow')
    if '2' not in examined:
        typewrite("  The shelves have things on them. A lab coat, maybe more.", color=C.WHITE, speed='slow')
    typewrite("  A mirror on the wall catches the light.", color=C.WHITE, speed='slow')
    if state.get_flag("break_room_cleared"):
        typewrite("  The door at the far end. It's open now.", color=C.WHITE, speed='slow')
    else:
        typewrite("  A door at the far end. There's something here you haven't finished.",
                  color=C.DGRAY, speed='slow')
    if not state.get_flag("director_quarters_visited"):
        typewrite("  A second door. Smaller. Card reader beside it — DIRECTOR'S QUARTERS.",
                  color=C.DGRAY, speed='slow')
    if not state.get_flag("break_room_cleared"):
        typewrite("  A door to the left — STATION COMMON AREA. No lock.",
                  color=C.WHITE, speed='slow')
    blank()


def _examine_self(state):
    blank()
    typewrite("  You take stock.", speed='normal', color=C.DGRAY)
    blank()
    typewrite("  Female. Mid-forties, probably. Strong hands.",
              speed='normal', color=C.WHITE)
    if state.get_flag("bandage_removed"):
        typewrite("  Your left forearm is clean. No wound. No mark.",
                  speed='normal', color=C.WHITE)
        typewrite("  You remember the bandage. You don't miss it.", speed='slow', color=C.DGRAY)
    else:
        typewrite("  A bloodied bandage wrapped tight around your left forearm.",
                  speed='normal', color=C.WHITE)
        typewrite("  You tried to remove it once. Something stopped you.",
                  speed='slow', color=C.WHITE)
        typewrite("  Whatever is underneath, you can't see it.",
                  speed='slow', color=C.DGRAY)
    typewrite("  No jewellery. No tattoos. No other marks that tell you anything.",
              speed='slow', color=C.WHITE)
    blank()
    typewrite("  You are healthy. Cold. Confused.",
              speed='normal', color=C.DGRAY)
    typewrite("  You have the feeling of someone who is usually in charge.",
              speed='slow', color=C.DGRAY)
    typewrite("  You don't know why you feel that.", speed='slow', color=C.DGRAY)
    blank()
    pause()


def _examine_bandage(state):
    blank()
    if state.get_flag("bandage_removed"):
        typewrite("  Your arm is clean. No bandage, no wound.", color=C.DGRAY, speed='slow')
        blank()
        return
    typewrite("  Linen. Tight. Someone knew what they were doing when they wrapped it.",
              speed='slow', color=C.WHITE)
    typewrite("  The cloth is stiff where it's dried.", speed='slow', color=C.DGRAY)
    typewrite("  You don't know what's underneath it.", speed='slow', color=C.DGRAY)
    typewrite("  Something stops you from wanting to find out.", speed='crawl', color=C.DGRAY)
    blank()


def _try_remove_bandage(state):
    blank()
    if state.get_flag("bandage_removed"):
        typewrite("  There's nothing left to remove.", color=C.DGRAY, speed='slow')
        blank()
        return
    typewrite("  You find the edge of the bandage and begin to unwrap it.",
              speed='slow', color=C.WHITE)
    pause(duration=0.8)
    typewrite("  Your fingers stop.", speed='crawl', color=C.DGRAY)
    blank()
    typewrite("  Not from pain.", speed='slow', color=C.DGRAY)
    typewrite("  You just... stop.", speed='crawl', color=C.DGRAY)
    typewrite("  Like there's a reason you chose to leave it on.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  You leave it on.", speed='slow', color=C.DGRAY)
    blank()


def _examine_room(state):
    blank()
    typewrite("  Industrial shelving. Cleaning supplies. A stack of folded lab coats.",
              speed='normal', color=C.WHITE)
    typewrite("  Emergency lighting — red-white. One bulb failing.",
              speed='normal', color=C.WHITE)
    blank()
    typewrite("  On the lowest shelf: a lab coat. Worn at the cuffs. Damp.",
              speed='slow', color=C.WHITE)
    typewrite("  A lanyard has been tucked into the breast pocket.",
              speed='slow', color=C.WHITE)
    typewrite("  No name on the keycard. Just a number: 77.",
              speed='slow', color=C.DRED)
    blank()

    if not state.has_item("lab coat"):
        typewrite("  You take the lab coat. You put it on.", speed='normal', color=C.CYAN)
        typewrite("  It fits. That bothers you somehow.", speed='slow', color=C.DGRAY)
        state.add_item("lab coat", "Worn. Damp. Fits you perfectly.")
        state.add_item("keycard #77", "Plain white. No name. Number: 77.", uses=None)
        blank()
        typewrite("  Your inventory:", color=C.DGRAY, speed='instant')
        typewrite("  — lab coat", color=C.WHITE, speed='instant')
        typewrite("  — keycard #77", color=C.WHITE, speed='instant')

    blank()

    # Find the cracked phone
    if not state.has_item("cracked phone") and not state.get_flag("phone_found"):
        blank()
        typewrite("  Behind the shelving: a phone. Screen shattered.",
                  speed='slow', color=C.WHITE)
        typewrite("  You pick it up. One notification is still visible through the cracks.",
                  speed='slow', color=C.WHITE)
        blank()
        separator('·')
        typewrite("  Unknown number:", color=C.DGRAY, speed='instant')
        typewrite('  "It worked. Don\'t let it end here.  —E"',
                  speed='slow', color=C.YELLOW)
        separator('·')
        blank()
        typewrite("  You don't know what it means.", color=C.DGRAY, speed='slow')
        typewrite("  You don't know who E is.", color=C.DGRAY, speed='slow')
        typewrite("  You feel like you should.", color=C.DGRAY, speed='slow')
        blank()
        state.add_item("cracked phone", 'Locked. One visible text: "It worked. Don\'t let it end here. —E"')
        state.flag("phone_found")

    blank()
    pause()


def _examine_mirror(state):
    blank()
    typewrite("  A face looks back at you.", speed='slow', color=C.WHITE)
    typewrite("  It takes a moment to understand it is your face.", speed='slow', color=C.WHITE)
    blank()
    print_art(MIRROR, color=C.DGRAY)
    pause(duration=1.5)

    if not state.get_flag("mirror_memory"):
        state.flag("mirror_memory")
        blank()
        typewrite("  Something shifts.", speed='crawl', color=C.DGRAY)
        pause(duration=0.8)

        audio.play_memory_flash()
        memory_flash(
            f"Your hands. A pen.\n"
            f"You're signing something.\n"
            f"The date: March 3rd.\n"
            f"The form has a title but you can't read it.\n"
            f"You sign it.\n"
            f"You don't hesitate."
        )

        state.shock(5)
        blank()
        typewrite("  Your hands are shaking.", speed='slow', color=C.DRED)
        typewrite("  You don't know why.", speed='slow', color=C.DGRAY)
        state.flag("memory_signing_seen")

    blank()
    pause()


def _show_items(state):
    blank()
    separator()
    typewrite("  WHAT YOU'RE CARRYING:", color=C.CYAN, speed='instant')
    blank()
    for name, data in state.inventory.items():
        typewrite(f"  {name}", color=C.WHITE, speed='instant')
        typewrite(f"    {data['desc']}", color=C.DGRAY, speed='instant')
    separator()
    blank()
    pause()


def _try_director_quarters(state):
    blank()
    if state.get_flag("director_quarters_visited"):
        typewrite("  You've already been inside. There's nothing left to find.", color=C.DGRAY, speed='slow')
        blank()
        return

    typewrite("  A small door. Card reader beside it.", speed='slow', color=C.WHITE)
    typewrite("  The panel blinks red.", speed='slow', color=C.DRED)
    blank()

    if not state.has_item("keycard LEVEL 3") and not state.has_item("keycard LEVEL 4"):
        typewrite("  LEVEL 3 ACCESS REQUIRED.", color=C.DRED, speed='instant')
        typewrite("  Your keycard won't touch it.", color=C.DGRAY, speed='slow')
        blank()
        return

    typewrite("  You press your keycard to the reader.", speed='slow', color=C.WHITE)
    pause(duration=0.8)
    typewrite("  The panel turns green. A click.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    _director_quarters(state)


def _director_quarters(state):
    typewrite("  Small office. Spartan.", speed='normal', color=C.WHITE)
    typewrite("  A desk. A chair. A wall-mounted display, blank.",
              speed='normal', color=C.WHITE)
    blank()
    typewrite("  The desk has been cleared — quickly, not carefully.",
              speed='slow', color=C.DGRAY)
    typewrite("  Drawers open. Papers swept onto the floor.",
              speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    typewrite("  One drawer is still locked.", speed='slow', color=C.WHITE)
    typewrite("  The lock is old. A key scratched the plate around it many times.", speed='slow', color=C.DGRAY)
    typewrite("  The Level 4 keycard fits the reader on the side.", speed='normal', color=C.WHITE)
    blank()
    pause(duration=0.5)

    separator('·')
    typewrite("  [PERSONAL LOG — ASSISTANT DIRECTOR, MERIDIAN STATION]", color=C.DCYAN, speed='instant')
    blank()
    typewrite("  'I signed it. I signed all of it.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  'The Director said Phase 3 had ethics board approval.",
              speed='slow', color=C.DGRAY)
    typewrite("   I never asked to see it. I should have asked to see it.'",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  'When the compliance flags started coming back, I rerouted them.",
              speed='slow', color=C.DGRAY)
    typewrite("   I told myself it was procedure. It wasn't.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  'If anyone finds this —'", speed='crawl', color=C.YELLOW)
    typewrite("  'I did not know what it would do to people.'", speed='crawl', color=C.YELLOW)
    typewrite("  'That is not an excuse.'", speed='crawl', color=C.YELLOW)
    separator('·')
    blank()

    state.shock(8)
    state.flag("director_quarters_visited")
    state.flag("knows_director_complicit")

    blank()
    typewrite("  Behind the desk, a wall panel. Slightly ajar.", speed='slow', color=C.WHITE)
    typewrite("  It wasn't forced open — someone used a key.", speed='slow', color=C.DGRAY)
    blank()

    if not state.has_item("ceremonial sword"):
        typewrite("  Inside: a sword.", speed='slow', color=C.WHITE)
        pause(duration=0.8)
        typewrite("  Not decorative.", speed='crawl', color=C.WHITE)
        typewrite("  Heavy iron blade. Old. The kind of old that means something.",
                  speed='slow', color=C.DGRAY)
        typewrite("  Where the metal meets plant material, the plant recoils.",
                  speed='slow', color=C.DGREEN)
        blank()
        typewrite("  You take it.", color=C.CYAN, speed='instant')
        state.add_item(
            "ceremonial sword",
            "Heavy iron blade. Plant matter recoils from contact. +6 combat bonus vs organic enemies.",
            uses=None
        )
        blank()
        typewrite("  It is heavier than it looks.", color=C.DGRAY, speed='slow')
        typewrite("  It feels right in your hand.", color=C.DGRAY, speed='crawl')

    blank()
    pause()
    _director_quarters_explore(state)


def _director_quarters_explore(state):
    while True:
        separator()
        status_bar(state)
        blank()

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if choice.strip() == 'HELP':
            blank()
            typewrite("  You are in the director's quarters.", color=C.DGRAY, speed='slow')
            typewrite("  examine the desk. read the log. look at the wall panel.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Type 'leave' or 'back' to return to the main room.", color=C.DGRAY, speed='slow')
            blank()
            continue

        if matches(choice, 'help', 'hint'):
            blank()
            typewrite("  examine the desk. read the log. look at the wall panel.",
                      color=C.DGRAY, speed='slow')
            typewrite("  The way back is through the card reader door.", color=C.WHITE, speed='slow')
            blank()
            continue

        if matches(choice, 'leave', 'exit', 'go', 'back', 'out', 'return', 'door'):
            blank()
            typewrite("  You step back out.", color=C.DGRAY, speed='slow')
            blank()
            return

        elif matches(choice, 'look', 'examine', 'search', 'around', 'room', 'where', 'survey'):
            blank()
            typewrite("  Small office. Spartan.", color=C.DGRAY, speed='slow')
            typewrite("  Desk cleared in a hurry. Drawers open. Papers on the floor.",
                      color=C.DGRAY, speed='slow')
            typewrite("  A wall-mounted display. Blank.", color=C.DGRAY, speed='slow')
            if state.has_item("ceremonial sword"):
                typewrite("  The wall panel hangs open behind the desk.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'desk', 'drawer', 'papers', 'floor', 'document', 'swept'):
            blank()
            typewrite("  Station schedules. Compliance forms. Redacted reports.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Cleared fast. Nothing useful left.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'log', 'personal', 'read', 'note', 'diary', 'entry', 'wrote'):
            blank()
            typewrite("  You've already read it.", color=C.DGRAY, speed='slow')
            typewrite("  'I did not know what it would do to people.'", color=C.YELLOW, speed='slow')
            typewrite("  'That is not an excuse.'", color=C.YELLOW, speed='slow')
            blank()

        elif matches(choice, 'display', 'monitor', 'screen', 'panel'):
            blank()
            if matches(choice, 'wall', 'panel', 'sword', 'blade', 'iron'):
                if state.has_item("ceremonial sword"):
                    typewrite("  The panel hangs open. Empty now.", color=C.DGRAY, speed='slow')
                else:
                    typewrite("  The wall panel is slightly ajar.", color=C.DGRAY, speed='slow')
            else:
                typewrite("  Blank. No signal, or powered off.", color=C.DGRAY, speed='slow')
                typewrite("  Whatever was on it, it's gone.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'sword', 'blade', 'iron', 'weapon'):
            blank()
            if state.has_item("ceremonial sword"):
                typewrite("  In your hand.", color=C.DGRAY, speed='slow')
                typewrite("  Heavy. Old. It belongs to you now.", color=C.DGRAY, speed='slow')
            else:
                typewrite("  The wall panel is ajar. Something inside.", color=C.DGRAY, speed='slow')
            blank()

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        else:
            narrator_improvise(choice, "awakening", state)


def _door_disambiguation(state, events):
    """Show numbered door options and route based on player's selection."""
    blank()
    typewrite("  Three doors in this room:", color=C.DGRAY, speed='slow')
    blank()
    typewrite("  1. Main corridor door  —  east wing", color=C.WHITE, speed='instant')
    typewrite("  2. Card reader door    —  director's quarters", color=C.DGRAY, speed='instant')
    typewrite("  3. Left door           —  station common area", color=C.DGRAY, speed='instant')
    blank()

    pick = get_input()
    if not pick:
        return None

    if '1' in pick or matches(pick, 'corridor', 'main', 'leave', 'exit', 'east', 'out'):
        events.cancel_all()
        return _leave_room(state)
    elif '2' in pick or matches(pick, 'card', 'reader', 'director', 'quarters', 'right', 'office'):
        _try_director_quarters(state)
        return None
    elif '3' in pick or matches(pick, 'break', 'common', 'area', 'left', 'locker', 'kitchen'):
        return _break_room(state, events)
    else:
        blank()
        typewrite("  You stay where you are.", color=C.DGRAY, speed='slow')
        return None


def _fluffy_env_actions():
    def look_text():
        blank()
        typewrite("  You take a half-step back without committing to anything.",
                  speed='slow', color=C.DGRAY)
        typewrite("  Cage 02. Door ajar. A chrome lock on the shelf to your right.",
                  speed='slow', color=C.WHITE)
        typewrite("  Useful, maybe.", speed='crawl', color=C.DGRAY)
        blank()

    def action_text():
        blank()
        typewrite("  You grab the chrome lock off the shelf.", speed='slow', color=C.WHITE)
        typewrite("  It catches the light.", speed='crawl', color=C.DRED)
        typewrite("  The rabbit's head snaps toward it.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=0.8)
        typewrite("  You throw it into Cage 02.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=0.6)
        typewrite("  The rabbit goes in after it.", speed='crawl', color=C.DRED)
        typewrite("  Fast. Completely without hesitation.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=0.8)
        typewrite("  You slam the door.", speed='normal', color=C.WHITE)
        typewrite("  The latch catches.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  It hits the wire once, very hard, from the inside.", speed='slow', color=C.DRED)
        typewrite("  Then it sits down.", speed='crawl', color=C.DGRAY)
        typewrite("  Waiting.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=1.2)

    return {
        "look_keywords": ["look around", "scan", "search room", "look room",
                          "check room", "survey", "look about", "look around the room"],
        "action_keywords": ["lure", "cage", "lock", "throw", "toss", "bait",
                            "trick", "redirect", "02", "distract", "shiny", "chrome"],
        "look_text":    look_text,
        "action_text":  action_text,
        "action_result": "env_win",
        "_state": [False],
    }


def _break_room(state, events):
    if state.get_flag("break_room_cleared"):
        blank()
        typewrite("  The break room is quiet now.", color=C.DGRAY, speed='slow')
        blank()
        return None

    blank()
    typewrite("  STATION COMMON AREA", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  Someone is slumped against the doorframe.", speed='crawl', color=C.DRED)
    typewrite("  Lab coat. No visible name — the badge is face-down.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    if not state.has_item("keycard LEVEL 2"):
        typewrite("  A keycard clipped to their coat pocket.", speed='slow', color=C.WHITE)
        typewrite("  LEVEL 2 — MEDICAL.", color=C.DCYAN, speed='instant')
        blank()
        state.add_item(
            "keycard LEVEL 2",
            "Medical bay access card. LEVEL 2 — MEDICAL stamped on the front.",
            uses=None
        )
        typewrite("  You take it.", color=C.DGRAY, speed='slow')
        blank()
        pause(duration=0.6)

    typewrite("  A break room. Four plastic chairs around a folding table.",
              speed='normal', color=C.WHITE)
    typewrite("  A coffee machine, long since cold. Nobody cleaned up the last pot.",
              speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    typewrite("  Along the far wall: a row of wire cages. Research equipment.",
              speed='slow', color=C.WHITE)
    typewrite("  Most are empty. Some still have old bedding — cedar shavings, gone stale.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  The cages are labeled. Sequential numbers. 01. 02. 03.",
              speed='slow', color=C.DGRAY)
    typewrite("  They go further than you can count from here.", speed='slow', color=C.DGRAY)
    typewrite("  Cage 02's door is ajar — unlatched, not forced.", speed='slow', color=C.DGRAY)
    typewrite("  A chrome lock, unused, sits on the shelf beside it. It catches the light.",
              speed='slow', color=C.WHITE)
    blank()
    typewrite("  One cage at the end is different.", speed='slow', color=C.WHITE)
    typewrite("  The door has been torn off. From the inside.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  A placard on the front:", color=C.DGRAY, speed='slow')
    blank()
    typewrite("  MR. FLUFFY — TRIAL SUBJECT 01", color=C.YELLOW, speed='instant')
    blank()
    pause(duration=1.0)
    state.shock(5)
    state.flag("found_animal_trials")

    if not state.has_item("baseball bat"):
        blank()
        typewrite("  Leaning against the lockers: a baseball bat.",
                  speed='slow', color=C.WHITE)
        typewrite("  MERIDIAN STATION RANGERS is written on the grip in black marker.",
                  speed='slow', color=C.DGRAY)
        typewrite("  Someone played softball here. Or used to.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  Take it?  [Y/N]", color=C.WHITE, speed='instant')
        take = get_input()

        if matches(take, 'yes', 'y', 'take', 'grab', 'pick', 'get'):
            blank()
            typewrite("  You pick it up.", color=C.CYAN, speed='normal')
            typewrite("  Solid aluminium. Good weight.", color=C.DGRAY, speed='slow')
            state.add_item("baseball bat",
                           "Solid aluminium. MERIDIAN STATION RANGERS. +2 combat bonus.",
                           uses=None)
            blank()

            audio.stop_sfx()
            audio.play_ambient("voss_lab")
            _combat_tutorial(state)

            typewrite("  Something falls from the top of the lockers.", speed='crawl', color=C.DRED)
            blank()
            pause(duration=0.8)
            typewrite("  Lands between you and the door.", speed='slow', color=C.DRED)
            blank()
            pause(duration=1.0)

            typewrite("  A rabbit.", speed='crawl', color=C.WHITE)
            pause(duration=0.5)
            typewrite("  It is looking at you.", speed='crawl', color=C.DRED)
            typewrite("  It is sizing up the bat.", speed='crawl', color=C.DRED)
            blank()
            pause(duration=1.5)

            result = run_combat(state, mr_fluffy(), weapon_bonus=2, weapon_name="baseball bat",
                                env_actions=_fluffy_env_actions())

            blank()
            if result == "death":
                return None
            elif result == "flee":
                typewrite("  You back into the main corridor.", speed='slow', color=C.DGRAY)
                audio.play_door_slam()
                typewrite("  The door slams behind you.", speed='slow', color=C.DGRAY)
                blank()
                # Fluffy is still loose in there, unresolved — but the player has
                # left the room, so progression must not stay gated on it.
                state.flag("break_room_cleared")
                _lights_cut_out()
                return None
            elif result == "env_win":
                blank()
                typewrite("  Something in this station did this to a rabbit.",
                          speed='slow', color=C.DGRAY)
                typewrite("  Trial Subject 01.", speed='slow', color=C.DGRAY)
                blank()
                state.shock(5)
                state.flag("fluffy_caged")
                state.flag("break_room_cleared")
                send_note("almost_there", state.player_name, delay=60, state=state)
                blank()
                pause()
                _break_room_explore(state, events)
                _lights_cut_out()
                return None
            elif result == "win":
                blank()
                typewrite("  You stand in the break room.", speed='slow', color=C.DGRAY)
                typewrite("  A smell in the air — soil, something sweetly wrong —",
                          speed='slow', color=C.DGREEN)
                typewrite("  that doesn't belong in a place where people used to eat lunch.",
                          speed='slow', color=C.DGRAY)
                blank()
                pause(duration=1.0)
                typewrite("  Something in this station did this to a rabbit.",
                          speed='slow', color=C.DGRAY)
                typewrite("  Trial Subject 01.", speed='slow', color=C.DGRAY)
                blank()
                state.shock(5)
                state.shift_moral(-0.05)
                state.flag("break_room_cleared")
                send_note("almost_there", state.player_name, delay=60, state=state)
                blank()
                pause()
                _break_room_explore(state, events)
                _lights_cut_out()
                return None

            blank()
            pause()
        else:
            blank()
            typewrite("  You leave the bat where it is.", speed='slow', color=C.DGRAY)
            blank()
    else:
        blank()
        typewrite("  The bat is already in your hands.", color=C.DGRAY, speed='slow')
        blank()

    return None


def _hint_break_room(state):
    blank()
    typewrite("  A break room. Plastic chairs around a folding table.", color=C.DGRAY, speed='slow')
    typewrite("  Dead coffee machine. The smell of old grounds.", color=C.DGRAY, speed='slow')
    blank()
    typewrite("  Wire cages along the far wall. Sequential numbers.", color=C.WHITE, speed='slow')
    typewrite("  Mr. Fluffy's cage — door torn from the inside.", color=C.DRED, speed='slow')
    blank()
    if state.get_flag("break_room_cleared"):
        typewrite("  What was a rabbit, still on the floor.", color=C.DGRAY, speed='slow')
    blank()
    typewrite("  The way back is where you came in.", color=C.WHITE, speed='slow')
    blank()


def _break_room_explore(state, events):
    while True:
        if not state.is_alive():
            return

        separator()
        status_bar(state)
        blank()

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if choice.strip() == 'HELP':
            blank()
            typewrite("  You are in the station common area.", color=C.DGRAY, speed='slow')
            typewrite("  look around. examine the cages. look at the rabbit.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Type 'leave' or 'back' to return to the main room.", color=C.DGRAY, speed='slow')
            blank()
            continue

        if matches(choice, 'help', 'hint'):
            _hint_break_room(state)
            continue

        if matches(choice, 'leave', 'exit', 'go', 'back', 'return', 'out', 'main', 'door'):
            blank()
            typewrite("  You step back through the door.", color=C.DGRAY, speed='slow')
            blank()
            return

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'room', 'where', 'what'):
            _hint_break_room(state)

        elif matches(choice, 'rabbit', 'fluffy', 'mr', 'body', 'corpse', 'dead', 'creature'):
            blank()
            typewrite("  Small and very still.", color=C.DGRAY, speed='slow')
            typewrite("  The green has gone out of its eyes completely.", color=C.DGRAY, speed='slow')
            typewrite("  The smell of soil and something sweet lingers.", color=C.DGREEN, speed='slow')
            blank()

        elif matches(choice, 'cage', 'cages', 'wire', 'number', 'placard', 'label', 'subject', '01', 'box'):
            blank()
            typewrite("  01. 02. 03. Further than you can count from here.", color=C.DGRAY, speed='slow')
            typewrite("  Most have stale cedar shavings. Rabbit bedding.", color=C.DGRAY, speed='slow')
            typewrite("  One cage at the end. Door torn from the inside.", color=C.DRED, speed='slow')
            blank()

        elif matches(choice, 'coffee', 'machine', 'mug', 'cup', 'table', 'chair', 'locker'):
            blank()
            typewrite("  Four plastic chairs. A folding table.", color=C.DGRAY, speed='slow')
            typewrite("  Someone's mug still on the counter. Long cold.", color=C.DGRAY, speed='slow')
            blank()

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        else:
            narrator_improvise(choice, "break_room", state)


def _combat_tutorial(state):
    blank()
    pause(duration=1.0)
    typewrite("  Something shifts.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=0.8)
    typewrite("  Not a thought. Not quite.", speed='slow', color=C.DGRAY)
    typewrite("  Information, moving toward your hand.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    audio.update_heartbeat(25)
    typewrite("  You feel your heartbeat in your forearm.", speed='slow', color=C.DRED)
    typewrite("  In the arm with the bandage.", speed='crawl', color=C.DRED)
    typewrite("  Steady. Ready.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.0)
    typewrite("  You know what to do.", speed='slow', color=C.WHITE)
    typewrite("  Not from training. From somewhere older than that.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    separator('─')
    typewrite("  [ HOW TO FIGHT ]", color=C.DCYAN, speed='instant')
    blank()
    typewrite("  describe your action  — swing at its legs / aim for the eyes / use the wall",
              color=C.WHITE, speed='instant')
    typewrite("  The more specific and committed, the more damage you deal.",
              color=C.DGRAY, speed='instant')
    blank()
    typewrite("  use item  — opens your inventory mid-fight (first aid kit, etc.)",
              color=C.WHITE, speed='instant')
    blank()
    typewrite("  flee  — attempt to run. Some things can be outrun. Some cannot.",
              color=C.WHITE, speed='instant')
    separator('─')
    blank()
    audio.stop_heartbeat()
    pause()
    blank()


def _leave_room(state):
    blank()
    typewrite("  You try the door.", speed='normal', color=C.WHITE)
    pause(duration=0.8)
    audio.play_door_creak()
    typewrite("  It opens.", speed='slow', color=C.WHITE)
    blank()
    typewrite("  Beyond it: a long corridor.", speed='normal', color=C.DGRAY)
    typewrite("  Emergency lighting. Red-white. Blood on the floor — old, dried.",
              speed='slow', color=C.DGRAY)
    audio.play_footsteps_corridor(volume=0.15)
    typewrite("  Something at the far end is moving.", speed='crawl', color=C.DRED)
    blank()

    note_id = "wake_up_late" if state.get_flag("late_night") else "wake_up"
    send_note(note_id, state.player_name, delay=120, state=state)

    audio.stop_lights_flicker()
    pause()
    return "corridor"
