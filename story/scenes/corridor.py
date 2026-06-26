import time
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, memory_flash, status_bar, horror_flash, phone_transmission, C
)
from engine.desktop import send_note, TRANSMISSION_FRAGMENTS
from engine.parser import (
    matches, dead_end, try_use_item, try_calm_down, try_focus_context,
    try_companion_status, crisis_intercept, is_hostile_action, npc_deflects_and_flees,
)
from ai.narrator import narrator_improvise
from story.npcs.yuna_park import YUNA_PARK
from ai.npc import conversation_loop, chat
from assets.art import CORRIDOR


def corridor_scene(state, events):
    audio.play_ambient("corridor")
    clear()
    blank(2)

    typewrite("  The corridor stretches in both directions.", speed='normal', color=C.WHITE)
    typewrite("  Emergency lighting pulses red-white, red-white.",
              speed='normal', color=C.DGRAY)
    typewrite("  The blood on the floor is old. It leads toward the east wing.",
              speed='slow', color=C.WHITE)
    typewrite("  At the far end: a figure. Still. Watching.", speed='crawl', color=C.DRED)
    blank()

    # Schedule flickering lights
    def _flicker():
        audio.play_lights_power_down()
        horror_flash("THE LIGHTS CUT OUT.")
        time.sleep(3.0)
        typewrite("\n  Emergency power restores. Red only, now.", color=C.DRED, speed='slow')

    events.schedule("corridor_flicker", 35, _flicker)

    # Send desktop note after exploring here a while
    send_note("almost_there", state.player_name, delay=300, state=state)

    # One phone transmission fires late in the corridor, spacing it from the lab messages
    if state.has_item("cracked phone"):
        def _corridor_tx():
            phone_transmission(TRANSMISSION_FRAGMENTS[2])
        events.schedule("corridor_tx", 210, _corridor_tx)

    return _corridor_loop(state, events)


def _corridor_loop(state, events):
    # Use state flags so re-entering the loop (e.g. from Yuna's conversation) preserves progress
    while True:
        found_note = state.get_flag("knows_quarantine_sign")
        found_kit  = state.get_flag("flashlight_found")

        separator()
        status_bar(state)
        blank()

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if try_companion_status(choice, state):
            continue

        if choice.strip() == 'HELP':
            from engine.help import show_scene_help
            show_scene_help('corridor', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  look around. examine things. approach people. follow the blood.",
                      color=C.DGRAY, speed='slow')
            continue

        # Specific targets first
        if is_hostile_action(choice, 'figure', 'person', 'woman', 'yuna') and not state.get_flag("yuna_fled"):
            npc_deflects_and_flees(state, "yuna_park", "Yuna", "yuna_fled")
            continue

        if state.get_flag("yuna_fled") and matches(
                choice, 'figure', 'person', 'woman', 'approach', 'toward', 'far end', 'yuna',
                'call', 'shout', 'yell', 'hello', 'hey', 'anyone', 'speak', 'talk'):
            typewrite("  There's no one at the far end anymore.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'figure', 'person', 'woman', 'approach', 'toward', 'far end', 'yuna',
                       'call', 'shout', 'yell', 'hello', 'hey', 'anyone', 'speak') or \
                (matches(choice, 'follow') and not matches(choice, 'blood', 'trail', 'east', 'lab')):
            events.cancel("corridor_flicker")
            result = _approach_figure(state, events)
            if result:
                return result

        elif matches(choice, 'talk') and not matches(choice, 'talk to wall', 'talk to notice'):
            events.cancel("corridor_flicker")
            result = _approach_figure(state, events)
            if result:
                return result

        elif matches(choice, 'wall', 'notice', 'sign', 'note', 'taped', 'paper', 'pinned', 'quarantine') and not found_note:
            _find_wall_note(state)

        elif matches(choice, 'wall', 'notice', 'sign', 'note') and found_note:
            typewrite("  You've already read the notice.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'alcove', 'side', 'shadow', 'kit', 'first aid', 'cabinet', 'axe', 'fire axe'):
            if not found_kit:
                _find_alcove(state)
            else:
                typewrite("  You've already searched the alcove.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'medical', 'bay', 'infirmary', 'clinic', 'med bay'):
            if state.has_item("keycard LEVEL 2") or state.has_item("keycard LEVEL 3") \
                    or state.has_item("keycard LEVEL 4"):
                events.cancel_all()
                return "medical_bay"
            else:
                typewrite("  A door marked MEDICAL BAY. A card reader beside it.", color=C.DGRAY, speed='slow')
                typewrite("  LEVEL 2 ACCESS REQUIRED.", color=C.DRED, speed='instant')

        elif matches(choice, 'back', 'west', 'return', 'awakening', 'start', 'beginning'):
            events.cancel_all()
            return "awakening"

        elif matches(choice, 'blood', 'trail', 'east', 'lab') and state.get_flag("blood_trail_started"):
            events.cancel_all()
            return "lab_wing"

        elif matches(choice, 'blood', 'trail') and not state.get_flag("blood_trail_started"):
            typewrite("  Old blood. Dried, brownish. It leads east — but you haven't traced it yet.",
                      color=C.DGRAY, speed='slow')

        elif matches(choice, 'east', 'lab') and not state.get_flag("blood_trail_started"):
            typewrite("  Nothing obvious pulling you that way yet.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        # Generic look → hint
        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_corridor(state, found_note, found_kit)

        else:
            narrator_improvise(choice, "corridor", state)


def _hint_corridor(state, found_note, found_kit):
    blank()
    typewrite("  The figure at the far end still hasn't moved.", color=C.WHITE, speed='slow')
    if not found_note:
        typewrite("  Something is fixed to the wall near you. A notice.", color=C.DGRAY, speed='slow')
    if not found_kit:
        typewrite("  An alcove off the main corridor. Half in shadow.", color=C.DGRAY, speed='slow')
    if state.get_flag("blood_trail_started"):
        typewrite("  The blood trail continues east.", color=C.DRED, speed='slow')
    if state.has_item("keycard LEVEL 2") or state.has_item("keycard LEVEL 3") \
            or state.has_item("keycard LEVEL 4"):
        typewrite("  A door marked MEDICAL BAY. Your keycard should open it.", color=C.WHITE, speed='slow')
    elif state.get_flag("break_room_cleared") or state.get_flag("medical_bay_visited"):
        typewrite("  A door marked MEDICAL BAY. Card reader. LEVEL 2 ACCESS.", color=C.DGRAY, speed='slow')
    blank()


def _find_wall_note(state):
    blank()
    typewrite("  A laminated notice is taped to the wall.", speed='normal', color=C.WHITE)
    typewrite("  Printed. Urgent-looking. Someone has added a handwritten line at the bottom.",
              speed='slow', color=C.WHITE)
    blank()
    separator('·')
    typewrite("  MERIDIAN STATION NOTICE", color=C.CYAN, speed='instant')
    typewrite("  GREENHOUSE B — QUARANTINE ACTIVE", color=C.RED, speed='instant')
    typewrite("  DO NOT ENTER WITHOUT FULL HAZMAT PROTOCOL", color=C.RED, speed='instant')
    typewrite("  BY ORDER: STATION DIRECTOR", color=C.DGRAY, speed='instant')
    blank()
    typewrite("  [handwritten, rushed]:", color=C.DGRAY, speed='instant')
    typewrite('  "it\'s already out"', color=C.YELLOW, speed='slow')
    separator('·')
    blank()
    typewrite("  No signature on the handwritten note.", color=C.DGRAY, speed='slow')
    state.flag("knows_quarantine_sign")
    blank()
    pause()


def _find_alcove(state):
    blank()
    typewrite("  A supply alcove. Most of it is overturned.",
              speed='normal', color=C.WHITE)
    typewrite("  Someone was here recently.", speed='slow', color=C.WHITE)
    blank()

    if not state.has_item("first aid kit"):
        typewrite("  Under the debris: a first aid kit. Partially used.",
                  speed='normal', color=C.WHITE)
        typewrite("  You take it.", color=C.CYAN, speed='instant')
        state.add_item("first aid kit", "Contains bandages and antiseptic. 2 uses.", uses=2)
        blank()

    typewrite("  On the floor: a smear of something dark green.", speed='slow', color=C.DGREEN)
    typewrite("  It does not look like blood.", speed='crawl', color=C.DGREEN)
    typewrite("  It smells faintly of soil.", speed='crawl', color=C.DGRAY)
    blank()

    if not state.get_flag("flashlight_found"):
        typewrite("  Wedged between the shelf and the wall: a flashlight.",
                  speed='normal', color=C.WHITE)
        typewrite("  Battery is weak. It'll do.", color=C.DGRAY, speed='instant')
        state.add_item("flashlight", "Weak battery. Works for now.")
        state.flag("flashlight_found")

    if not state.has_item("fire axe"):
        typewrite("  Mounted to the wall: a fire axe. Emergency use only.",
                  speed='normal', color=C.WHITE)
        typewrite("  Heavy. Iron head. The kind of weight that feels honest.",
                  speed='slow', color=C.DGRAY)
        typewrite("  You take it.", color=C.CYAN, speed='instant')
        state.add_item("fire axe", "Heavy iron axe. +4 combat bonus. Extra damage vs plant matter.", uses=None)
        blank()

    blank()
    state.flag("blood_trail_started")
    typewrite("  The blood trail continues east from here.", color=C.DGRAY, speed='slow')
    blank()
    pause()


def _approach_figure(state, events):
    blank()
    typewrite("  You walk toward the figure.", speed='normal', color=C.WHITE)
    pause(duration=1.5)
    typewrite("  It turns.", speed='slow', color=C.DGRAY)
    pause(duration=0.8)
    typewrite("  It is a woman. Mid-thirties. Lab coat, torn at the collar.",
              speed='normal', color=C.WHITE)
    typewrite("  She has been crying. Her eyes track you carefully.",
              speed='slow', color=C.WHITE)
    typewrite("  She does not blink at the right moment.", speed='crawl', color=C.DGRAY)
    blank()
    typewrite('  "Oh god," she says. "You\'re awake."', speed='slow', color=C.CYAN)
    blank()
    pause(duration=0.5)

    conversation_loop(YUNA_PARK, state)

    _yuna_sanity_briefing(state)

    # After conversation — freeform choice
    blank()
    separator()
    typewrite("  Yuna looks toward the east wing, then back at you.", speed='slow', color=C.DGRAY)
    typewrite('  "There\'s someone else still alive — I think. In the lab wing.',
              speed='slow', color=C.WHITE)
    typewrite('   I haven\'t gone back in. I can\'t go back in there."',
              speed='slow', color=C.WHITE)
    blank()

    while True:
        choice = get_input()
        cl = choice.lower()

        if matches(cl, 'alone', 'myself', 'solo', 'without her', 'without you'):
            blank()
            typewrite('  "Be careful," Yuna says.', speed='slow', color=C.WHITE)
            typewrite("  She doesn't look like she believes that will help.", speed='slow', color=C.DGRAY)
            blank()
            state.shift_moral(-0.1)
            events.cancel_all()
            pause()
            return "lab_wing"

        elif (matches(cl, 'go', 'lab', 'east', 'leave') and
              not matches(cl, 'come', 'with', 'her', 'yuna', 'alone', 'without')):
            blank()
            if state.trust("yuna_park") >= 3:
                typewrite("  You turn toward the lab wing.", speed='slow', color=C.DGRAY)
                pause(duration=0.8)
                typewrite("  Yuna falls in beside you without being asked.",
                          speed='slow', color=C.WHITE)
                typewrite("  She doesn't explain. Neither do you.", speed='slow', color=C.DGRAY)
                blank()
                state.gain_trust("yuna_park", 1)
                state.flag("yuna_accompanying")
            else:
                typewrite('  "Be careful," Yuna says.', speed='slow', color=C.WHITE)
                typewrite("  She doesn't look like she believes that will help.",
                          speed='slow', color=C.DGRAY)
                blank()
                state.shift_moral(-0.1)
            events.cancel_all()
            pause()
            return "lab_wing"

        elif matches(cl, 'come', 'with', 'together', 'yuna', 'bring', 'ask her', 'help'):
            blank()
            typewrite("  Yuna hesitates. A long pause.", speed='slow', color=C.DGRAY)
            blank()
            chat(YUNA_PARK, "Will you come with me? I don't want to go alone.", state)
            state.gain_trust("yuna_park", 1)
            state.shift_moral(0.1)
            state.flag("yuna_accompanying")
            blank()
            events.cancel_all()
            pause()
            return "lab_wing"

        elif matches(cl, 'stay', 'wait', 'here', 'corridor', 'not yet', 'no') or \
                matches(cl, 'look', 'examine', 'search', 'around', 'survey',
                        'alcove', 'wall', 'notice', 'sign', 'blood', 'trail',
                        'inventory', 'items', 'carrying', 'pocket'):
            break

        else:
            narrator_improvise(choice, "corridor", state)


def _yuna_sanity_briefing(state):
    if state.get_flag("yuna_explained_sanity"):
        return
    blank()
    separator('·')
    status_bar(state)
    blank()
    typewrite("  Yuna pauses. She looks at you properly for the first time.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite('  "Are you all right? You look like you\'re holding something back."',
              speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.8)
    typewrite("  She glances at the emergency status panel on the wall behind you.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite('  "The station monitors psychological stability in all personnel.',
              speed='slow', color=C.WHITE)
    typewrite('   There\'s a readout — that bar you can see. It\'s not just a number."',
              speed='slow', color=C.WHITE)
    blank()
    typewrite('  "When it drops too low, you stop thinking clearly.',
              speed='slow', color=C.WHITE)
    typewrite('   And the plant — Specimen K — it finds it easier to reach you.',
              speed='slow', color=C.WHITE)
    typewrite('   I\'ve seen it happen to people here. I don\'t want it to happen to you."',
              speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.5)
    typewrite('  "If you feel it slipping — breathe. Focus. Count something.',
              speed='slow', color=C.WHITE)
    typewrite('   It sounds stupid. It works.',
              speed='slow', color=C.WHITE)
    typewrite('   I\'ve been doing it for thirty-six hours."',
              speed='slow', color=C.DGRAY)
    blank()
    typewrite('  "Type breathe, or calm, or focus. Wherever you are.',
              speed='slow', color=C.WHITE)
    typewrite('   And if you have a first aid kit — using it helps too.',
              speed='slow', color=C.WHITE)
    typewrite('   Treating a wound grounds you. Your body remembers what to do',
              speed='slow', color=C.WHITE)
    typewrite('   even when your mind doesn\'t."',
              speed='slow', color=C.DGRAY)
    separator('·')
    blank()
    state.flag("yuna_explained_sanity")
    pause()
