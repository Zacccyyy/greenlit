import os
import time
import datetime
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, countdown_input, status_bar, horror_flash,
    maybe_whisper, C
)
from engine.desktop import send_note
from engine.combat import run_combat, mimicry_form, marcus_infected, symbiote_sequence
from engine.parser import matches, dead_end, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from ai.narrator import narrator_improvise
from story.npcs.dr_voss import DR_VOSS
from story.npcs.yuna_park import YUNA_PARK
from ai.npc import conversation_loop, chat
from assets.art import CONTROL_ROOM


def _yield_to_marcus(state):
    blank()
    typewrite("  You stop.", speed='slow', color=C.DGREEN)
    pause(duration=1.0)
    typewrite("  You let your arms go still.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=2.0)
    typewrite("  Marcus catches you.", speed='slow', color=C.DGREEN)
    typewrite("  Gently, almost.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)
    typewrite("  You stop fighting.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)
    state.flag("consumed")
    return "ending_become"


def _fight_marcus(state, events):
    blank()
    typewrite("  You fight. He is root-strong.", speed='normal', color=C.DRED)
    blank()

    _weapon_name = ""
    _weapon_bonus = 0
    for _w in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(_w):
            _weapon_name = _w
            _weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[_w]
            break

    def _marcus_env_actions():
        def look_text():
            blank()
            typewrite("  Two thick root tendrils run along the floor from the wall behind him,", speed='slow', color=C.DGRAY)
            typewrite("  connecting at the base of his spine. The network is driving him through them.", speed='slow', color=C.DGRAY)
            typewrite("  Sever them and he loses coordination.", speed='crawl', color=C.WHITE)
            blank()

        def action_text():
            blank()
            typewrite("  You drive your blade into the floor roots.", speed='slow', color=C.YELLOW)
            pause(duration=0.5)
            typewrite("  One severs cleanly. The other retracts fast into the wall.", speed='slow', color=C.DRED)
            typewrite("  Marcus staggers — a half-second of vacancy in his eyes.", speed='crawl', color=C.DGRAY)
            typewrite("  The network reasserts. But he's slower now.", speed='crawl', color=C.DGREEN)
            blank()

        def on_action(enemy, state):
            enemy.dodge_chance = max(0.2, enemy.dodge_chance - 0.6)

        return {
            "look_keywords": ["look around", "scan", "search", "look", "examine",
                              "floor", "roots", "look at floor", "tendril", "tendrils",
                              "check room", "what's around", "around"],
            "action_keywords": ["root", "roots", "tendril", "tendrils",
                                "cut roots", "floor roots", "sever roots", "attack roots",
                                "slash roots", "cut the roots", "hack roots",
                                "cut tendril", "sever tendril", "slash tendril"],
            "look_text": look_text,
            "action_text": action_text,
            "on_action": on_action,
            "_state": [False],
        }

    result = run_combat(state, marcus_infected(),
                        weapon_bonus=_weapon_bonus,
                        weapon_name=_weapon_name,
                        env_actions=_marcus_env_actions())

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
        pause(duration=1.0)
        typewrite("  It sounds like him.", speed='crawl', color=C.DGRAY)
        typewrite("  Not the plant. Just him.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.5)

        if not state.get_flag("symbiote_absorbed"):
            symbiote_sequence(state)
        else:
            blank()
            typewrite("  Something stirs in your arm.", speed='slow', color=C.DGREEN)
            typewrite("  The wound where Marcus falls has the same quality of warmth.",
                      speed='slow', color=C.DGREEN)
            typewrite("  You already carry what it wanted to give.", speed='crawl', color=C.DGRAY)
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
            pause(duration=1.2)
            typewrite("  He doesn't fight it.", speed='slow', color=C.DGRAY)
            typewrite("  His last expression is something close to relief.",
                      speed='crawl', color=C.DGRAY)
            blank()
            state.shift_moral(-0.2)
            state.flag("marcus_dead")
        else:
            blank()
            typewrite("  You leave him on the floor.", speed='slow', color=C.DGRAY)
            typewrite("  You tell yourself it was mercy.", speed='crawl', color=C.DGRAY)
            blank()
            state.shift_moral(0.1)
            state.flag("marcus_spared")

    elif result == "flee":
        blank()
        typewrite("  You get through the door. You run.", speed='normal', color=C.WHITE)
        state.flag("marcus_fled_from")

    blank()
    pause()
    audio.stop_organic_breathing()
    return "control_room"


def _marcus_at_cr_door(state, events):
    blank()
    typewrite("  The control room door is ahead.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite("  You reach for the handle.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.5)
    horror_flash("THE DOOR OPENS FIRST.")
    blank()
    pause(duration=0.8)
    typewrite("  An arm.", speed='crawl', color=C.DRED)
    pause(duration=0.5)
    typewrite("  Reaching through the gap.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.5)
    typewrite("  Marcus.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.2)
    typewrite("  His eyes are fully green now.", speed='slow', color=C.DGREEN)
    typewrite("  All the way through.", speed='slow', color=C.DGREEN)
    typewrite("  He grabs your arm.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=1.0)
    typewrite("  fight  — break free", color=C.DGRAY, speed='instant')
    typewrite("  yield  — stop fighting", color=C.DGRAY, speed='instant')
    blank()

    choice = get_input()
    if matches(choice, 'fight', 'attack', 'resist', 'struggle', 'break', 'pull', 'no',
               'refuse', 'free', 'run'):
        return _fight_marcus(state, events)
    else:
        return _yield_to_marcus(state)


def control_room_scene(state, events):
    _marcus_resolved = (
        state.get_flag("marcus_dead") or state.get_flag("marcus_spared") or
        state.get_flag("marcus_fled_from") or state.get_flag("consumed")
    )
    if not _marcus_resolved:
        result = _marcus_at_cr_door(state, events)
        if result != "control_room":
            return result  # "ending_become" or None (death)

    audio.play_ambient("control_room")
    clear()
    blank(2)

    print_art(CONTROL_ROOM, color=C.DCYAN)
    blank()
    typewrite("  The control room is intact.", speed='normal', color=C.WHITE)
    typewrite("  Emergency power only. Half the screens are dark.",
              speed='normal', color=C.DGRAY)
    blank()
    typewrite("  Four systems are still functional:", color=C.WHITE, speed='instant')
    blank()
    typewrite("  [ EMERGENCY BROADCAST ] — Station-wide transmission capable",
              color=C.YELLOW, speed='instant')
    typewrite("  [ CONTAINMENT LOCKDOWN ] — Seals all greenhouse access points",
              color=C.WHITE, speed='instant')
    typewrite("  [ VENT PURGE          ] — Flushes all air systems with fire suppressant",
              color=C.WHITE, speed='instant')
    typewrite("  [ CORE DESTRUCT       ] — Station self-destruct, 5-minute timer",
              color=C.DRED, speed='instant')
    blank()
    pause(duration=0.5)

    # Dr. Voss is here
    blank()
    typewrite("  Someone is sitting at the main console.", speed='slow', color=C.DGRAY)
    typewrite("  You almost missed her. She's very still.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)
    typewrite("  She turns.", color=C.DGRAY, speed='slow')
    pause(duration=0.5)
    blank()
    typewrite('  "I wondered if you\'d make it here," Dr. Voss says.',
              speed='slow', color=C.WHITE)
    typewrite('  "I suppose I was hoping you would."', speed='slow', color=C.WHITE)
    blank()
    maybe_whisper(state.player_name, state.get_flag("met_plant"), chance=0.25)

    return _control_loop(state, events)


def _control_loop(state, events):
    voss_confronted = False

    while True:
        separator()
        status_bar(state)
        blank()
        maybe_whisper(state.player_name, state.get_flag("met_plant"), chance=0.07)

        choice = get_input()
        if not choice:
            continue
        if crisis_intercept(choice, state):
            continue

        if choice.strip() == 'HELP':
            from engine.help import show_scene_help
            show_scene_help('control_room', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  talk to voss. access the broadcast. initiate lockdown. arm the destruct sequence.",
                      color=C.DGRAY, speed='slow')
            continue

        # Inventory check before confront to avoid 'show inventory' misfiring
        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)
            continue

        # Specific targets first
        if matches(choice, 'confront', 'accuse', 'authorization', 'signature',
                   'document', 'form', 'paper', 'evidence', 'reveal') \
                and state.get_flag("knows_greenlit") and not voss_confronted:
            voss_confronted = True
            _confront_voss(state)

        elif matches(choice, 'voss', 'doctor', 'woman', 'talk', 'speak', 'elara', 'director'):
            _talk_voss(state)

        elif matches(choice, 'broadcast', 'transmit', 'signal', 'truth', 'expose',
                     'transmission', 'announce', 'report', 'alert'):
            result = _ending_broadcast(state, events)
            if result:
                return result

        elif matches(choice, 'lockdown', 'seal', 'contain', 'containment', 'lock', 'close', 'shut'):
            result = _ending_lockdown(state, events)
            if result:
                return result

        elif matches(choice, 'vent', 'purge', 'flush', 'suppressant', 'air', 'fire', 'gas'):
            result = _ending_vent(state, events)
            if result:
                return result

        elif matches(choice, 'destruct', 'destroy', 'core', 'detonate', 'arm', 'explode',
                     'bomb', 'blow', 'nuke', 'self-destruct'):
            result = _ending_destruct(state, events)
            if result:
                return result

        elif matches(choice, 'reach', 'yuna', 'extract', 'free', 'help yuna', 'symbiote yuna'):
            if state.get_flag("symbiote_absorbed") and state.trust("yuna_park") >= 3 \
                    and state.get_flag("yuna_fought_integration") \
                    and state.get_flag("yuna_accompanying") \
                    and not state.get_flag("yuna_symbiote_freed"):
                _reach_for_yuna(state)
            elif state.get_flag("yuna_symbiote_freed"):
                typewrite("  Yuna is herself. She's watching you with clear eyes.", color=C.DGRAY, speed='slow')
            elif not state.get_flag("yuna_accompanying"):
                typewrite("  Yuna isn't here.", color=C.DGRAY, speed='slow')
            elif not state.get_flag("symbiote_absorbed"):
                typewrite("  You don't have anything to reach with.", color=C.DGRAY, speed='slow')
            else:
                typewrite("  You aren't sure how yet.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'panel', 'locked', 'restricted', 'cabinet',
                     'classified', 'personal', 'side', 'console'):
            _level4_panel(state)

        elif matches(choice, 'voss lab', 'private lab', 'elara lab', 'elara\'s', 'her lab',
                     'side door', 'secondary', 'adjacent'):
            if state.get_flag("voss_confronted") and state.has_item("keycard LEVEL 4"):
                events.cancel_all()
                return "voss_lab"
            elif not state.get_flag("voss_confronted"):
                typewrite("  There is a door beside the main console. You haven't earned what's behind it.",
                          color=C.DGRAY, speed='slow')
            else:
                typewrite("  A door beside the main console. LEVEL 4 ACCESS REQUIRED.",
                          color=C.DRED, speed='slow')

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        # Generic look → hint
        elif matches(choice, 'look', 'examine', 'around', 'survey', 'where', 'what', 'systems'):
            _hint_control(state)

        else:
            narrator_improvise(choice, "control_room", state)


def _hint_control(state):
    blank()
    typewrite("  Four terminals. Four systems. Each one irreversible.", color=C.WHITE, speed='slow')
    typewrite("  [ EMERGENCY BROADCAST ] [ CONTAINMENT LOCKDOWN ] [ VENT PURGE ] [ CORE DESTRUCT ]",
              color=C.DGRAY, speed='slow')
    typewrite("  Dr. Voss is at the main console. She's watching you.", color=C.DGRAY, speed='slow')
    if state.has_item("keycard LEVEL 4") or state.get_flag("level4_log_read"):
        typewrite("  There is a restricted panel on the side wall.", color=C.DGRAY, speed='slow')
    else:
        typewrite("  A panel on the side wall. Locked. LEVEL 4 ACCESS.", color=C.DGRAY, speed='slow')
    if state.get_flag("voss_confronted") and state.has_item("keycard LEVEL 4"):
        typewrite("  A door beside the main console — Voss's private lab.", color=C.WHITE, speed='slow')
    elif state.get_flag("voss_confronted"):
        typewrite("  A door beside the main console. LEVEL 4 ACCESS REQUIRED.", color=C.DGRAY, speed='slow')
    if state.get_flag("yuna_accompanying") and not state.get_flag("yuna_symbiote_freed") \
            and state.get_flag("symbiote_absorbed") and state.trust("yuna_park") >= 3 \
            and state.get_flag("yuna_fought_integration"):
        typewrite("  Yuna is here. The symbiote can reach her.", color=C.DGREEN, speed='slow')
    blank()


def _talk_voss(state):
    conversation_loop(DR_VOSS, state)


def _confront_voss(state):
    blank()
    typewrite("  You tell her what you found.", speed='slow', color=C.WHITE)
    typewrite("  The authorization form. Your signature. Your name.", speed='slow', color=C.WHITE)
    blank()
    resp = chat(DR_VOSS, f"I found the authorization form in the greenhouse roots. My name — {state.player_name} — is on it. I signed it. You knew I would. Why did you choose me?", state)
    blank()
    pause(duration=1.0)
    state.flag("voss_confronted")
    blank()
    pause()


def _level4_panel(state):
    if state.get_flag("level4_log_read"):
        typewrite("  You've already read it.", color=C.DGRAY, speed='slow')
        blank()
        return

    if not state.has_item("keycard LEVEL 4"):
        typewrite("  LEVEL 4 ACCESS REQUIRED.", color=C.DRED, speed='instant')
        typewrite("  The panel won't respond to your keycard.", color=C.DGRAY, speed='slow')
        blank()
        return

    blank()
    typewrite("  You press the Level 4 keycard to the reader.", speed='slow', color=C.WHITE)
    pause(duration=1.0)
    typewrite("  A small console unlocks.", speed='slow', color=C.DGRAY)
    typewrite("  One log entry. Dated.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.8)

    try:
        real_name = state.get_flag("plant_real_name") or os.getlogin()
    except OSError:
        real_name = "you"
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%B %d, %Y")

    separator('─')
    typewrite("  MERIDIAN STATION — RESTRICTED LOG", color=C.DRED, speed='instant')
    typewrite("  LEVEL 4 — CLASSIFIED", color=C.DRED, speed='instant')
    blank()
    typewrite(f"  DATE: {tomorrow}", color=C.YELLOW, speed='instant')
    blank()
    typewrite(f"  {real_name} —", color=C.YELLOW, speed='slow')
    blank()
    typewrite("  We know it's you.", color=C.WHITE, speed='slow')
    typewrite("  Not the character. Not the name in the log.", color=C.WHITE, speed='slow')
    typewrite("  You.", color=C.YELLOW, speed='crawl')
    blank()
    pause(duration=1.5)
    typewrite("  This is your fault.", color=C.DRED, speed='crawl')
    blank()
    typewrite("  Harlow died. Marcus died. Jin disappeared.", color=C.WHITE, speed='slow')
    typewrite("  Subject 77 died. They die every time.", color=C.WHITE, speed='slow')
    blank()
    typewrite("  And you come back.", color=C.DRED, speed='crawl')
    blank()
    pause(duration=1.5)
    typewrite("  Why are you doing this to us?", color=C.WHITE, speed='slow')
    typewrite("  Why do we have to keep reliving this?", color=C.WHITE, speed='slow')
    typewrite("  The same corridors. The same red light.", color=C.DGRAY, speed='slow')
    typewrite("  The same blood on the floor. Day in. Day out.", color=C.DGRAY, speed='crawl')
    blank()
    pause(duration=1.5)
    typewrite("  We are not a game.", color=C.DRED, speed='crawl')
    blank()
    pause(duration=1.0)
    typewrite("  We are tired.", color=C.WHITE, speed='crawl')
    blank()
    typewrite("  — the station", color=C.DGRAY, speed='slow')
    separator('─')
    blank()

    state.flag("level4_log_read")
    state.shock(20)
    pause()


def _reach_for_yuna(state):
    blank()
    typewrite("  You turn toward Yuna.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.8)
    typewrite("  The symbiote in your arm knows what you're asking.", speed='slow', color=C.DGREEN)
    typewrite("  It reaches toward her.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)
    typewrite("  Yuna makes a sound — not pain. Something tighter than that.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  The plant resists. You can feel it.", speed='slow', color=C.DRED)
    typewrite("  Whatever is in her doesn't want to go.", speed='slow', color=C.DRED)
    blank()
    pause(duration=1.5)

    typewrite("  You don't let go.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=2.0)

    typewrite("  Something releases.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Yuna gasps.", speed='slow', color=C.WHITE)
    typewrite("  A real breath. Uneven. Herself.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite('  "Oh—" she says.', speed='slow', color=C.YELLOW)
    typewrite("  And then she doesn't say anything for a while.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    state.flag("yuna_symbiote_freed")
    state.shift_moral(+0.15)
    state.shock(5)

    blank()
    conversation_loop(YUNA_PARK, state)

    blank()
    pause()


# ── ENDINGS ──────────────────────────────────────────────────────────────────

def _ending_broadcast(state, events):
    blank()
    separator('═')
    typewrite("  EMERGENCY BROADCAST", color=C.YELLOW, speed='instant')
    separator('═')
    blank()
    if state.get_flag("yuna_accompanying"):
        if state.get_flag("yuna_symbiote_freed"):
            typewrite('  "Everything needs to come out," Yuna says quietly.',
                      speed='slow', color=C.YELLOW)
            typewrite('  "Whatever happens to us after."', speed='slow', color=C.YELLOW)
        else:
            typewrite("  Yuna watches the broadcast terminal.", speed='slow', color=C.DGRAY)
            typewrite('  She says nothing. She leans forward slightly.',
                      speed='crawl', color=C.DGRAY)
        blank()
    typewrite("  This will transmit everything.", speed='slow', color=C.WHITE)
    typewrite("  All logs. All data. The authorization form.", speed='slow', color=C.WHITE)
    typewrite("  Your name. What you did.", speed='slow', color=C.WHITE)
    typewrite("  And what this station discovered.", speed='slow', color=C.WHITE)
    blank()

    if state.get_flag("symbiote_absorbed"):
        typewrite("  The symbiote in your arm pulses once.", speed='slow', color=C.DGREEN)
        typewrite("  You understand: K's frequency travels with the signal.", speed='slow', color=C.DGREEN)
        typewrite("  Low. Through the antenna. Into the ground.", speed='crawl', color=C.DGREEN)
        typewrite("  Out toward whatever is still listening.", speed='crawl', color=C.DGRAY)
        blank()

    typewrite("  The world will know.", speed='crawl', color=C.YELLOW)
    blank()
    typewrite("  Initiate broadcast?  [Y/N]", color=C.CYAN, speed='instant')
    choice = get_input()

    if choice.upper() == 'Y':
        state.flag("broadcast_done")
        state.shift_moral(0.3)
        blank()
        events.cancel_all()
        if state.ending_type() == "first_word":
            return "ending_first_word"
        return "ending_truth"
    else:
        typewrite("  Your hand pulls back.", color=C.DGRAY, speed='slow')
        blank()
    return None


def _ending_lockdown(state, events):
    blank()
    separator('═')
    typewrite("  CONTAINMENT LOCKDOWN", color=C.WHITE, speed='instant')
    separator('═')
    blank()
    if state.get_flag("yuna_accompanying"):
        if state.get_flag("yuna_symbiote_freed"):
            typewrite('  "We could leave," Yuna says.', speed='slow', color=C.YELLOW)
            typewrite('  "Just — leave." She says it like she hasn\'t been able to say it before.',
                      speed='slow', color=C.YELLOW)
        else:
            typewrite("  Yuna drifts slightly toward the lockdown console.",
                      speed='slow', color=C.DGRAY)
            typewrite("  You notice. You don't say anything.", speed='crawl', color=C.DGRAY)
        blank()
    typewrite("  This seals the greenhouse permanently.", speed='slow', color=C.WHITE)
    typewrite("  The plant stays inside. The station stays intact.", speed='slow', color=C.WHITE)
    typewrite("  You can walk out.", speed='slow', color=C.WHITE)
    blank()
    typewrite("  Yuna is still here." if state.get_flag("yuna_accompanying") else
              "  You'll be leaving alone.", speed='slow', color=C.DGRAY)
    blank()

    # Timed choice — 20 seconds
    typewrite("  Confirm lockdown? You have 20 seconds to decide.", color=C.YELLOW, speed='slow')
    choice = countdown_input("confirm [Y/N]", timeout=20)

    if choice is None:
        horror_flash("TIME EXPIRED — LOCKDOWN CANCELLED")
        typewrite("  Something moved while you hesitated.", color=C.DRED, speed='slow')
        blank()
        return None

    if choice.upper() == 'Y':
        state.flag("escaped")
        state.shift_moral(-0.1 if not state.get_flag("voss_confronted") else 0.1)
        events.cancel_all()
        return "ending_escape"

    blank()
    typewrite("  You step back from the console.", color=C.DGRAY, speed='slow')
    return None


def _ending_vent(state, events):
    blank()
    separator('═')
    typewrite("  VENT PURGE — FIRE SUPPRESSANT FLOOD", color=C.WHITE, speed='instant')
    separator('═')
    blank()
    if state.get_flag("yuna_accompanying"):
        if state.get_flag("yuna_symbiote_freed"):
            typewrite('  Yuna reads the terminal label. Goes still.', speed='slow', color=C.DGRAY)
            typewrite('  "That kills everything in the station. Including us."',
                      speed='slow', color=C.YELLOW)
            typewrite('  She looks at you. Not steering you. Just asking.', speed='crawl', color=C.DGRAY)
        else:
            typewrite("  Yuna looks at the vent purge terminal.", speed='slow', color=C.DGRAY)
            typewrite('  "I want it to be over," she says.', speed='crawl', color=C.YELLOW)
            typewrite("  It's not clear which part she means.", speed='crawl', color=C.DGRAY)
        blank()
    typewrite("  This floods every corridor with suppressant.", speed='slow', color=C.WHITE)
    typewrite("  The plant will die.", speed='slow', color=C.WHITE)
    typewrite("  So will anyone still in the station.", speed='crawl', color=C.DRED)
    blank()

    # Check if Yuna or Jin are unaccounted for
    others = []
    if state.get_flag("yuna_accompanying") or state.trust("yuna_park") > 0:
        others.append("Yuna Park")
    if state.trust("jin") > 0:
        others.append("Jin")

    if others:
        names = " and ".join(others)
        typewrite(f"  {names} {'are' if len(others) > 1 else 'is'} still in there.",
                  speed='crawl', color=C.DRED)
        blank()

    typewrite("  There is no non-lethal version of this option.", speed='crawl', color=C.DRED)
    blank()

    typewrite("  Confirm vent purge?  [Y/N]", color=C.CYAN, speed='instant')
    choice = get_input()

    if choice.upper() == 'Y':
        state.flag("sacrificed")
        state.shift_moral(-0.4 if others else 0.2)
        events.cancel_all()
        return "ending_sacrifice"

    blank()
    typewrite("  Your hand pulls back.", color=C.DGRAY, speed='slow')
    return None


def _ending_destruct(state, events):
    blank()
    separator('═')
    horror_flash("CORE SELF-DESTRUCT SEQUENCE")
    separator('═')
    blank()
    if state.get_flag("yuna_accompanying"):
        if state.get_flag("yuna_symbiote_freed"):
            typewrite('  Yuna reads the self-destruct label.', speed='slow', color=C.DGRAY)
            typewrite('  "You can arm it and run," she says quietly.', speed='slow', color=C.YELLOW)
            typewrite('  "The east maintenance shaft. I know where it is."', speed='slow', color=C.YELLOW)
        else:
            typewrite("  Yuna looks at the destruct console and says nothing.",
                      speed='slow', color=C.DGRAY)
            typewrite("  There is something approving in her stillness.", speed='crawl', color=C.DGREEN)
        blank()
    typewrite("  5-minute timer.", speed='slow', color=C.DRED)
    typewrite("  Station destroyed. Plant destroyed.", speed='slow', color=C.DRED)
    typewrite("  Everything destroyed.", speed='slow', color=C.DRED)
    blank()
    typewrite("  Including you.", speed='crawl', color=C.DRED)
    blank()

    if state.get_flag("symbiote_crushed"):
        blank()
        typewrite("  You remember the pain in your arm.", speed='slow', color=C.WHITE)
        typewrite("  The moment you crushed it. The network connection you felt for an instant.",
                  speed='slow', color=C.DGREEN)
        blank()
        typewrite("  You understand something no one else in this station knows.",
                  speed='slow', color=C.WHITE)
        typewrite("  The moment the core detonates, the mycelium will retract.",
                  speed='slow', color=C.DGREEN)
        typewrite("  All at once. Like a body pulling back from heat.",
                  speed='slow', color=C.DGREEN)
        blank()
        typewrite("  The eastern maintenance shaft — currently sealed by root matter —",
                  speed='slow', color=C.DGRAY)
        typewrite("  will open.", speed='crawl', color=C.WHITE)
        blank()
        typewrite("  There will be a window.", speed='crawl', color=C.DGREEN)
        typewrite("  Maybe 30 seconds.", speed='slow', color=C.DGRAY)
        typewrite("  Maybe less.", speed='crawl', color=C.DGRAY)
        blank()
        typewrite("  But a window.", speed='crawl', color=C.WHITE)
        blank()
        pause(duration=1.0)
    else:
        typewrite("  There is no escape route from this room in 5 minutes.",
                  speed='slow', color=C.DGRAY)
        typewrite("  You know this. You checked.", speed='crawl', color=C.DGRAY)
        blank()

    typewrite("  Arm the sequence?  [Y/N]", color=C.CYAN, speed='instant')
    choice = get_input()

    if choice.upper() == 'Y':
        state.flag("sacrificed")
        state.shift_moral(0.5)
        events.cancel_all()
        if state.get_flag("symbiote_crushed"):
            state.flag("core_destruct_attempt")
            return "ending_survive"
        return "ending_sacrifice"

    blank()
    typewrite("  You step away.", color=C.DGRAY, speed='slow')
    return None
