import time
import random
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, memory_flash, status_bar, horror_flash,
    jumpscare, big_text_flash, countdown_input,
    phone_transmission, C
)
from engine.desktop import send_note, TRANSMISSION_FRAGMENTS
from engine.combat import (
    run_combat, plant_spawn, infected_guard, dr_moran_enemy, symbiote_sequence_from_moran,
    marcus_infected, symbiote_sequence,
)
from engine.parser import (
    matches, dead_end, try_use_item, try_calm_down, try_focus_context,
    try_companion_status, crisis_intercept, is_hostile_action, npc_deflects_and_flees,
)
from ai.narrator import narrator_improvise
from assets.art import DOCUMENT, DEAD_COLLEAGUE, RUN_TEXT, MARCUS_ROOTS
from story.npcs.marcus_webb import MARCUS_WEBB
from story.npcs.jin import JIN
from ai.npc import conversation_loop


def lab_wing_scene(state, events):
    audio.play_ambient("lab_wing")
    clear()
    blank()
    typewrite("  LAB WING — EAST CORRIDOR", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  The smell hits you first.", speed='slow', color=C.DGRAY)
    typewrite("  Soil. Copper. Something sweet underneath that doesn't belong here.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  The labs are dark behind their glass panes.",
              speed='normal', color=C.WHITE)
    typewrite("  One door is ajar. Green light spills from the gap.",
              speed='slow', color=C.DGREEN)
    blank()

    if state.get_flag("yuna_accompanying"):
        typewrite("  Yuna stays close behind you, just inside the edge of the light.",
                  speed='slow', color=C.DGRAY)
        blank()

    # Schedule event: encounter with Marcus
    def _marcus_appears():
        blank()
        separator('·')
        audio.play_footsteps_approach(volume=0.65)
        pause(duration=1.0)
        typewrite("  Footsteps behind you.", color=C.DRED, speed='slow')
        typewrite("  You spin around.", color=C.WHITE, speed='normal')
        blank()
        typewrite('  A man steps into the light. Large. Methodical. A security uniform.',
                  speed='normal', color=C.WHITE)
        typewrite('  He raises a hand — not threatening. Just stopping you.',
                  speed='slow', color=C.WHITE)
        blank()
        audio.stop_footsteps()
        typewrite('  "Hey. Slow down. You shouldn\'t be here alone."',
                  speed='slow', color=C.WHITE)
        separator('·')
        blank()
        state.flag("marcus_appeared")

    events.schedule("marcus_arrives", 20, _marcus_appears)

    # Phone transmissions — only if player has the cracked phone
    if state.has_item("cracked phone"):
        for i, (delay, frag) in enumerate(zip([60, 180], TRANSMISSION_FRAGMENTS[:2])):
            def _tx(f=frag):
                phone_transmission(f)
            events.schedule(f"lab_tx_{i}", delay, _tx)

    return _lab_loop(state, events)


def _lab_loop(state, events):
    met_marcus = False
    met_jin    = False

    # Show the lab description once on arrival
    _hint_lab(state, state.get_flag("lab_journals_read"), met_marcus, met_jin)

    while True:
        found_journals = state.get_flag("lab_journals_read")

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
            show_scene_help('lab_wing', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  examine the lab. read what you find. talk to anyone here.", color=C.DGRAY, speed='slow')
            continue

        # Specific targets first
        if (matches(choice, 'green', 'glow', 'flask', 'culture', 'harlow', 'body', 'face down', 'face-down') or
                (matches(choice, 'light') and not matches(choice, 'flash', 'flicker', 'emergency')) or
                (matches(choice, 'lab') and not matches(choice, 'lab wing', 'lab coat', 'lab tech'))) and \
                not matches(choice, 'across', 'opposite', 'moran', 'marker', 'warning', 'reyes'):
            result = _green_light_room(state, events)
            if result:
                return result

        elif matches(choice, 'journal', 'book', 'notes', 'bench', 'records', 'writing', 'read',
                     'experiment', 'project', 'substrate', 'research') and not found_journals:
            _read_journals(state)

        # Archive check before "journals already read" so "records" routes correctly
        # (both flags are set together, so knows_experiment implies found_journals)
        elif matches(choice, 'archive', 'records', 'filing', 'storage room a') \
                and state.get_flag("knows_experiment"):
            events.cancel_all()
            return "archive"

        elif matches(choice, 'journal', 'book', 'notes', 'bench', 'writing', 'read',
                     'experiment', 'project', 'substrate', 'research') and found_journals:
            typewrite("  You've read what was useful.", color=C.DGRAY, speed='slow')

        elif (matches(choice, 'attack', 'hit', 'strike', 'fight', 'stab', 'swing', 'slash',
                      'cut', 'punch', 'kick', 'shoot', 'kill', 'hurt', 'lunge', 'charge')
                and matches(choice, 'marcus', 'officer', 'security', 'guard', 'man')
                and state.get_flag("marcus_appeared")
                and not (state.get_flag("marcus_dead") or state.get_flag("marcus_spared")
                         or state.get_flag("marcus_revealed"))):
            result = _attack_marcus_early(state, events)
            if result:
                return result

        elif matches(choice, 'marcus', 'officer', 'security', 'guard', 'man',
                     'hello', 'hi', 'hey', 'talk', 'stranger', 'approach', 'uniform'):
            if state.get_flag("marcus_dead"):
                typewrite("  Marcus doesn't answer. He isn't going to.", color=C.DGRAY, speed='slow')
            elif state.get_flag("marcus_spared") or state.get_flag("marcus_fled_from"):
                typewrite("  Marcus is gone from here.", color=C.DGRAY, speed='slow')
            elif not state.get_flag("marcus_appeared"):
                typewrite("  There's no one else here yet.", color=C.DGRAY, speed='slow')
            elif not met_marcus:
                met_marcus = True
                result = _meet_marcus(state, events)
                if result:
                    return result
            else:
                typewrite("  Marcus is still nearby.", color=C.DGRAY, speed='slow')

        elif is_hostile_action(choice, 'storage', 'jin') and state.get_flag("jin_sound_heard") \
                and not state.get_flag("jin_fled"):
            npc_deflects_and_flees(state, "jin", "Jin", "jin_fled")
            met_jin = True

        elif matches(choice, 'storage', 'jin', 'sound', 'noise', 'knocking', 'banging',
                     'across') \
                and state.get_flag("jin_sound_heard") and not met_jin and not state.get_flag("jin_fled"):
            met_jin = True
            result = _find_jin(state)
            if result:
                return result

        elif state.get_flag("jin_fled") and matches(choice, 'storage', 'jin'):
            typewrite("  Storage room B is empty now.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'terminal', 'computer', 'database', 'files', 'data', 'access', 'logs', 'screen'):
            _research_terminal(state)

        elif matches(choice, 'reyes', 'office', 'dr reyes', 'ajar'):
            if not state.get_flag("found_reyes_room"):
                _reyes_room(state)
            else:
                typewrite("  You've already read what was in Dr. Reyes's office.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'moran', 'do not enter', 'do not', 'smell', 'wet',
                         'opposite', 'red marker') or \
                (matches(choice, 'door', 'open', 'enter', 'ajar') and
                 not matches(choice, 'green', 'glow', 'reyes', 'nameplate', 'office')):
            if not state.get_flag("found_moran_room"):
                _moran_room(state)
            else:
                typewrite("  That door stays closed.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'call', 'shout', 'yell', 'speak', 'hello', 'hey', 'anyone', 'out there') \
                and not matches(choice, 'call it', 'call the', 'speak to terminal'):
            if state.get_flag("marcus_dead") or state.get_flag("marcus_spared") \
                    or state.get_flag("marcus_fled_from"):
                typewrite("  No one answers.", color=C.DGRAY, speed='slow')
            elif state.get_flag("marcus_appeared") and not met_marcus:
                met_marcus = True
                result = _meet_marcus(state, events)
                if result:
                    return result
            elif not state.get_flag("marcus_appeared"):
                typewrite("  Your voice carries in the empty corridor.", color=C.DGRAY, speed='slow')
                typewrite("  Somewhere ahead, something shifts.", color=C.DRED, speed='crawl')
            else:
                typewrite("  Marcus looks up.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'corridor', 'back', 'west', 'return') and not state.get_flag("marcus_revealed"):
            events.cancel_all()
            return "corridor"

        elif matches(choice, 'greenhouse', 'plant', 'east') and state.get_flag("knows_experiment"):
            if state.get_flag("marcus_inconsistency_noticed") and not state.get_flag("marcus_revealed"):
                return _leave_trigger_marcus(state, events)
            events.cancel_all()
            return "greenhouse"

        elif matches(choice, 'leave', 'go', 'exit') and state.get_flag("knows_experiment") \
                and not matches(choice, 'call', 'shout', 'yell'):
            if state.get_flag("marcus_inconsistency_noticed") and not state.get_flag("marcus_revealed"):
                return _leave_trigger_marcus(state, events)
            events.cancel_all()
            return "greenhouse"

        elif matches(choice, 'out') and not matches(choice, 'call', 'shout', 'yell') \
                and state.get_flag("knows_experiment"):
            if state.get_flag("marcus_inconsistency_noticed") and not state.get_flag("marcus_revealed"):
                return _leave_trigger_marcus(state, events)
            events.cancel_all()
            return "greenhouse"

        elif (matches(choice, 'leave', 'go', 'exit') and not state.get_flag("knows_experiment") \
                and not matches(choice, 'call', 'shout', 'yell')) or \
                (matches(choice, 'out') and not state.get_flag("knows_experiment") \
                 and not matches(choice, 'call', 'shout', 'yell')):
            typewrite("  You don't know where to go yet. There's something here you haven't found.",
                      color=C.DGRAY, speed='slow')

        elif matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif (matches(choice, 'breathe', 'calm', 'focus', 'meditate', 'ground', 'steady', 'count')
                and state.get_flag("marcus_appeared")
                and not (state.get_flag("marcus_dead") or state.get_flag("marcus_spared")
                         or state.get_flag("marcus_fled_from") or state.get_flag("marcus_revealed"))
                and random.random() < 0.20):
            result = _marcus_finds_you_breathing(state, events)
            if result:
                return result

        elif try_calm_down(choice, state):
            pass

        # Generic look → hint
        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_lab(state, found_journals, met_marcus, met_jin)

        else:
            narrator_improvise(choice, "lab_wing", state)


def _hint_lab(state, found_journals, met_marcus, met_jin):
    blank()
    typewrite("  The lab with the green glow is still open.", color=C.DGREEN, speed='slow')
    if not found_journals:
        typewrite("  There are journals on the bench. Most look standard. One doesn't.", color=C.DGRAY, speed='slow')
    if state.get_flag("marcus_appeared") and not met_marcus and not (
            state.get_flag("marcus_dead") or state.get_flag("marcus_spared")
            or state.get_flag("marcus_fled_from")):
        typewrite("  The security officer is still nearby.", color=C.WHITE, speed='slow')
    if state.get_flag("jin_sound_heard") and not met_jin and not state.get_flag("jin_fled"):
        audio.play_distant_movement()
        typewrite("  A soft sound from the storage room. Something is in there.", color=C.DRED, speed='slow')
    if not state.get_flag("found_reyes_room"):
        typewrite("  An office door is ajar. DR. C. REYES on the nameplate.", color=C.DGRAY, speed='slow')
    if not state.get_flag("found_moran_room"):
        typewrite("  A door across the hall. DO NOT ENTER, written in red marker.", color=C.DRED, speed='slow')
    typewrite("  A data terminal at the end of the corridor. Screen still on.", color=C.WHITE, speed='slow')
    if state.get_flag("knows_experiment"):
        typewrite("  Greenhouse B is east.", color=C.DGREEN, speed='slow')
        typewrite("  An archive room off the main corridor. Research records.", color=C.DGRAY, speed='slow')
    blank()


def _green_light_room(state, events):
    if state.get_flag("harlow_room_visited"):
        blank()
        typewrite("  The lab with the green light. The body is still there.",
                  color=C.DGRAY, speed='slow')
        typewrite("  There's nothing else to find.", color=C.DGRAY, speed='slow')
        blank()
        pause()
        return None

    blank()
    typewrite("  You push the door open.", speed='normal', color=C.WHITE)
    pause(duration=0.8)
    typewrite("  A lab. Overturned stools. Broken equipment.",
              speed='normal', color=C.WHITE)
    typewrite("  The green light comes from a culture flask on the bench.",
              speed='slow', color=C.WHITE)
    typewrite("  Something is growing in it that was not there a week ago.",
              speed='crawl', color=C.DGREEN)
    blank()
    typewrite("  On the floor: a body.", speed='slow', color=C.DRED)
    typewrite("  Face-down. Lab coat. You don't want to look at the face.",
              speed='slow', color=C.DGRAY)
    blank()

    typewrite("  Do you turn the body over?  [Y/N]", color=C.WHITE, speed='instant')
    choice = get_input()

    if choice.strip().upper() == 'Y' or matches(choice, 'yes', 'yeah', 'sure', 'turn', 'flip', 'look', 'check', 'okay', 'ok'):
        blank()
        typewrite("  You turn it over.", speed='slow', color=C.WHITE)
        pause(duration=1.5)
        horror_flash("DR. P. HARLOW.")
        pause(duration=0.6)
        typewrite("  A man. Fifties. You don't recognise him.", speed='normal', color=C.WHITE)
        typewrite("  His ID badge: DR. P. HARLOW. RESEARCH ASSOCIATE.",
                  speed='slow', color=C.WHITE)
        typewrite("  He has been dead for several days.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  Under him: a keycard. LEVEL 3 ACCESS.", color=C.CYAN, speed='normal')
        state.add_item("keycard LEVEL 3", "Belonged to Dr. Harlow. Level 3 access.")
        state.flag("harlow_room_visited")
        state.shock(5)

        # Trigger Jin sound
        if not state.get_flag("jin_sound_heard"):
            blank()
            pause(duration=1.0)
            audio.play_distant_movement()
            typewrite("  Something moves in the storage room across the hall.",
                      speed='slow', color=C.DRED)
            typewrite("  A soft sound. Like someone trying very hard to be quiet.",
                      speed='crawl', color=C.DRED)
            state.flag("jin_sound_heard")

    else:
        typewrite("  You leave it face-down.", speed='slow', color=C.DGRAY)
        typewrite("  Some things don't need to be known.", speed='crawl', color=C.DGRAY)
        state.shift_moral(-0.05)
        state.flag("harlow_room_visited")

    blank()
    pause()
    _green_light_explore(state)
    return None


def _green_light_explore(state):
    while True:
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
            blank()
            typewrite("  You are in the lab with the green light.", color=C.DGRAY, speed='slow')
            typewrite("  examine the body. look at the culture flask. check the equipment.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Type 'leave' or 'back' to return to the corridor.", color=C.DGRAY, speed='slow')
            blank()
            continue

        if matches(choice, 'help', 'hint'):
            blank()
            typewrite("  examine the body. look at the culture flask. check the equipment.",
                      color=C.DGRAY, speed='slow')
            typewrite("  The way back is the corridor.", color=C.WHITE, speed='slow')
            blank()
            continue

        if matches(choice, 'leave', 'exit', 'go', 'back', 'out', 'return', 'corridor', 'door'):
            blank()
            typewrite("  You step back into the corridor.", color=C.DGRAY, speed='slow')
            blank()
            return

        elif matches(choice, 'look', 'examine', 'search', 'around', 'room', 'where', 'survey'):
            blank()
            typewrite("  A lab. Overturned stools. Broken equipment on the bench.",
                      color=C.DGRAY, speed='slow')
            typewrite("  The green glow from the culture flask on the bench.",
                      color=C.DGREEN, speed='slow')
            typewrite("  Dr. Harlow's body on the floor.", color=C.DRED, speed='slow')
            typewrite("  The way back is the corridor door.", color=C.WHITE, speed='slow')
            blank()

        elif matches(choice, 'body', 'harlow', 'corpse', 'face', 'dead', 'dr p'):
            blank()
            typewrite("  Dr. P. Harlow. Research Associate.", color=C.DGRAY, speed='slow')
            typewrite("  Dead for several days.", color=C.DGRAY, speed='slow')
            typewrite("  There's nothing more to learn from looking.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'flask', 'culture', 'green', 'glow', 'growing', 'specimen', 'light'):
            blank()
            typewrite("  The culture flask glows from the inside.", color=C.DGREEN, speed='slow')
            typewrite("  Whatever is growing in it wasn't there a week ago.", color=C.DGRAY, speed='slow')
            typewrite("  You don't touch it.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'stool', 'bench', 'equipment', 'glass', 'broken', 'overturned'):
            blank()
            typewrite("  Overturned in a hurry, or methodically. Hard to tell.", color=C.DGRAY, speed='slow')
            typewrite("  Nothing salvageable here.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'keycard', 'card', 'level 3', 'harlow card'):
            blank()
            if state.has_item("keycard LEVEL 3"):
                typewrite("  You already have it.", color=C.DGRAY, speed='slow')
            else:
                typewrite("  You turned the body over and took it.", color=C.DGRAY, speed='slow')
                typewrite("  Or you didn't look.", color=C.DGRAY, speed='slow')
            blank()

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        else:
            narrator_improvise(choice, "lab_wing", state)


def _read_journals(state):
    blank()
    typewrite("  Lab journals. Dozens of them.", speed='normal', color=C.WHITE)
    typewrite("  Most are standard research notes — plant biology, growth rates, cellular analysis.",
              speed='normal', color=C.WHITE)
    blank()
    typewrite("  One journal is different.", speed='slow', color=C.WHITE)
    typewrite("  The cover has been stripped off. The entries switch from science to something else.",
              speed='slow', color=C.WHITE)
    blank()
    separator('·')
    typewrite("  [Week 34]", color=C.DCYAN, speed='instant')
    typewrite("  'Compound GX-7 synthesis complete. Station Director confirmed Phase 3 ready.'",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  [Week 35]", color=C.DCYAN, speed='instant')
    typewrite("  'Delivery to ventilation and water supply complete as of Monday.",
              speed='slow', color=C.DGRAY)
    typewrite("   Initial behavioral markers observed in subjects — increased compliance,",
              speed='slow', color=C.DGRAY)
    typewrite("   reduced conflict. Results consistent with projections.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  [Week 36, final entry, handwriting changes]", color=C.DCYAN, speed='instant')
    typewrite("  'Something is wrong. The compound is wrong.",
              speed='crawl', color=C.YELLOW)
    typewrite("   The plant is not passive. The plant has been using us.",
              speed='crawl', color=C.YELLOW)
    typewrite("   We delivered its spores into every body in this station.",
              speed='crawl', color=C.YELLOW)
    typewrite("   Oh god. We—'", speed='crawl', color=C.YELLOW)
    typewrite("   [entry ends]", color=C.DGRAY, speed='instant')
    separator('·')
    blank()

    state.flag("knows_experiment")
    state.flag("lab_journals_read")
    state.shock(10)

    audio.play_memory_flash()
    memory_flash(
        "A conference room.\n"
        "You're presenting. Slides. Graphs. Clean data.\n"
        "Everyone is nodding.\n"
        "Someone asks about the ethics board.\n"
        "You say: 'It's been handled.'\n"
        "You believe it."
    )

    blank()
    typewrite("  You know this project.", speed='slow', color=C.DRED)
    typewrite("  You don't remember it — but you know it.", speed='crawl', color=C.DRED)
    blank()
    pause()


def _marcus_early_combat(state, fled_text: str):
    """Shared resolver for any early confrontation with Marcus (player-initiated
    attack or him catching the player making noise). He was always infected —
    this reuses his real combat stat block instead of inventing a 'human' one.
    Sets marcus_dead/marcus_spared/marcus_fled_from + marcus_revealed/marcus_gone
    in every outcome, which moots the lab wing's later inconsistency/chase arc
    and skips his scripted control-room door ambush (see control_room.py)."""
    weapon_name = ""
    weapon_bonus = 0
    for w in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(w):
            weapon_name = w
            weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[w]
            break

    result = run_combat(state, marcus_infected(), weapon_bonus=weapon_bonus, weapon_name=weapon_name)

    if result == "death":
        return None

    if result == "win":
        blank()
        typewrite("  Marcus drops.", speed='slow', color=C.WHITE)
        pause(duration=1.0)
        typewrite("  He says something as he goes down.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        separator('▓')
        typewrite('  "I\'m sorry."', speed='crawl', color=C.WHITE)
        separator('▓')
        blank()
        pause(duration=1.5)

        if not state.get_flag("symbiote_absorbed"):
            symbiote_sequence(state)
        else:
            blank()
            typewrite("  Something stirs in your arm.", speed='slow', color=C.DGREEN)
            typewrite("  The wound where Marcus falls has the same quality of warmth.",
                      speed='slow', color=C.DGREEN)
            blank()
            pause(duration=1.0)

        blank()
        typewrite("  He is not dead. He's down.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  kill him  — end this now", color=C.DRED, speed='instant')
        typewrite("  leave him — walk away", color=C.DGRAY, speed='instant')
        blank()

        kill_choice = get_input()
        if matches(kill_choice, 'kill', 'end', 'finish', 'yes', 'do it', 'eliminate', 'now'):
            blank()
            typewrite("  You do it.", speed='crawl', color=C.DRED)
            blank()
            state.shift_moral(-0.2)
            state.flag("marcus_dead")
        else:
            blank()
            typewrite("  You leave him on the floor.", speed='slow', color=C.DGRAY)
            blank()
            state.shift_moral(0.1)
            state.flag("marcus_spared")
        state.flag("marcus_revealed")
        state.flag("marcus_gone")
        blank()
        pause()
        return None

    if result == "flee":
        blank()
        typewrite(f"  {fled_text}", speed='normal', color=C.WHITE)
        state.flag("marcus_fled_from")
        state.flag("marcus_revealed")
        state.flag("marcus_gone")
        blank()
        pause()
        return None

    return None


def _marcus_finds_you_breathing(state, events):
    """A breathing/calm-down exercise makes just enough sound to draw Marcus in.
    He doesn't bother pretending this time."""
    blank()
    typewrite("  You hear yourself breathing before you notice you'd stopped trying to be quiet.",
              speed='slow', color=C.DGRAY)
    pause(duration=0.8)
    typewrite("  Footsteps. Already close.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.0)
    typewrite("  Marcus rounds the corner.", speed='normal', color=C.WHITE)
    typewrite("  He isn't pretending to be calm about this one.", speed='slow', color=C.DRED)
    blank()
    pause(duration=1.0)

    return _marcus_early_combat(state, "You break away. He lets you, for now.")


def _attack_marcus_early(state, events):
    """Unprovoked attack on Marcus, before the story would normally reveal him."""
    blank()
    typewrite("  You go for him before he can react.", speed='normal', color=C.WHITE)
    pause(duration=0.8)
    typewrite("  He doesn't look surprised.", speed='slow', color=C.DGRAY)
    typewrite("  He looks like he's been waiting for this.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.0)

    return _marcus_early_combat(state, "You break off. He doesn't chase — not yet.")


def _meet_marcus(state, events):
    blank()
    typewrite("  The security officer is standing at the lab entrance.",
              speed='normal', color=C.WHITE)
    typewrite("  He nods when he sees you're not running.", speed='slow', color=C.DGRAY)
    blank()

    reload_count = state.get_flag("reload_count", 0)

    if reload_count == 1:
        # He almost knows. Can't place it.
        pause(duration=1.5)
        typewrite("  He looks at you a moment too long.", speed='slow', color=C.DGRAY)
        blank()
        typewrite('  "Didn\'t I — have we already—"', speed='crawl', color=C.WHITE)
        pause(duration=1.2)
        typewrite("  He shakes his head. Clears his throat.", speed='slow', color=C.DGRAY)
        typewrite('  "Ignore me. Memory\'s been strange here."', speed='slow', color=C.DGRAY)
        blank()
        state.shock(5)

    elif reload_count == 2:
        # He names it.
        pause(duration=2.0)
        typewrite("  Marcus does not greet you.", speed='slow', color=C.DGRAY)
        typewrite("  He just looks at you.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.5)
        separator('▓')
        typewrite('  "How many times."', speed='crawl', color=C.WHITE)
        typewrite("  It is not a question.", speed='slow', color=C.DGRAY)
        separator('▓')
        blank()
        pause(duration=1.2)
        typewrite("  Then he blinks. Normal again.", speed='slow', color=C.DGRAY)
        typewrite('  "Sorry. I — sorry. Something\'s wrong with me today."',
                  speed='slow', color=C.DGRAY)
        blank()
        state.shock(12)

    elif reload_count >= 3:
        # He has been counting.
        blank()
        pause(duration=2.5)
        typewrite("  Marcus is already facing you when you turn.", speed='slow', color=C.DGRAY)
        typewrite("  He has been facing you.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.8)
        separator('▓')
        typewrite(f"  \"I count {reload_count}.\"", speed='crawl', color=C.WHITE)
        separator('▓')
        blank()
        pause(duration=2.0)
        typewrite("  He says nothing else.", speed='slow', color=C.DGRAY)
        typewrite("  He continues the conversation as if he said nothing.",
                  speed='slow', color=C.DGRAY)
        blank()
        state.shock(18)
        state.flag("marcus_knows_reloads")

    conversation_loop(MARCUS_WEBB, state)

    # After enough exchanges the inconsistency surfaces — Marcus references
    # events from 3 days ago as if they happened this morning.
    if not state.get_flag("marcus_inconsistency_noticed"):
        history = state.conversations.get("marcus_webb", [])
        n_exchanges = len([m for m in history if m["role"] == "user"])
        if n_exchanges >= 3:
            state.flag("marcus_inconsistency_noticed")
            send_note("they_lie", state.player_name, delay=45, state=state)
            blank()
            pause(duration=1.0)
            typewrite("  Marcus says something odd.", speed='slow', color=C.DGRAY)
            typewrite('  He mentions "this morning" — but the thing he describes happened three days ago.',
                      speed='slow', color=C.DGRAY)
            typewrite("  You almost correct him.", speed='slow', color=C.DGRAY)
            typewrite("  Something stops you.", speed='crawl', color=C.DRED)
            blank()
            pause(duration=0.8)
            typewrite("  Something else.", speed='crawl', color=C.DGRAY)
            typewrite("  He has been talking about the station for ten minutes.", speed='slow', color=C.DGRAY)
            typewrite("  He has not once mentioned the greenhouse.", speed='crawl', color=C.DRED)
            blank()
            state.shock(3)

    blank()
    pause()
    return None


def _leave_trigger_marcus(state, events):
    blank()
    typewrite("  You go to say goodbye to Marcus.", speed='slow', color=C.WHITE)
    pause(duration=1.5)
    typewrite("  He stops.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    return _marcus_breaks(state, events)


def _marcus_breaks(state, events):
    blank()
    typewrite("  Marcus stops mid-sentence.", speed='crawl', color=C.WHITE)
    pause(duration=1.5)
    typewrite("  Not 'stops talking'.", speed='slow', color=C.DGRAY)
    typewrite("  Stops.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.2)

    typewrite("  His head tilts.", speed='crawl', color=C.DRED)
    pause(duration=1.0)
    typewrite("  Wrong.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  His face is doing something wrong.", speed='crawl', color=C.DRED)
    typewrite("  It is not pain.", speed='slow', color=C.DGRAY)
    typewrite("  It is not fear.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.5)

    from engine.display import clear, print_art
    clear()
    blank(2)
    print_art(MARCUS_ROOTS, color=C.DGREEN)
    blank()
    pause(duration=2.5)
    typewrite("  He has been here the whole time.", color=C.DGRAY, speed='crawl')
    blank()
    pause(duration=1.5)

    state.shock(25)
    state.flag("marcus_revealed")
    state.flag("marcus_face_seen")

    return _chase_sequence(state, events)


def _chase_sequence(state, events):
    events.cancel_all()

    big_text_flash(RUN_TEXT, color=C.RED, flashes=2)

    prompts = [
        {
            "lines": [
                "  EAST CORRIDOR — SPLIT AHEAD.",
                "  HE IS CLOSE.",
            ],
            "cue":    "LEFT passage  or  RIGHT passage  [L / R]",
            "valid":  ('l', 'r'),
            "timeout": 10,
            "miss":  "  Something catches your shoulder. You tear free.",
            "dmg":   15,
        },
        {
            "lines": [
                "  LAB BENCH — IN THE WAY.",
                "  STEEL. CLUTTERED. HEAVY.",
            ],
            "cue":    "Vault it?  [Y / N]",
            "valid":  ('y', 'n'),
            "timeout": 10,
            "miss":  "  The corner catches your side. You keep moving.",
            "dmg":   10,
        },
        {
            "lines": [
                "  GREENHOUSE DOOR — AHEAD.",
                "  IT'S OPEN.",
            ],
            "cue":    "Get inside and pull it shut  [Y]",
            "valid":  ('y',),
            "timeout": 10,
            "miss":  "  His hand gets through. Fingers like roots. You pull.",
            "dmg":   12,
        },
    ]

    audio.play_footsteps_run()
    for p in prompts:
        clear()
        blank(2)
        separator('═', color=C.DRED)
        for line in p["lines"]:
            typewrite(line, color=C.DRED, speed='instant')
        separator('═', color=C.DRED)
        blank()

        choice = countdown_input(p["cue"], timeout=p["timeout"])

        if choice is None or choice.lower() not in p["valid"]:
            horror_flash(p["miss"])
            state.damage(p["dmg"])
            if not state.is_alive():
                return None
        else:
            typewrite("  You move.", color=C.WHITE, speed='instant')

    # Made it
    clear()
    blank(2)
    separator('═', color=C.DRED)
    audio.stop_footsteps()
    audio.play_door_slam()
    typewrite("  THE DOOR SLAMS SHUT.", color=C.DRED, speed='instant')
    separator('═', color=C.DRED)
    blank()
    pause(duration=2.0)
    typewrite("  Silence.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite("  You are in the greenhouse.", speed='slow', color=C.DGREEN)
    typewrite("  You did not choose to come here.", speed='crawl', color=C.DGRAY)
    blank()
    pause()

    return "greenhouse"


def _find_jin(state):
    blank()
    typewrite("  Storage room B.", speed='normal', color=C.WHITE)
    audio.play_door_knock()
    typewrite("  You knock gently.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  Silence.", color=C.DGRAY, speed='crawl')
    pause(duration=2.0)
    typewrite('  "...don\'t come in please"', speed='slow', color=C.WHITE)
    blank()
    blank()
    choice = get_input()

    if is_hostile_action(choice, 'jin', 'him', 'door'):
        npc_deflects_and_flees(state, "jin", "Jin", "jin_fled")
        return None

    if matches(choice, 'leave', 'respect', 'back', 'away', 'no', 'outside', 'walk away'):
        typewrite("  You back away.", speed='slow', color=C.DGRAY)
        typewrite("  You tell yourself you'll come back.", speed='slow', color=C.DGRAY)
        state.shift_moral(-0.05)
        blank()
        pause()
        return None

    else:
        blank()
        typewrite('  "I\'m not going to hurt you. I just woke up. I don\'t know anything.",',
                  speed='slow', color=C.WHITE)
        blank()
        pause(duration=2.0)
        audio.play_door_creak()
        typewrite("  The door opens three centimetres.", speed='slow', color=C.DGRAY)
        typewrite("  An eye. Young. Red-rimmed.", speed='slow', color=C.WHITE)
        blank()
        typewrite('  "You\'re her," the voice says.', speed='slow', color=C.WHITE)
        typewrite('  "You\'re really her."', speed='crawl', color=C.WHITE)
        blank()
        pause(duration=1.0)
        typewrite("  He opens the door.", speed='slow', color=C.DGRAY)
        typewrite("  He is holding his left arm against his chest.",
                  speed='slow', color=C.WHITE)
        typewrite("  There is a bandage. Poorly applied. Something wet underneath.",
                  speed='slow', color=C.WHITE)
        blank()

        if not state.has_item("sedative"):
            pause(duration=0.8)
            typewrite("  He doesn't look at you while he talks.",
                      speed='slow', color=C.DGRAY)
            typewrite("  He reaches behind him. Holds something out.",
                      speed='slow', color=C.DGRAY)
            blank()
            typewrite('  "Take this. I had two."', speed='slow', color=C.WHITE)
            typewrite('  He doesn\'t say what happened to the other one.',
                      speed='crawl', color=C.DGRAY)
            blank()
            state.add_item(
                "sedative",
                "Passed to you by Jin. Label: SUBJECT PROTOCOL — ANXIETY RESPONSE. Stabilises sanity.",
                uses=1,
            )
            state.flag("jin_gave_sedative")
            typewrite("  You take it.", color=C.CYAN, speed='normal')
            blank()

        state.shift_moral(0.1)
        state.gain_trust("jin", 1)

        conversation_loop(JIN, state)

        # Name reveal gates on trust level.
        # Trust 3: Jin was in the room when she signed. He watches her face when he says the name.
        # Trust 2: He knows who she is but isn't ready to say it yet.
        if state.trust("jin") >= 3:
            blank()
            pause(duration=1.0)
            typewrite("  Jin looks at his hands for a long time.", speed='slow', color=C.DGRAY)
            typewrite('  "Your name," he says slowly, "is—"', speed='slow', color=C.WHITE)
            blank()
            typewrite(f'  "{state.player_name}."', speed='crawl', color=C.CYAN)
            blank()
            pause(duration=1.0)
            typewrite("  He watches your face when he says it.", speed='slow', color=C.DGRAY)
            typewrite("  Very carefully.", speed='crawl', color=C.DGRAY)
            blank()
            typewrite("  Something moves in your chest. Not memory. Recognition.",
                      speed='slow', color=C.DGRAY)
            typewrite("  Like hearing a word in a language you forgot you spoke.",
                      speed='slow', color=C.DGRAY)
            blank()
            state.flag("knows_own_name")
            state.flag("jin_revealed_name")

            # Trigger desktop note
            send_note("the_experiment", state.player_name, delay=5, state=state)

        elif state.trust("jin") >= 2:
            blank()
            pause(duration=1.0)
            typewrite("  Jin looks at his hands.", speed='slow', color=C.DGRAY)
            typewrite("  He starts to say something. Stops.", speed='slow', color=C.DGRAY)
            blank()
            pause(duration=1.2)
            typewrite('  "I know who you are," he says. "I just—"', speed='slow', color=C.WHITE)
            blank()
            pause(duration=1.5)
            typewrite("  He doesn't finish.", speed='crawl', color=C.DGRAY)
            typewrite("  He looks at you like he's deciding what it would cost.",
                      speed='slow', color=C.DGRAY)
            blank()

        blank()
        pause()

        # After Jin — push toward the document and greenhouse
        if state.get_flag("knows_experiment"):
            blank()
            typewrite("  Jin glances toward the locked office at the end of the hall.",
                      speed='slow', color=C.DGRAY)
            typewrite('  "There\'s a file cabinet in the director\'s office.',
                      speed='slow', color=C.WHITE)
            typewrite('   I think it has... the form. The authorization form.',
                      speed='slow', color=C.WHITE)
            typewrite('   Level 3 keycard opens it."', speed='slow', color=C.WHITE)
            blank()
            state.flag("knows_auth_location")

        return None


# ── research terminal ─────────────────────────────────────────────────────────

def _terminal_print_menu():
    blank()
    typewrite("  Available files:", color=C.WHITE, speed='instant')
    blank()
    typewrite("  1. SUBSTRATE — Project Overview", color=C.DGRAY, speed='instant')
    typewrite("  2. SUBSTRATE — Subject Registry", color=C.DGRAY, speed='instant')
    typewrite("  3. Specimen K Behavioral Log #GK-7 (filed, no response)", color=C.DGRAY, speed='instant')
    typewrite("  4. GX-7 Synthesis Record", color=C.DGRAY, speed='instant')
    blank()
    typewrite("  Enter file number, or type 'leave' to exit.", color=C.DGRAY, speed='instant')
    blank()


def _research_terminal(state):
    blank()
    typewrite("  A wall-mounted terminal. Screen still powered — emergency battery.",
              speed='slow', color=C.WHITE)
    blank()

    if not state.has_item("keycard LEVEL 3") and not state.has_item("keycard LEVEL 4"):
        typewrite("  MERIDIAN INTERNAL DATABASE — ACCESS DENIED", color=C.DRED, speed='instant')
        typewrite("  LEVEL 3 CLEARANCE REQUIRED", color=C.DRED, speed='instant')
        typewrite("  Your keycard won't open this.", color=C.DGRAY, speed='slow')
        blank()
        return

    typewrite("  MERIDIAN INTERNAL DATABASE — ACCESS GRANTED (LEVEL 3)", color=C.DGREEN, speed='instant')
    blank()
    pause(duration=0.5)
    _terminal_print_menu()

    while True:
        choice = get_input()
        if not choice or matches(choice, 'leave', 'exit', 'back', 'close', 'quit', 'done'):
            break

        if '1' in choice or matches(choice, 'overview', 'project', 'substrate'):
            _terminal_substrate_overview(state)
        elif '2' in choice or matches(choice, 'subject', 'registry', 'list', 'names', 'people'):
            _terminal_subject_registry(state)
        elif '3' in choice or matches(choice, 'behavioral', 'gk', 'jin', 'log', 'specimen', 'voice', 'report'):
            _terminal_jin_report(state)
        elif '4' in choice or matches(choice, 'synthesis', 'gx', 'compound', 'chemical'):
            _terminal_gx7_record(state)
        else:
            typewrite("  File not found.", color=C.DGRAY, speed='instant')

        _terminal_print_menu()

    blank()
    pause()


def _terminal_substrate_overview(state):
    separator('─')
    typewrite("  SUBSTRATE: PROJECT OVERVIEW — CLASSIFIED", color=C.DCYAN, speed='instant')
    separator('─')
    blank()
    typewrite("  Phase 3 — Human Behavioural Modification Study", color=C.WHITE, speed='slow')
    blank()
    typewrite("  Compound:            GX-7", color=C.DGRAY, speed='instant')
    typewrite("  Derived from:        Specimen K mycelial secretion", color=C.DGRAY, speed='instant')
    typewrite("  Delivery:            Station water and air supply (3-week saturation)", color=C.DGRAY, speed='instant')
    typewrite("  Duration:            21 days", color=C.DGRAY, speed='instant')
    typewrite("  Subject count:       8", color=C.DGRAY, speed='instant')
    typewrite("  Consent obtained:    0", color=C.DRED, speed='instant')
    typewrite("  Ethics board:        WAIVED BY DIRECTIVE", color=C.DRED, speed='instant')
    blank()
    typewrite("  Objective: test whether mycotoxin exposure could induce sustained",
              color=C.DGRAY, speed='instant')
    typewrite("  increases in compliance and cooperative behaviour in human subjects.",
              color=C.DGRAY, speed='instant')
    blank()
    typewrite("  Authorised by: Dr. E. Voss, Station Director", color=C.DGRAY, speed='instant')
    typewrite(f"  Co-signed:     {state.player_name}, Lead Scientist", color=C.DRED, speed='slow')
    blank()
    typewrite("  Date: March 3rd", color=C.DGRAY, speed='instant')
    separator('─')
    blank()
    state.flag("knows_greenlit")
    state.flag("has_auth_document")
    state.shock(10)
    blank()

    if state.get_flag("yuna_accompanying") and not state.get_flag("yuna_confronted_registry"):
        typewrite("  Yuna is beside you.", color=C.DGRAY, speed='slow')
        typewrite("  [C] Show her the registry, or press ENTER to continue.", color=C.DGRAY, speed='instant')
        show_choice = get_input()
        if matches(show_choice, 'c', 'show', 'yuna', 'yes', 'registry'):
            _show_registry_to_yuna(state)

    pause()


def _show_registry_to_yuna(state):
    from ai.npc import conversation_loop
    from story.npcs.yuna_park import YUNA_PARK

    blank()
    typewrite("  You hold out the terminal display. Subject 74. PARK, Y. INTEGRATED.",
              color=C.WHITE, speed='slow')
    blank()
    pause(duration=1.5)
    typewrite("  She reads it.", color=C.DGRAY, speed='slow')
    typewrite("  She is very still.", color=C.DGRAY, speed='slow')
    blank()
    pause(duration=2.0)
    typewrite('  "I know," she says.', color=C.WHITE, speed='crawl')
    blank()
    pause(duration=1.0)
    typewrite('  "I think I\'ve known for about four days."', color=C.WHITE, speed='slow')
    typewrite('  "I keep — I keep feeling something like being held."', color=C.WHITE, speed='slow')
    typewrite('  "I thought it was shock. I thought I was dissociating."', color=C.WHITE, speed='slow')
    blank()
    typewrite("  She looks at her hands.", color=C.DGRAY, speed='slow')
    blank()
    pause(duration=1.0)
    typewrite('  "Am I still me?"', color=C.WHITE, speed='crawl')
    blank()

    state.flag("yuna_confronted_registry")
    state.gain_trust("yuna_park", 1)
    state.shock(8)

    conversation_loop(YUNA_PARK, state)

    if state.trust("yuna_park") >= 3 and not state.get_flag("yuna_fought_integration"):
        blank()
        pause(duration=0.8)
        typewrite('  "I\'m not going to let it win," Yuna says.', color=C.WHITE, speed='slow')
        typewrite('  "I don\'t know if I can stop it. But I\'m going to try."', color=C.WHITE, speed='slow')
        blank()
        state.flag("yuna_fought_integration")

    if state.get_flag("yuna_file_read") and not state.get_flag("yuna_told_week4"):
        blank()
        typewrite("  You remember the file. Autonomy Index: 61 at Week 4.", color=C.DGRAY, speed='slow')
        typewrite("  You tell her.", color=C.DGRAY, speed='slow')
        blank()
        pause(duration=1.0)
        typewrite('  "61. I remember that week. I thought I was finally sleeping well."',
                  color=C.WHITE, speed='slow')
        blank()
        pause(duration=1.5)
        typewrite('  "What was the number at Week 1?"', color=C.WHITE, speed='slow')
        typewrite("  She doesn't wait for the answer.", color=C.DGRAY, speed='slow')
        blank()
        state.flag("yuna_told_week4")

    blank()
    pause()


def _terminal_subject_registry(state):
    separator('─')
    typewrite("  SUBSTRATE: SUBJECT REGISTRY — CLASSIFIED", color=C.DCYAN, speed='instant')
    separator('─')
    blank()
    subjects = [
        ("SUBJECT 70", "VOSS, E.",         "INTEGRATED — VOLUNTARY"),
        ("SUBJECT 71", "HARLOW, P.",        "DECEASED — Day 2"),
        ("SUBJECT 72", "WEBB, M.",          "DECEASED — RECONSTRUCTED"),
        ("SUBJECT 73", "JIN",               "UNCONTROLLED — LOCATION UNKNOWN"),
        ("SUBJECT 74", "PARK, Y.",          "INTEGRATED"),
        ("SUBJECT 75", "REYES, C.",         "STATUS UNKNOWN"),
        ("SUBJECT 76", "MORAN, D.",         "STATUS UNKNOWN"),
        ("SUBJECT 77", state.player_name,   "AMNESIAC — ACTIVE"),
    ]

    for sub, name, status in subjects:
        if "77" in sub:
            color = C.DRED
        elif "DECEASED" in status:
            color = C.DRED
        elif "INTEGRATED" in status:
            color = C.DGREEN
        elif "UNCONTROLLED" in status:
            color = C.YELLOW
        else:
            color = C.DGRAY
        typewrite(f"  {sub:<12} | {name:<22} | {status}", color=color, speed='instant')

    blank()
    pause(duration=1.0)
    separator('─')
    typewrite("  Subject 77.", speed='crawl', color=C.DRED)
    typewrite(f"  {state.player_name}.", speed='crawl', color=C.DRED)
    typewrite("  You are on this list.", speed='crawl', color=C.DRED)
    typewrite("  You are the one who put yourself on it.", speed='crawl', color=C.DGRAY)
    separator('─')
    blank()
    state.shock(15)
    blank()
    pause()


def _terminal_jin_report(state):
    separator('─')
    typewrite("  FILED REPORT: #GK-7-RESPONSE", color=C.DCYAN, speed='instant')
    typewrite("  Filed by: Lab Tech, Jin (Subject 73)", color=C.DGRAY, speed='instant')
    typewrite("  Date: [6 weeks prior to incident]", color=C.DGRAY, speed='instant')
    typewrite("  Status: NO SENIOR RESPONSE LOGGED", color=C.DRED, speed='instant')
    separator('─')
    blank()
    typewrite("  'Behavioural anomaly — Specimen K.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  'Plant is responding to ambient voice patterns. Not movement, not light.",
              speed='slow', color=C.DGRAY)
    typewrite("   The orientation of root tips changes toward active speakers.",
              speed='slow', color=C.DGRAY)
    typewrite("   Duration of response is increasing week-on-week.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  'The response began at the same time GX-7 saturation commenced.",
              speed='slow', color=C.YELLOW)
    typewrite("   I don't know if this is coincidence.", speed='slow', color=C.YELLOW)
    typewrite("   I think it isn't.'", speed='crawl', color=C.YELLOW)
    blank()
    typewrite("  'Recommend immediate consultation with Dr. Voss.'", speed='slow', color=C.DGRAY)
    blank()
    separator('─')
    typewrite("  [NO RESPONSE. REPORT ARCHIVED WITHOUT REVIEW.]", color=C.DRED, speed='instant')
    separator('─')
    blank()
    typewrite("  Six weeks.", speed='crawl', color=C.DGRAY)
    typewrite("  This was filed six weeks before the incident.", speed='slow', color=C.DGRAY)
    typewrite("  Nobody read it.", speed='crawl', color=C.DRED)
    blank()
    state.shock(8)
    state.flag("found_jin_report")
    blank()
    pause()


def _terminal_gx7_record(state):
    separator('─')
    typewrite("  GX-7 SYNTHESIS RECORD", color=C.DCYAN, speed='instant')
    separator('─')
    blank()
    typewrite("  Compound:     GX-7 (internal designation: GREENLIT-7)", color=C.DGRAY, speed='instant')
    typewrite("  Base:         Specimen K mycelial secretion, processed", color=C.DGRAY, speed='instant')
    blank()
    typewrite("  Properties:", color=C.WHITE, speed='instant')
    typewrite("  — Measurable increase in compliance within 10 days at test concentrations",
              color=C.DGRAY, speed='instant')
    typewrite("  — Water and airborne soluble at station-level concentrations",
              color=C.DGRAY, speed='instant')
    typewrite("  — Crosses blood-brain barrier", color=C.DGRAY, speed='instant')
    typewrite("  — Mycelial affinity: HIGH", color=C.YELLOW, speed='instant')
    blank()
    typewrite("  Note added — author unknown, timestamp corrupted:", color=C.DGRAY, speed='slow')
    blank()
    typewrite("  'Mycelial affinity may create a biochemical bridge between compound",
              speed='slow', color=C.YELLOW)
    typewrite("   recipients and Specimen K. If K can perceive compound metabolites",
              speed='slow', color=C.YELLOW)
    typewrite("   in host tissue — it may be able to perceive the host.",
              speed='crawl', color=C.YELLOW)
    typewrite("   This has not been tested.", speed='crawl', color=C.DRED)
    typewrite("   This should be tested before Phase 3.", speed='crawl', color=C.DRED)
    typewrite("   Recommend delay.'", speed='crawl', color=C.DRED)
    blank()
    typewrite("  Phase 3 proceeded on schedule.", color=C.DRED, speed='slow')
    separator('─')
    blank()
    state.shock(10)
    state.flag("knows_bridge_theory")
    blank()
    pause()


# ── subject rooms ─────────────────────────────────────────────────────────────

def _reyes_room(state):
    blank()
    typewrite("  A research office. Smaller than the labs.", speed='normal', color=C.WHITE)
    typewrite("  DR. C. REYES on the nameplate. The door is ajar.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  Papers everywhere. A monitor still running on screensaver.",
              speed='slow', color=C.WHITE)
    typewrite("  She left quickly or didn't leave at all.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)
    typewrite("  On the desk: a notebook. Last few entries.", speed='slow', color=C.WHITE)
    blank()
    separator('·')
    typewrite("  [Day 1 — post-incident]", color=C.DCYAN, speed='instant')
    typewrite("  'Something is wrong with Marcus. He keeps repeating himself.",
              speed='slow', color=C.DGRAY)
    typewrite("   He told me the east wing was fine. He said it twice, consecutively.",
              speed='slow', color=C.DGRAY)
    typewrite("   He didn't notice.'", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  [Day 2]", color=C.DCYAN, speed='instant')
    typewrite("  'Can't find Jin. Can't reach Voss. Something in the ventilation —",
              speed='slow', color=C.DGRAY)
    typewrite("   soil. Wet soil. I thought it was a leak. It isn't a leak.",
              speed='slow', color=C.DGRAY)
    typewrite("   I've been smelling it for weeks. I told myself it was nothing.'",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  [Day 3 — handwriting changing]", color=C.DCYAN, speed='instant')
    typewrite("  'I can see it now. In the peripheral. Green at the edge of everything.",
              speed='slow', color=C.YELLOW)
    typewrite("   I think it has been there for days.",
              speed='crawl', color=C.YELLOW)
    typewrite("   I've been pretending I couldn't see it.'", speed='crawl', color=C.YELLOW)
    blank()
    typewrite("  [Final entry — barely legible]", color=C.DCYAN, speed='instant')
    typewrite("  'beautiful'", speed='crawl', color=C.DGREEN)
    separator('·')
    blank()
    pause(duration=1.0)
    typewrite("  Dr. C. Reyes. Subject 75.", speed='slow', color=C.DGRAY)
    typewrite("  There is no entry for Day 4.", speed='crawl', color=C.DGRAY)
    blank()
    state.shock(10)
    state.flag("found_reyes_room")
    blank()
    pause()
    _reyes_room_explore(state)


def _reyes_room_explore(state):
    while True:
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
            blank()
            typewrite("  You are in Dr. Reyes's office.", color=C.DGRAY, speed='slow')
            typewrite("  read the notebook. look at the monitor. check the papers.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Type 'leave' or 'back' to return to the corridor.", color=C.DGRAY, speed='slow')
            blank()
            continue

        if matches(choice, 'help', 'hint'):
            blank()
            typewrite("  read the notebook. look at the monitor. check the papers.",
                      color=C.DGRAY, speed='slow')
            typewrite("  The way back is the corridor.", color=C.WHITE, speed='slow')
            blank()
            continue

        if matches(choice, 'leave', 'exit', 'go', 'back', 'out', 'return', 'corridor', 'door'):
            blank()
            typewrite("  You leave the office.", color=C.DGRAY, speed='slow')
            blank()
            return

        elif matches(choice, 'look', 'examine', 'search', 'around', 'room', 'where', 'survey'):
            blank()
            typewrite("  A research office. Smaller than the labs.", color=C.DGRAY, speed='slow')
            typewrite("  Papers everywhere. Monitor on screensaver.", color=C.DGRAY, speed='slow')
            typewrite("  The notebook on the desk — you've already read it.", color=C.DGRAY, speed='slow')
            typewrite("  The way back is the corridor.", color=C.WHITE, speed='slow')
            blank()

        elif matches(choice, 'notebook', 'diary', 'entry', 'beautiful', 'read', 'journal', 'entries'):
            blank()
            typewrite("  You've already read it.", color=C.DGRAY, speed='slow')
            typewrite("  The final entry: 'beautiful.'", color=C.DGREEN, speed='slow')
            typewrite("  In green ink. The handwriting changed by Day 3.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'monitor', 'computer', 'screen', 'screensaver', 'display'):
            blank()
            typewrite("  The screensaver runs in loops.", color=C.DGRAY, speed='slow')
            typewrite("  Meridian Station logo. Date: March 1st.", color=C.DGRAY, speed='slow')
            typewrite("  Nothing else accessible.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'paper', 'papers', 'documents', 'notes', 'scattered', 'desk'):
            blank()
            typewrite("  Lab reports. Budget sign-offs. A sticky note:", color=C.DGRAY, speed='slow')
            typewrite("  'Jin — ventilation schematic?'", color=C.DGRAY, speed='slow')
            typewrite("  She asked. He probably answered.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'nameplate', 'name', 'sign', 'placard', 'reyes', 'door'):
            blank()
            typewrite("  DR. C. REYES.", color=C.WHITE, speed='slow')
            typewrite("  Subject 75.", color=C.DGRAY, speed='slow')
            blank()

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        else:
            narrator_improvise(choice, "lab_wing", state)


def _moran_pull_harder(state):
    from audio import audio
    blank()
    typewrite("  You pull.", speed='slow', color=C.WHITE)
    pause(duration=0.8)
    typewrite("  The roots resist.", speed='slow', color=C.DGREEN)
    pause(duration=0.6)
    typewrite("  You pull harder.", speed='normal', color=C.WHITE)
    blank()
    pause(duration=1.0)

    audio.play_scream_group()
    typewrite("  They begin to scream.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.5)
    typewrite("  It is not a sound that comes from pain.", speed='slow', color=C.DRED)
    typewrite("  It is a sound that comes from somewhere deeper.", speed='crawl', color=C.DRED)
    typewrite("  From being disturbed.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.8)

    typewrite("  Your arm explodes.", speed='crawl', color=C.DRED)
    typewrite("  Not your arm. The bandage.", speed='slow', color=C.DRED)
    typewrite("  Heat from the inside.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.5)

    try:
        audio.play_impact(volume=0.85)
        audio.play_jumpscare()
    except Exception:
        pass

    horror_flash("YOU FEEL THE ROOTS IN YOUR ARM.")
    blank()
    pause(duration=1.0)

    state.damage(12)
    state.shock(15)

    typewrite("  You let go.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    typewrite("  The roots don't stop.", speed='slow', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  Dr. Moran rises.", speed='slow', color=C.DRED)
    typewrite("  Or something wearing the shape of Dr. Moran.", speed='crawl', color=C.DRED)
    typewrite("  The roots hold her upright. They move her toward you.", speed='slow', color=C.DRED)
    blank()
    pause(duration=1.0)

    weapon_name = ""
    weapon_bonus = 0
    for inv_name in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(inv_name):
            weapon_name = inv_name
            weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[inv_name]
            break

    def _moran_env_actions():
        def look_text():
            blank()
            typewrite("  A red emergency handle is bolted to the wall — fire suppression.", speed='slow', color=C.DGRAY)
            typewrite("  The ceiling nozzle is directly above her.", speed='crawl', color=C.WHITE)
            blank()

        def action_text():
            blank()
            typewrite("  You yank the red handle.", speed='slow', color=C.YELLOW)
            pause(duration=0.5)
            typewrite("  The suppression system triggers — chemical spray floods the ceiling.", speed='slow', color=C.CYAN)
            typewrite("  Her roots recoil from the cascade. Her movements go rigid, slowed.", speed='slow', color=C.DGRAY)
            typewrite("  The network loosens its grip.", speed='crawl', color=C.DGREEN)
            blank()

        def on_action(enemy, state):
            enemy.dodge_chance = max(0.3, enemy.dodge_chance - 0.5)
            enemy.hp = max(1, enemy.hp - 8)

        return {
            "look_keywords": ["look around", "scan", "search", "look", "examine",
                              "check room", "walls", "wall", "look at wall"],
            "action_keywords": ["suppression", "handle", "pull handle", "activate",
                                "red handle", "spray", "emergency",
                                "fire system", "nozzle", "fire suppression",
                                "pull the handle", "activate suppression", "emergency system"],
            "look_text": look_text,
            "action_text": action_text,
            "on_action": on_action,
            "_state": [False],
        }

    result = run_combat(state, dr_moran_enemy(),
                        weapon_bonus=weapon_bonus,
                        weapon_name=weapon_name,
                        env_actions=_moran_env_actions())

    if result == "death":
        return

    blank()
    typewrite("  She goes still.", speed='crawl', color=C.DGRAY)
    pause(duration=1.0)
    typewrite("  The roots release her.", speed='slow', color=C.DGREEN)
    typewrite("  She drops to the floor. The room is quiet.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.2)

    state.flag("moran_killed")
    state.shift_moral(-0.2)

    symbiote_result = symbiote_sequence_from_moran(state)

    blank()
    if symbiote_result == "absorbed":
        typewrite("  You carry her now. Not who she was —", speed='slow', color=C.DGREEN)
        typewrite("  something that passed through her. Something that chose you.", speed='crawl', color=C.DGREEN)
    elif symbiote_result == "crushed":
        typewrite("  The corridor smells like soil.", speed='slow', color=C.DGRAY)
        typewrite("  The roots around Dr. Moran are very still.", speed='crawl', color=C.DGREEN)
    blank()


def _moran_room(state):
    blank()
    typewrite("  A door across the hall.", speed='slow', color=C.WHITE)
    typewrite("  Someone wrote DO NOT ENTER on it in red marker. Large. Urgent.",
              speed='slow', color=C.DRED)
    blank()
    typewrite("  The smell reaches you from the gap at the bottom.", speed='slow', color=C.DGRAY)
    typewrite("  Soil. Something sweet and wrong.", speed='slow', color=C.DGREEN)
    typewrite("  Wet on the floor underneath it.", speed='slow', color=C.DGREEN)
    blank()
    typewrite("  The door is locked from the inside.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  force it  — break the lock", color=C.DGRAY, speed='instant')
    typewrite("  leave     — walk away", color=C.DGRAY, speed='instant')
    blank()

    ch = get_input()
    if matches(ch, 'force', 'break', 'open', 'push', 'kick', 'yes', 'enter'):
        blank()
        typewrite("  The lock gives.", speed='slow', color=C.WHITE)
        typewrite("  The smell hits you all at once.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=1.0)

        typewrite("  A person.", speed='crawl', color=C.WHITE)
        typewrite("  In the corner.", speed='crawl', color=C.WHITE)
        typewrite("  Curled inward.", speed='crawl', color=C.WHITE)
        blank()
        pause(duration=1.5)
        typewrite("  The roots have reached them. Are still reaching.",
                  speed='slow', color=C.DGREEN)
        typewrite("  Wrapped at the shoulders and chest. Breathing.",
                  speed='slow', color=C.DGREEN)
        typewrite("  Eyes closed.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=1.0)
        typewrite("  Their lips move.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.5)
        separator('▓')
        typewrite("  'warm.'", speed='crawl', color=C.DGREEN)
        typewrite("  'warm.'", speed='crawl', color=C.DGREEN)
        typewrite("  'stay.'", speed='crawl', color=C.DGREEN)
        separator('▓')
        blank()
        pause(duration=1.5)

        typewrite("  try to pull them free  — reach for them", color=C.DGRAY, speed='instant')
        typewrite("  leave                  — close the door", color=C.DGRAY, speed='instant')
        blank()

        ch2 = get_input()
        if matches(ch2, 'pull', 'free', 'help', 'try', 'reach', 'grab', 'yes', 'take'):
            blank()
            typewrite("  You reach for them.", speed='slow', color=C.WHITE)
            typewrite("  The roots tighten. Not aggressively.", speed='slow', color=C.DGREEN)
            typewrite("  Protectively.", speed='crawl', color=C.DGREEN)
            blank()
            pause(duration=1.0)
            typewrite("  The person opens their eyes.", speed='slow', color=C.DGRAY)
            typewrite("  Green. All the way through.", speed='crawl', color=C.DGREEN)
            blank()
            pause(duration=1.0)
            separator('▓')
            typewrite("  'please don't.'", speed='crawl', color=C.DGREEN)
            separator('▓')
            blank()
            pause(duration=1.5)

            typewrite("  pull harder  — don't stop", color=C.DGRAY, speed='instant')
            typewrite("  let go       — step away", color=C.DGRAY, speed='instant')
            blank()

            ch3 = get_input()
            if matches(ch3, 'pull', 'harder', 'more', 'again', 'force', 'yank', 'keep'):
                _moran_pull_harder(state)
            else:
                typewrite("  You release them.", speed='slow', color=C.DGRAY)
                typewrite("  You step back.", speed='slow', color=C.DGRAY)
                typewrite("  You close the door.", speed='slow', color=C.DGRAY)
                blank()
                typewrite("  Dr. D. Moran. Subject 76.", speed='slow', color=C.DGRAY)
                typewrite("  They chose this. Or something chose it for them.",
                          speed='slow', color=C.DGRAY)
                typewrite("  You can't tell the difference anymore.",
                          speed='crawl', color=C.DGRAY)
                blank()
                state.shift_moral(0.1)
        else:
            blank()
            typewrite("  You close the door.", speed='slow', color=C.DGRAY)
            blank()
            typewrite("  Dr. D. Moran. Subject 76.", speed='slow', color=C.DGRAY)
            typewrite("  You leave them there.", speed='crawl', color=C.DGRAY)
            blank()
            state.shift_moral(-0.1)

        state.shock(12)
        state.flag("found_moran_room")
    else:
        blank()
        typewrite("  You walk away.", speed='slow', color=C.DGRAY)
        blank()

    blank()
    pause()
