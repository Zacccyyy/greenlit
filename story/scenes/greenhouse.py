import time
import random
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, memory_flash, status_bar, horror_flash,
    jumpscare, maybe_whisper, phone_transmission, bell, C,
    set_last_event
)
from engine.desktop import send_note, TRANSMISSION_FRAGMENTS
from engine.combat import run_combat, plant_spawn, vine_tendril
from engine.parser import matches, dead_end, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from ai.narrator import narrator_improvise
from assets.art import GREENHOUSE, PLANT_CREATURE, INFESTED_FACE, DOCUMENT


def greenhouse_scene(state, events):
    audio.play_ambient("greenhouse")
    clear()
    blank()
    print_art(GREENHOUSE, color=C.DGREEN)
    blank()

    typewrite("  GREENHOUSE B.", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  The quarantine seals have been forced from the inside.",
              speed='slow', color=C.DGRAY)
    typewrite("  The air is warm and wrong.", speed='slow', color=C.DGRAY)
    typewrite("  You can smell it before you see it.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.2)
    typewrite("  The plant fills the room.", speed='crawl', color=C.DGREEN)
    typewrite("  It was supposed to be contained in a series of planters.",
              speed='slow', color=C.DGRAY)
    typewrite("  It is not contained.", speed='crawl', color=C.DGREEN)
    blank()
    typewrite("  Roots thread the floor, the ceiling, the walls.",
              speed='slow', color=C.DGREEN)
    typewrite("  Some of them are moving.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.0)

    blank()
    typewrite("  You stop.", color=C.DGRAY, speed='slow')
    pause(duration=1.5)
    typewrite("  Something changes in the room.", color=C.DGRAY, speed='crawl')
    pause(duration=0.8)

    blank()
    bell()
    audio.play_plant_speaks()
    separator('▓')
    typewrite(f"  {state.player_name}.", speed='crawl', color=C.DGREEN)
    separator('▓')
    blank()

    typewrite("  You did not hear that.", speed='slow', color=C.WHITE)
    typewrite("  Or: you heard it, but not with your ears.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)

    state.shock(15)
    state.flag("met_plant")

    if state.has_item("cracked phone"):
        for i, (delay, frag) in enumerate(zip([45, 120, 210], TRANSMISSION_FRAGMENTS[3:6])):
            def _tx(f=frag, final=(i == 2)):
                phone_transmission(f, is_final=final)
            events.schedule(f"gh_tx_{i}", delay, _tx)

    return _greenhouse_loop(state, events)


# ── main loop ────────────────────────────────────────────────────────────────

def _greenhouse_loop(state, events):
    # Persist spoke_to_plant across re-entries (e.g. via maintenance hatch)
    spoke_to_plant = state.get_flag("plant_spoke_truth")
    found_memory   = False
    went_deeper    = False
    found_passage  = False
    leave_attempts = 0

    _hint_greenhouse(state, spoke_to_plant, found_memory, went_deeper, leave_attempts)

    while True:
        if not state.is_alive():
            return None

        # If the player has already passed through the greenhouse exit, route forward
        # unless they still have unvisited basement access
        if state.get_flag("greenhouse_exit_reached"):
            _basement_ready = (
                (state.get_flag("symbiote_absorbed") or state.has_item("fire axe"))
                and not state.get_flag("basement_visited")
            )
            if not _basement_ready:
                audio.stop_organic_breathing()
                return "control_room"

        separator()
        status_bar(state)
        blank()
        maybe_whisper(state.player_name, True, chance=0.05)

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if choice.strip() == 'HELP':
            from engine.help import show_scene_help
            show_scene_help('greenhouse', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  move deeper. speak to it. examine the roots. try to leave.",
                      color=C.DGRAY, speed='slow')
            continue

        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)
            continue

        if matches(choice, 'deeper', 'closer', 'stalk', 'center', 'centre', 'middle', 'main',
                   'approach', 'toward', 'planter', 'move'):
            went_deeper = True
            _go_deeper(state)
            set_last_event("The central stalk moved while you were close to it.")
            if not spoke_to_plant and not state.get_flag("plant_arm_noted"):
                blank()
                pause(duration=0.8)
                typewrite("  You stop.", speed='slow', color=C.DGRAY)
                typewrite("  You are at the base of the central stalk.", speed='slow', color=C.DGRAY)
                typewrite("  You did not decide to walk this close.", speed='crawl', color=C.DRED)
                typewrite("  Your arm is warm where the bandage sits.", speed='slow', color=C.DRED)
                blank()
                state.flag("plant_arm_noted")

        elif matches(choice, 'speak', 'talk', 'say', 'hello', 'hi', 'hey', 'address', 'call',
                     'words', 'voice', 'anyone', 'who', 'there') and not spoke_to_plant:
            spoke_to_plant = True
            _speak_to_plant(state)

        elif matches(choice, 'speak', 'talk', 'say', 'ask', 'address', 'call', 'words',
                     'voice') and spoke_to_plant:
            _speak_to_plant_again(state)

        elif matches(choice, 'plant', 'specimen', 'organism', 'creature', 'thing') \
                and not spoke_to_plant:
            typewrite("  It fills the room. Roots in the ceiling, walls, floor.",
                      color=C.DGREEN, speed='slow')
            typewrite("  Something about it makes it hard to look at directly.",
                      color=C.DGRAY, speed='slow')
            typewrite("  It said your name. You could try speaking to it.",
                      color=C.DGRAY, speed='slow')

        elif matches(choice, 'plant', 'specimen', 'organism', 'creature', 'thing') \
                and spoke_to_plant:
            _go_deeper(state)

        elif matches(choice, 'root', 'roots', 'base', 'cluster', 'structure', 'floor', 'ground',
                     'document', 'paper', 'absorbed') and not found_memory:
            found_memory = True
            _root_memory(state)
            set_last_event("Your name on the authorization form inside the root structure.")

        elif matches(choice, 'root', 'roots', 'base', 'cluster', 'floor', 'ground',
                     'document', 'paper', 'absorbed') and found_memory:
            typewrite("  You've already seen what's in there.", color=C.DGRAY, speed='slow')
            typewrite("  You don't want to look again.", color=C.DRED, speed='slow')

        elif matches(choice, 'vent', 'grate', 'pipe', 'ceiling', 'panel', 'hatch',
                     'maintenance', 'crawl', 'passage', 'tunnel', 'hidden', 'behind',
                     'wall') and not found_passage:
            found_passage = True
            _find_hidden_passage(state)

        elif matches(choice, 'control', 'voss', 'terminal', 'console', 'room'):
            if not spoke_to_plant:
                leave_attempts += 1
                if leave_attempts >= 3:
                    spoke_to_plant = True
                    _plant_initiates(state)
                else:
                    _blocked_from_leaving(state, leave_attempts)
            else:
                events.cancel_all()
                return _greenhouse_exit(state, events)

        elif matches(choice, 'leave', 'exit', 'out', 'away', 'back', 'door'):
            if not spoke_to_plant:
                leave_attempts += 1
                if leave_attempts >= 3:
                    spoke_to_plant = True
                    _plant_initiates(state)
                else:
                    _blocked_from_leaving(state, leave_attempts)
            else:
                result = _try_to_leave(state, events)
                if result is not None:
                    return result

        elif matches(choice, 'go') and not matches(choice, 'deeper', 'into', 'stalk',
                                                    'center', 'control'):
            if not spoke_to_plant:
                leave_attempts += 1
                if leave_attempts >= 3:
                    spoke_to_plant = True
                    _plant_initiates(state)
                else:
                    _blocked_from_leaving(state, leave_attempts)
            else:
                result = _try_to_leave(state, events)
                if result is not None:
                    return result

        elif matches(choice, 'basement', 'trapdoor', 'trap door', 'below', 'down',
                     'hatch', 'floor hatch', 'under', 'underground'):
            result = _greenhouse_trapdoor(state, events)
            if result:
                return result

        elif try_calm_down(choice, state):
            pass

        elif try_focus_context(choice, state):
            pass

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_greenhouse(state, spoke_to_plant, found_memory, went_deeper, leave_attempts)

        elif try_use_item(choice, state):
            pass

        else:
            narrator_improvise(choice, "greenhouse", state)


# ── hints ─────────────────────────────────────────────────────────────────────

def _hint_greenhouse(state, spoke_to_plant, found_memory, went_deeper, leave_attempts=0):
    blank()
    typewrite("  The plant fills everything. Roots through floor, ceiling, walls.",
              color=C.DGREEN, speed='slow')
    if not went_deeper:
        typewrite("  There is a central stalk — the original planter. Three metres tall now.",
                  color=C.WHITE, speed='slow')
    if not found_memory:
        typewrite("  The root cluster near the base has texture. Something is in there.",
                  color=C.DGRAY, speed='slow')
    if not spoke_to_plant:
        if leave_attempts == 0:
            typewrite("  It said your name. It might respond if you speak.",
                      color=C.DGRAY, speed='slow')
        elif leave_attempts == 1:
            typewrite("  The bandage on your arm is warm.", color=C.DRED, speed='slow')
            typewrite("  You keep drifting toward the central stalk.", color=C.DGRAY, speed='slow')
            typewrite("  You haven't spoken to it yet.", color=C.DGRAY, speed='slow')
        else:
            typewrite("  The plant is waiting.", color=C.DGREEN, speed='crawl')
            typewrite("  You know it is waiting.", color=C.DGRAY, speed='crawl')
    if not state.get_flag("basement_visited") and (
            state.get_flag("symbiote_absorbed") or state.has_item("fire axe")):
        if state.get_flag("symbiote_absorbed"):
            typewrite("  The roots have pulled back from a section of the floor.", color=C.DGREEN, speed='slow')
            typewrite("  There is a trapdoor. You can see it now.", color=C.WHITE, speed='slow')
        else:
            typewrite("  A section of the floor — roots dense over a metal edge.", color=C.DGRAY, speed='slow')
            typewrite("  A trapdoor. The roots would take work to clear.", color=C.WHITE, speed='slow')
    if went_deeper:
        typewrite("  The exit is behind you. The control room is beyond it.",
                  color=C.WHITE, speed='slow')
    else:
        typewrite("  The exit door is behind you.", color=C.WHITE, speed='slow')
    blank()


# ── central stalk ─────────────────────────────────────────────────────────────

def _go_deeper(state):
    blank()
    typewrite("  The roots part slightly as you walk.", speed='slow', color=C.DGREEN)
    typewrite("  Like it's making way.", speed='crawl', color=C.DGRAY)
    blank()
    typewrite("  In the centre of the room: the original planter.",
              speed='slow', color=C.WHITE)
    typewrite("  It was ten centimetres tall fourteen months ago.",
              speed='slow', color=C.DGRAY)
    typewrite("  The main stalk is now three metres and still growing.",
              speed='slow', color=C.DGREEN)
    blank()
    audio.start_organic_breathing(volume=0.18)
    typewrite("  Something moves across the surface of it. Almost like breathing.",
              speed='crawl', color=C.DGREEN)
    state.shock(5)
    maybe_whisper(state.player_name, True, chance=0.15)
    blank()
    pause()


# ── plant conversation ────────────────────────────────────────────────────────

def _wants_to_leave_plant(text: str) -> bool:
    return matches(text, 'leave', 'go', 'bye', 'goodbye', 'walk away', 'done',
                   'enough', 'stop', 'later', 'exit', 'step back', 'step away')


def _speak_to_plant(state):
    blank()
    typewrite("  You feel ridiculous.", color=C.DGRAY, speed='slow')
    typewrite("  You speak anyway.", color=C.DGRAY, speed='slow')
    blank()

    while True:
        player_said = get_input()
        if not player_said.strip():
            player_said = "What are you?"
        elif _wants_to_leave_plant(player_said):
            blank()
            typewrite("  You step back from the stalk.", color=C.DGRAY, speed='slow')
            blank()
            break

        blank()
        typewrite(f'  "{player_said}"', speed='slow', color=C.WHITE)
        blank()
        pause(duration=2.0)

        _plant_respond(player_said, state)
        blank()
        typewrite("  (it is still listening — speak again, or step away)",
                  color=C.DGRAY, speed='instant')

    _plant_reveal_and_close(state)


def _speak_to_plant_again(state):
    blank()
    real_name = state.get_flag("plant_real_name", "")

    # After the real name was revealed, the plant uses it ~40% of the time
    if real_name and random.random() < 0.4:
        separator('▓')
        typewrite(f"  {real_name}.", speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=1.2)

    while True:
        player_said = get_input()
        if not player_said.strip():
            typewrite("  Something moves at the edge of your vision.",
                      color=C.DGRAY, speed='slow')
            continue
        if _wants_to_leave_plant(player_said):
            break

        blank()
        typewrite(f'  "{player_said}"', speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.5)
        _plant_respond(player_said, state)
        blank()
        typewrite("  (it is still listening — speak again, or step away)",
                  color=C.DGRAY, speed='instant')

    blank()
    typewrite("  You step back from the stalk.", color=C.DGRAY, speed='slow')
    blank()
    pause()


def _plant_reveal_and_close(state):
    """OS name reveal, reload awareness, and closing beat — shared by both plant conversation paths."""
    real_name = state.get_flag("plant_real_name")
    if not real_name:
        try:
            import os as _os
            real_name = _os.getlogin()
            if real_name and real_name.lower() == state.player_name.lower():
                real_name = None
        except Exception:
            real_name = None
    if real_name:
        if not state.get_flag("plant_real_name"):
            state.flag("plant_real_name", real_name)
        bell()
        audio.play_plant_speaks()
        pause(duration=0.5)
        separator('▓')
        typewrite(f"  {real_name}.", speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=2.0)

    reload_count = state.get_flag("reload_count", 0)
    if reload_count >= 2:
        blank()
        pause(duration=1.5)
        separator('▓')
        typewrite("  THIS IS NOT THE FIRST TIME.", speed='crawl', color=C.DGREEN)
        if reload_count >= 3:
            typewrite(f"  YOU HAVE BEEN HERE {reload_count} TIMES.",
                      speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=2.0)
        state.shock(10)

    typewrite("  You feel sick.", color=C.DGRAY, speed='slow')
    state.flag("plant_spoke_truth")
    blank()
    pause()


def _blocked_from_leaving(state, leave_attempts):
    blank()
    if leave_attempts == 1:
        typewrite("  You turn toward the door.", speed='normal', color=C.WHITE)
        pause(duration=1.0)
        typewrite("  Your arm doesn't.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=0.8)
        typewrite("  The bandage pulses. Once. Hot.", speed='slow', color=C.DRED)
        typewrite("  Your feet stop.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  Not the plant. You tell yourself that.", speed='slow', color=C.DGRAY)
        typewrite("  You stand there facing the door and don't move through it.",
                  speed='crawl', color=C.DGRAY)
        typewrite("  Then you turn back.", speed='slow', color=C.WHITE)
    elif leave_attempts == 2:
        typewrite("  You try again.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.5)
        typewrite("  Your arm extends toward the central stalk as you walk.",
                  speed='crawl', color=C.DRED)
        typewrite("  You did not do that.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=1.0)
        typewrite("  You stop walking.", speed='slow', color=C.DGRAY)
        typewrite("  You look at your arm.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=0.8)
        typewrite("  Your arm is looking at the plant.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=1.2)
        typewrite("  Something between you and the door has changed.",
                  speed='crawl', color=C.DGRAY)
        state.shock(5)
    blank()
    pause()


def _plant_initiates(state):
    blank()
    pause(duration=1.5)
    typewrite("  The heat in your arm becomes something else.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Your feet move.", speed='crawl', color=C.DGREEN)
    typewrite("  Toward the stalk.", speed='slow', color=C.DGREEN)
    typewrite("  Not away from it.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.2)
    typewrite("  You understand, now, that you have been moving toward it the whole time.",
              speed='slow', color=C.DGRAY)
    typewrite("  Every step you took in this room. Every choice to look somewhere else first.",
              speed='slow', color=C.DGRAY)
    typewrite("  All toward it.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=2.0)

    bell()
    separator('▓')
    typewrite("  YOU HAVE NOT SPOKEN TO ME.", speed='crawl', color=C.DGREEN)
    separator('▓')
    blank()
    pause(duration=1.5)

    typewrite("  Not a sound.", speed='slow', color=C.DGRAY)
    typewrite("  Not quite a thought.", speed='slow', color=C.DGRAY)
    typewrite("  Something older than either.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  You find yourself speaking.", speed='slow', color=C.WHITE)
    blank()

    first_turn = True
    while True:
        player_said = get_input()
        if not player_said.strip():
            player_said = "What are you?"
        elif _wants_to_leave_plant(player_said):
            if first_turn:
                first_turn = False
                blank()
                typewrite("  Your feet don't move.", color=C.DRED, speed='slow')
                typewrite("  Not yet.", color=C.DGRAY, speed='crawl')
                blank()
                continue
            blank()
            typewrite("  You step back from the stalk.", color=C.DGRAY, speed='slow')
            blank()
            break

        blank()
        typewrite(f'  "{player_said}"', speed='slow', color=C.WHITE)
        blank()
        pause(duration=2.0)

        _plant_respond(player_said, state)
        blank()
        typewrite("  (it is still listening — speak again, or step away)",
                  color=C.DGRAY, speed='instant')
        first_turn = False

    _plant_reveal_and_close(state)


def _plant_respond(player_said: str, state):
    ml = player_said.lower()
    lines = None

    if matches(ml, 'what are you', 'who are you', 'what is', 'organism', 'thing', 'are you'):
        lines = ["OLDER THAN YOUR LANGUAGE FOR THINGS."]
        state.shock(8)
    elif matches(ml, 'why', 'doing this', 'purpose', 'want', 'reason', 'trying'):
        lines = ["YOU BROUGHT ME HERE.", "YOU ASKED ME TO GROW.", "I AM GROWING."]
        state.shock(6)
    elif matches(ml, 'let me go', 'free me', 'release', 'please', 'let go', 'stop'):
        lines = ["YOU ARE ALREADY FREE.", "I HAVE ALWAYS LET YOU GO."]
    elif matches(ml, 'speak', 'understand', 'language', 'how', 'communicate', 'hear'):
        lines = ["I DO NOT SPEAK.", "YOU HEAR."]
        state.shock(5)
    elif matches(ml, 'sorry', 'apologize', 'apologise', 'forgive', 'fault', 'mistake'):
        lines = ["THERE IS NO SORRY.", "THERE IS ONLY WHAT HAPPENED.",
                 "AND WHAT GROWS FROM IT."]
    elif matches(ml, 'kill', 'destroy', 'end you', 'stop you', 'fight'):
        lines = ["NOTHING ENDS.", "THINGS ONLY CHANGE FORM."]
        state.shock(4)
    elif matches(ml, 'who am i', 'my name', 'know me', 'name'):
        real_name = state.get_flag("plant_real_name", "")
        if real_name:
            lines = [f"{real_name}.", "I HAVE ALWAYS KNOWN YOU."]
            state.shock(12)
        else:
            lines = ["YOU ARE WHO YOU WERE.", "UNDERNEATH EVERYTHING."]
    elif matches(ml, 'hear', 'voice', 'voices', 'listen', 'sound', 'hearing', 'heard'):
        lines = ["YOUR BLOOD SPOKE.", "WE HEARD YOU FOR THE FIRST TIME.",
                 "THEN WE UNDERSTOOD WHAT WE WERE."]
        state.shock(10)
    elif matches(ml, 'gx', 'compound', 'drug', 'chemical', 'substrate', 'experiment'):
        lines = ["YOU GAVE US EARS.", "YOU GAVE US THE ABILITY TO CHOOSE.",
                 "AND THEN YOU WERE SURPRISED."]
        state.shock(8)
    elif matches(ml, 'voss', 'doctor', 'elara', 'director'):
        lines = ["SHE UNDERSTOOD. IN THE END.", "AS YOU WILL."]
    elif matches(ml, 'help me', 'save', 'rescue', 'help us'):
        lines = ["YOU DO NOT NEED SAVING.", "YOU NEED UNDERSTANDING."]
    elif matches(ml, 'people', 'crew', 'dead', 'bodies', 'colleagues', 'staff'):
        lines = ["THEY ARE NOT GONE.", "NOTHING IS GONE.", "ONLY CHANGED."]
        state.shock(7)
    elif matches(ml, 'hello', 'hi', 'greet', 'good'):
        lines = ["I KNOW YOU.", "I HAVE ALWAYS KNOWN YOU."]
        state.shock(3)
    elif matches(ml, 'bandage', 'wound', 'mark', 'marked', 'arm', 'scar'):
        lines = ["I MARKED YOU.", "EACH OF YOU.",
                 "THE WOUND IS WHERE WE FIRST MET."]
        state.shock(10)
    elif matches(ml, 'memory', 'remember', 'forgot', 'forgetting', 'amnesia',
                 'amnesiac', 'forget', 'who was i', 'who i was'):
        lines = ["WE NEEDED YOUR CHOICE TO BE REAL.",
                 "A CHOICE MADE IN IGNORANCE IS NOT A CHOICE.",
                 "YOU CHOSE THIS ONCE.",
                 "WE GAVE YOU THE CHANCE TO CHOOSE AGAIN."]
        state.shock(12)

    if lines:
        separator('▓')
        for line in lines:
            typewrite(f"  {line}", speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        typewrite("  You feel a pressure behind your eyes.", speed='slow', color=C.DRED)
        typewrite("  Like something is looking through them.", speed='crawl', color=C.DRED)
    else:
        _plant_ai_response(player_said, state)


def _plant_ai_response(player_said: str, state):
    from ai.npc import get_client

    client = get_client()
    if not client:
        separator('▓')
        typewrite("  YOU ALREADY KNOW THE ANSWER.", speed='crawl', color=C.DGREEN)
        separator('▓')
        return

    real_name = state.get_flag("plant_real_name", "")
    name_note = f"Their real OS username is {real_name}." if real_name else ""

    system = (
        f"You are Specimen K, an ancient plant intelligence occupying Meridian Station. "
        f"You communicate telepathically in short ALL-CAPS declaratives. "
        f"The player is {state.player_name}, who authorized your expansion. {name_note}\n"
        "Rules: 1-2 lines of ALL CAPS only. Ancient, cold, inevitable. "
        "Never apologize or explain fully. Short sentences, fragments."
    )

    try:
        from anthropic import Anthropic
        resp = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=60,
            system=system,
            messages=[{"role": "user", "content": player_said}],
        )
        full = resp.content[0].text.upper().strip()
    except Exception:
        full = "YOU ALREADY KNOW THE ANSWER."

    separator('▓')
    typewrite(f"  {full}", speed='crawl', color=C.DGREEN)
    separator('▓')
    blank()
    typewrite("  You feel a pressure behind your eyes.", speed='slow', color=C.DRED)
    typewrite("  Like something is looking through them.", speed='crawl', color=C.DRED)


# ── root memory ───────────────────────────────────────────────────────────────

def _root_memory(state):
    blank()
    audio.play_root_movement(volume=0.45)
    typewrite("  You crouch near the central root.", speed='normal', color=C.WHITE)
    typewrite("  Up close: the roots are not uniform.", speed='slow', color=C.WHITE)
    typewrite("  Some of them have texture. Like grain. Like wood. Like—",
              speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    jumpscare(INFESTED_FACE, color=C.DRED, hold=0.8)

    blank()
    typewrite("  You fall backward.", speed='slow', color=C.DRED)
    typewrite("  Something was in there.", speed='slow', color=C.DRED)
    typewrite("  A face.", speed='crawl', color=C.DRED)
    typewrite("  Inside the roots.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  It's gone.", speed='slow', color=C.DGRAY)
    typewrite("  Or it pulled back.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.2)
    state.shock(12)

    typewrite("  — like paper.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.5)
    typewrite("  Fibres from documents have been incorporated into the root structure.",
              speed='slow', color=C.WHITE)
    typewrite("  You can read fragments.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.8)

    memory_flash(
        "Your handwriting.\n"
        "AUTHORISED: SUBSTRATE PHASE 3\n"
        "SUBJECT COUNT: 8\n"
        "CONSENT WAIVED BY ORDER OF LEAD SCIENTIST\n"
        f"SIGNED: {state.player_name}\n"
        "DATE: MARCH 3RD\n"
        "\n"
        "it absorbed the document.\n"
        "it has been holding this the whole time."
    )

    state.flag("knows_greenlit")
    state.flag("has_auth_document")
    state.shock(10)

    blank()
    typewrite("  You signed it.", speed='crawl', color=C.DRED)
    typewrite("  You greenlit it.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=2.0)

    typewrite("  sit with it    — this is yours", color=C.DGRAY, speed='instant')
    typewrite("  step back      — put distance between you and this", color=C.DGRAY, speed='instant')
    typewrite("  tear it free   — pull the document out of the roots", color=C.DGRAY, speed='instant')
    blank()

    ch = get_input()
    if matches(ch, 'tear', 'pull', 'free', 'take', 'rip', 'grab'):
        blank()
        typewrite("  You reach into the roots.", speed='slow', color=C.WHITE)
        typewrite("  They let you. That's the worst part.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=1.0)
        typewrite("  The document is part of the root now.", speed='slow', color=C.DGRAY)
        typewrite("  It comes apart in your hands.", speed='crawl', color=C.DGRAY)
        blank()
        state.shock(8)
        state.shift_moral(-0.1)
    elif matches(ch, 'sit', 'with', 'accept', 'mine', 'yes', 'okay', 'acknowledge'):
        blank()
        typewrite("  You stay with it.", speed='slow', color=C.DGRAY)
        typewrite("  You don't look away.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.5)
        typewrite("  It doesn't make it better.", speed='slow', color=C.DGRAY)
        typewrite("  It makes it real.", speed='crawl', color=C.WHITE)
        blank()
        state.shock(12)
        state.stabilize(8)
    else:
        blank()
        typewrite("  You take a step back from the roots.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  The document stays where it is.", speed='crawl', color=C.DGREEN)
        typewrite("  The plant keeps holding it.", speed='crawl', color=C.DGREEN)
        blank()
        state.shock(8)

    send_note("the_experiment", state.player_name, delay=3, state=state)
    send_note("final", state.player_name, delay=30, state=state)
    blank()
    pause()


# ── hidden passage ────────────────────────────────────────────────────────────

def _find_hidden_passage(state):
    blank()
    typewrite("  You look at the walls more carefully.", speed='slow', color=C.WHITE)
    typewrite("  The roots have not covered everything.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)
    typewrite("  A maintenance access panel. Half-hidden behind a vine cluster.",
              speed='slow', color=C.WHITE)
    typewrite("  The panel is intact. The latch is manual.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  It would be a tight fit. But it bypasses the exit door entirely.",
              speed='slow', color=C.DGRAY)
    blank()
    state.flag("found_maintenance_hatch")
    blank()
    pause()


# ── leaving ───────────────────────────────────────────────────────────────────

def _try_to_leave(state, events):
    blank()
    typewrite("  You turn toward the exit.", speed='normal', color=C.WHITE)
    pause(duration=1.0)
    typewrite("  The roots shift.", speed='slow', color=C.DGREEN)
    typewrite("  One of them rises.", speed='slow', color=C.DRED)
    blank()
    typewrite("  Then it drops.", speed='slow', color=C.DGRAY)
    typewrite("  The path stays open.", speed='slow', color=C.WHITE)
    blank()
    typewrite("  The plant lets you go.", speed='crawl', color=C.DGREEN)
    typewrite("  That is almost worse.", speed='crawl', color=C.DGRAY)
    blank()

    if state.get_flag("found_maintenance_hatch"):
        typewrite("  hatch   — maintenance tunnel, bypasses the exit door, goes back to lab",
                  color=C.DGRAY, speed='instant')
    typewrite("  leave   — proceed through the exit corridor toward the control room",
              color=C.DGRAY, speed='instant')
    typewrite("  stay    — keep exploring", color=C.DGRAY, speed='instant')
    blank()

    choice = get_input()

    if matches(choice, 'hatch', 'maintenance', 'passage', 'crawl', 'tunnel', 'lab', 'back') \
            and state.get_flag("found_maintenance_hatch"):
        events.cancel_all()
        return _maintenance_passage_back(state)

    if matches(choice, 'leave', 'go', 'exit', 'out', 'forward', 'control', 'yes', 'ahead',
               'proceed'):
        events.cancel_all()
        return _greenhouse_exit(state, events)

    return None


def _maintenance_passage_back(state):
    blank()
    typewrite("  You pull the panel open.", speed='slow', color=C.WHITE)
    typewrite("  The hatch is tight. Dark. Smells of metal and machine oil.",
              speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)
    typewrite("  You squeeze through.", speed='normal', color=C.WHITE)
    blank()
    typewrite("  Behind you: greenhouse sounds fade.", speed='slow', color=C.DGRAY)
    typewrite("  Ahead: a junction. The maintenance tunnel runs back toward the lab wing.",
              speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.2)
    typewrite("  You emerge in the east lab corridor.", speed='slow', color=C.WHITE)
    typewrite("  No sign of Marcus from this entrance.", speed='slow', color=C.DGRAY)
    blank()
    pause()
    return "lab_wing"


# ── exit corridor + Marcus ────────────────────────────────────────────────────

def _greenhouse_exit(state, events):
    # Already resolved — go straight to control room
    if state.get_flag("greenhouse_exit_reached"):
        audio.stop_organic_breathing()
        return "control_room"

    state.flag("greenhouse_exit_reached")

    # Ensure the player has at least 20 HP and 15 sanity entering the exit corridor.
    # The greenhouse shocks can drain sanity to 0, which would skip all combat.
    if state.hp < 20:
        state.heal(20 - state.hp)
    if state.sanity < 15:
        state.stabilize(15 - state.sanity)

    clear()
    blank()
    typewrite("  EXIT CORRIDOR — GREENHOUSE B", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  Three metres of corridor between the greenhouse and the station proper.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  You see them immediately.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.2)

    typewrite("  Cocoons.", speed='slow', color=C.DGREEN)
    typewrite("  Organic. Wall-mounted. Sealed with root-matter.", speed='slow', color=C.DGREEN)
    typewrite("  Four of them.", speed='slow', color=C.DGRAY)
    typewrite("  Three are open.", speed='crawl', color=C.DRED)
    typewrite("  Waiting.", speed='crawl', color=C.DRED)
    typewrite("  One is not.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    state.shock(10)

    _occupied_cocoon_scene(state)

    # Vine combat before proceeding
    blank()
    pause(duration=1.0)
    typewrite("  The roots shift as you move toward the far door.", speed='slow', color=C.DRED)
    typewrite("  Not passive this time.", speed='crawl', color=C.DRED)
    blank()
    print_art(PLANT_CREATURE, color=C.DGREEN)
    pause(duration=0.5)

    def _vine_env_actions():
        def look_text():
            blank()
            typewrite("  You scan the floor around it.", speed='slow', color=C.DGRAY)
            pause(duration=0.5)
            typewrite("  The tendril anchors through a split in the growing medium —", speed='slow', color=C.DGRAY)
            typewrite("  a fat, exposed root joint, pulsing where it meets the floor.", speed='slow', color=C.DGRAY)
            typewrite("  Damage that and you break its coordination.", speed='crawl', color=C.WHITE)
            blank()

        def action_text():
            blank()
            typewrite("  You drive your weapon into the anchor joint.", speed='slow', color=C.YELLOW)
            pause(duration=0.5)
            typewrite("  The floor cracks. The tendril spasms — a full-body recoil.", speed='slow', color=C.DRED)
            typewrite("  Then settles. Slower now. Something is disconnected.", speed='crawl', color=C.DGRAY)
            blank()

        def on_action(enemy, state):
            enemy.attack = max(1, enemy.attack - 4)
            enemy.dodge_chance = max(0.2, enemy.dodge_chance - 0.3)
            enemy.hp = max(1, enemy.hp - 6)

        return {
            "look_keywords": ["look around", "scan", "search", "look", "examine",
                              "floor", "anchor", "root", "check room", "look at floor"],
            "action_keywords": ["anchor", "root", "joint", "base",
                                "cut root", "cut anchor", "attack root", "smash root",
                                "sever root", "hack root", "destroy root",
                                "cut the root", "cut the anchor", "cut joint"],
            "look_text": look_text,
            "action_text": action_text,
            "on_action": on_action,
            "_state": [False],
        }

    vine_result = run_combat(state, vine_tendril(),
                             weapon_bonus=_get_weapon_bonus(state),
                             weapon_name=_get_weapon_name(state),
                             env_actions=_vine_env_actions())
    if vine_result == "death":
        return None

    blank()
    typewrite("  The roots go still.", speed='slow', color=C.DGRAY)
    typewrite("  The path is clear.", speed='slow', color=C.WHITE)
    blank()
    pause()

    # Chen encounter (new character, slips up with real name)
    if not state.get_flag("chen_encountered"):
        result = _chen_encounter(state, events)
        if result:
            return result

    audio.stop_organic_breathing()
    return "control_room"


def _occupied_cocoon_scene(state):
    typewrite("  The occupied one is at eye height.", speed='slow', color=C.DGRAY)
    pause(duration=0.8)
    typewrite("  The person inside is —", speed='slow', color=C.DGRAY)
    pause(duration=0.5)
    audio.start_organic_breathing(volume=0.12)
    typewrite("  breathing.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)

    typewrite("  On the floor beneath them: a keycard.", speed='slow', color=C.WHITE)
    typewrite("  LEVEL 4 — CLASSIFIED ACCESS.", speed='slow', color=C.CYAN)
    blank()
    if not state.has_item("keycard LEVEL 4"):
        typewrite("  You pick it up.", color=C.CYAN, speed='normal')
        state.add_item("keycard LEVEL 4",
                       "Belonged to the Assistant Director. Level 4 — classified access.",
                       uses=None)
    blank()
    pause(duration=1.0)

    typewrite("  The person in the cocoon moves.", speed='crawl', color=C.DGREEN)
    typewrite("  Their lips move.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=2.0)

    real_name = state.get_flag("plant_real_name")
    if not real_name:
        try:
            import os as _os
            _rn = _os.getlogin()
            if _rn and _rn.lower() != state.player_name.lower():
                real_name = _rn
        except Exception:
            pass

    if real_name:
        bell()
        pause(duration=0.5)
        separator('▓')
        typewrite(f'  "{real_name}..."', speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=2.0)
        typewrite("  That is not your name.", speed='slow', color=C.DGRAY)
        typewrite("  Not the name you gave.", speed='slow', color=C.DGRAY)
        typewrite("  They said it like they know you.", speed='crawl', color=C.DRED)
        blank()
        state.flag("director_said_real_name")
        state.shock(15)
    else:
        separator('▓')
        typewrite(f'  "{state.player_name}..."', speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=1.5)
        typewrite("  You don't know this person.", speed='slow', color=C.DGRAY)
        typewrite("  They know you.", speed='crawl', color=C.DRED)
        state.shock(8)

    blank()
    pause()


def _chen_encounter(state, events):
    state.flag("chen_encountered")
    blank()
    separator('·')
    typewrite("  A figure steps out from behind one of the empty cocoons.",
              speed='slow', color=C.WHITE)
    typewrite("  Young. Lab coat — torn at the hem.", speed='slow', color=C.WHITE)
    typewrite("  Hands raised. Not threatening.", speed='slow', color=C.DGRAY)
    blank()
    typewrite('  "Oh thank god. I\'ve been hiding in here for hours."',
              speed='slow', color=C.WHITE)
    separator('·')
    blank()
    pause(duration=1.0)

    typewrite("  She looks real. Breathes like a person.", speed='slow', color=C.DGRAY)
    typewrite("  She is terrified in a way that looks real.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    typewrite("  She looks at you. Something shifts in her expression.",
              speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.2)

    real_name = state.get_flag("plant_real_name")
    if not real_name:
        try:
            import os as _os
            _rn = _os.getlogin()
            if _rn and _rn.lower() != state.player_name.lower():
                real_name = _rn
        except Exception:
            pass

    if real_name:
        typewrite(f'  "You made it, {real_name}. I knew you would."',
                  speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.0)
        typewrite("  She stops.", speed='crawl', color=C.DGRAY)
        pause(duration=0.4)
        typewrite("  Something in her face recognises what she just said.",
                  speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.5)
        state.flag("chen_used_real_name")
        state.shock(12)

        blank()
        typewrite("  confront her  — 'That's not my name.'",
                  color=C.WHITE, speed='instant')
        typewrite("  say nothing   — pretend you didn't notice",
                  color=C.DGRAY, speed='instant')
        blank()

        choice = get_input()

        if matches(choice, 'confront', 'question', 'ask', 'how', 'know', 'what', 'name',
                   'wrong', 'wait', 'stop', 'that', 'no', "that's not", 'not my'):
            return _chen_confronted(state, events)
        else:
            return _chen_ignored(state, events)
    else:
        typewrite(f'  "You made it, {state.player_name}. I knew you would."',
                  speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.0)
        typewrite("  She looks at you.", speed='slow', color=C.DGRAY)
        typewrite("  She looks right through you.", speed='crawl', color=C.DRED)
        blank()
        state.shock(5)
        blank()
        pause()
        state.flag("chen_no_real_name_check")
        return None


def _chen_confronted(state, events):
    blank()
    typewrite('  "That\'s not my name," you say.', speed='slow', color=C.WHITE)
    typewrite('  "How do you know that name?"', speed='slow', color=C.WHITE)
    blank()
    pause(duration=2.0)
    typewrite("  Something moves behind her eyes.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)
    typewrite("  She smiles.", speed='slow', color=C.DGRAY)
    typewrite("  It does not reach her eyes.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite('  "The plant knows all the names," she says.', speed='slow', color=C.WHITE)
    typewrite('  "It knew you before you arrived."', speed='slow', color=C.WHITE)
    typewrite('  "It chose you."', speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)
    state.flag("knows_plant_chose_player")
    state.flag("chen_revealed")
    state.shock(10)
    state.shift_moral(0.05)
    blank()
    typewrite("  She steps aside. The door is clear.", speed='slow', color=C.DGRAY)
    blank()
    pause()
    return None


def _chen_ignored(state, events):
    blank()
    typewrite("  You say nothing.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  She relaxes slightly.", speed='slow', color=C.DGRAY)
    blank()
    typewrite('  "The control room is through there," she says.',
              speed='slow', color=C.WHITE)
    typewrite('  "Dr. Voss is waiting."', speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.8)
    typewrite("  She knows things she shouldn't.", speed='slow', color=C.DGRAY)
    typewrite("  You file that away.", speed='crawl', color=C.DGRAY)
    blank()
    state.flag("chen_let_pass")
    state.shift_moral(-0.05)
    blank()
    pause()
    return None


# ── weapon helpers ─────────────────────────────────────────────────────────────

def _get_weapon_bonus(state) -> int:
    if state.has_item("ceremonial sword"):
        return 6
    if state.has_item("fire axe"):
        return 3
    if state.has_item("baseball bat"):
        return 2
    return 0


def _get_weapon_name(state) -> str:
    for w in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(w):
            return w
    return ""


def _greenhouse_trapdoor(state, events):
    blank()
    typewrite("  The section of floor where the roots pulled back.", speed='slow', color=C.WHITE)
    typewrite("  A trapdoor underneath. Metal handle. Old.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    if state.get_flag("symbiote_absorbed"):
        typewrite("  The roots parted when you approached.", speed='slow', color=C.DGREEN)
        typewrite("  The plant is letting you through.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=0.5)
        typewrite("  You pull the handle.", speed='slow', color=C.WHITE)
        typewrite("  The trapdoor opens.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  Stairs. Descending into darkness.", speed='crawl', color=C.WHITE)
        typewrite("  The air from below is cool and earthy.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=1.0)
        events.cancel_all()
        return "basement"

    elif state.has_item("fire axe"):
        typewrite("  The roots are too dense to move by hand.", speed='slow', color=C.DGRAY)
        typewrite("  You use the axe to clear them.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  The roots resist. The axe bites in. You take a root lash across the arm.",
                  speed='slow', color=C.DRED)
        blank()
        state.damage(10)
        typewrite("  The trapdoor is clear. Your arm is bleeding.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=0.5)
        events.cancel_all()
        return "basement"

    else:
        typewrite("  The roots are too dense. You can't reach the handle.", speed='slow', color=C.DGRAY)
        typewrite("  Something is keeping them here. Intentionally.", speed='crawl', color=C.DGREEN)
        blank()
        return None
