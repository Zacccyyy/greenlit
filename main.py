#!/usr/bin/env python3
import os
import sys
import time
import datetime

try:
    # Translates ANSI colour codes to Win32 console calls on older Windows
    # terminals that don't natively support them. No-op on macOS/Linux, and
    # also a no-op on modern Windows 10/11 terminals that already have
    # native VT processing enabled.
    import colorama
    colorama.init()
except Exception:
    pass

from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, memory_flash, horror_flash,
    start_idle_watcher, stop_idle_watcher, bell, C
)
from engine.state import GameState
from engine.timed import TimedEventManager
from engine.desktop import send_note
from engine.save import save_game, load_game, delete_save, has_save, peek_reload_count
from engine.parser import matches
from assets.art import TITLE, BOOT_LINES, GAME_OVER
from story.scenes import SCENES

_ENDING_SCENES = {
    "ending_truth", "ending_escape", "ending_sacrifice",
    "ending_become", "ending_survive", "ending_first_word",
}


# ── FULLSCREEN RECOMMENDATION ────────────────────────────────────────────────

def _fullscreen_notice():
    clear()
    blank(3)
    lines = [
        "  ┌──────────────────────────────────────────────────────────────┐",
        "  │                                                              │",
        "  │   MERIDIAN STATION — SYSTEM NOTICE                          │",
        "  │                                                              │",
        "  │   For the intended experience, maximise your terminal        │",
        "  │   window to fullscreen before continuing.                    │",
        "  │                                                              │",
        "  │   Some content is designed for a full display.               │",
        "  │                                                              │",
        "  │   Press ENTER when ready.                                    │",
        "  │                                                              │",
        "  └──────────────────────────────────────────────────────────────┘",
    ]
    for line in lines:
        typewrite(line, color=C.DGRAY, speed='instant')
    try:
        input()
    except (EOFError, KeyboardInterrupt):
        pass


# ── DEVICE CHECK — runs before anything visible ───────────────────────────────

def _device_check():
    """
    Silent pre-boot prompt only the device owner sees.
    Returns a name override string if someone else is playing, else None.
    """
    clear()
    blank(5)
    try:
        sys.stdout.write("  is this your device?  [Y/N]  ")
        sys.stdout.flush()
        ans = input().strip().upper()
    except (EOFError, KeyboardInterrupt):
        return None

    if ans != 'N':
        clear()
        return None

    blank()
    try:
        sys.stdout.write("  name for this session:  ")
        sys.stdout.flush()
        name = input().strip()
    except (EOFError, KeyboardInterrupt):
        name = ""

    clear()
    return name if name else None


# ── BOOT SEQUENCE ─────────────────────────────────────────────────────────────

def _boot_screen():
    clear()
    blank(2)

    audio.play_ambient("awakening")
    audio.play_terminal_startup()
    time.sleep(0.6)

    print_art(TITLE, color=C.DGREEN)
    blank()
    separator('─', color=C.DGRAY)
    blank()

    reload_count = peek_reload_count()

    for i, line in enumerate(BOOT_LINES):
        is_bad     = "BREACHED" in line or "WARNING" in line
        is_offline = "OFFLINE" in line or "NO SIGNAL" in line
        color = C.DRED if is_bad else C.DGRAY
        speed = 0.012 if i < 3 else 0.008

        if is_bad:
            audio.play_system_alert()
            time.sleep(0.15)
        elif not is_offline:
            audio.play_terminal_blip()

        typewrite(f"  {line}", color=color, speed=speed)

        if is_offline:
            time.sleep(0.20)

    # On third+ reload: one corrupted line appears in the boot sequence.
    # It is never explained.
    if reload_count >= 3:
        time.sleep(0.35)
        audio.play_iteration_sound()
        time.sleep(0.15)
        typewrite(f"  > ITERATION {reload_count} LOGGED.", color=C.DGREEN, speed=0.009)
        time.sleep(0.1)

    blank()
    separator('─', color=C.DGRAY)
    blank()
    pause(duration=1.0)


# ── DEVELOPER MODE ─────────────────────────────────────────────────────────────

def _grant_everything(state: GameState):
    """Dev mode: every collectible item and full NPC trust, so no room is gated
    behind something you don't have."""
    items = [
        ("first aid kit",    "Contains bandages and antiseptic. 2 uses.", 2),
        ("flashlight",       "Weak battery. Works for now.", None),
        ("fire axe",         "Heavy iron axe. +4 combat bonus. Extra damage vs plant matter.", None),
        ("ceremonial sword", "Heavy iron blade. Plant matter recoils from contact. "
                              "+6 combat bonus vs organic enemies.", None),
        ("baseball bat",     "Solid aluminium. MERIDIAN STATION RANGERS. +2 combat bonus.", None),
        ("lab coat",         "Worn. Damp. Fits you perfectly.", None),
        ("keycard #77",      "Plain white. No name. Number: 77.", None),
        ("keycard LEVEL 2",  "Medical bay access card. LEVEL 2 — MEDICAL stamped on the front.", None),
        ("keycard LEVEL 3",  "Belonged to Dr. Harlow. Level 3 access.", None),
        ("keycard LEVEL 4",  "Belonged to the Assistant Director. Level 4 — classified access.", None),
        ("cracked phone",    'Locked. One visible text: "It worked. Don\'t let it end here. —E"', None),
        ("sedative",         "Stabilises sanity.", 5),
        ("Subject 77 ID",    "Pre-amnesia backup ID. No access function.", None),
    ]
    for name, desc, uses in items:
        state.add_item(name, desc, uses=uses)
    for npc_id in state.npcs:
        state.npcs[npc_id]["trust"] = 3
    state.hp = state.max_hp
    state.sanity = state.max_san


def _dev_mode_menu():
    """
    Offered once at startup, before the normal continue/new-game prompt.
    Lets you drop directly into any scene with full inventory/trust to test it.
    Returns (state, start_scene), or None if dev mode wasn't chosen.
    """
    clear()
    blank(2)
    typewrite("  DEVELOPER MODE — enter? [Y/N]", color=C.DYELLOW, speed='instant')
    ans = get_input()
    if not matches(ans, 'y', 'yes', 'dev'):
        return None

    blank()
    typewrite("  session name (blank = DEV):", color=C.DGRAY, speed='instant')
    name = get_input().strip() or "DEV"

    blank()
    typewrite("  ROOMS:", color=C.DCYAN, speed='instant')
    keys = list(SCENES.keys())
    for i, key in enumerate(keys, 1):
        typewrite(f"  {i:2d}. {key}", color=C.WHITE, speed='instant')
    blank()
    typewrite("  Enter a number or room name:", color=C.DGRAY, speed='instant')

    scene = None
    while scene is None:
        choice = get_input().strip()
        if choice.isdigit() and 1 <= int(choice) <= len(keys):
            scene = keys[int(choice) - 1]
        elif choice in SCENES:
            scene = choice
        else:
            typewrite("  Not a valid room.", color=C.DGRAY, speed='instant')

    state = GameState(player_name=name)
    _grant_everything(state)
    state.flag("dev_mode")
    blank()
    typewrite(f"  Dropping into: {scene}", color=C.DGREEN, speed='instant')
    pause(duration=0.5)
    return state, scene


# ── SAVE / LOAD PROMPT ────────────────────────────────────────────────────────

def _start_prompt() -> tuple:
    """
    Returns (state, start_scene).
    Offers to continue a saved game if one exists, otherwise starts fresh.
    """
    if has_save():
        saved_state, saved_scene, ghost_line = load_game()
        if saved_state and saved_scene:
            clear()
            blank(3)
            typewrite("  A session was interrupted.", speed='slow', color=C.DGRAY)
            blank()
            typewrite(f"  Subject: {saved_state.player_name}", color=C.WHITE, speed='instant')
            typewrite(f"  Last location: {saved_scene.replace('_', ' ').upper()}",
                      color=C.DGRAY, speed='instant')
            blank()
            typewrite("  continue — resume where you left off", color=C.WHITE, speed='instant')
            typewrite("  new game — start over", color=C.DGRAY, speed='instant')
            blank()
            while True:
                choice = get_input()
                if choice.strip():
                    break
            if not matches(choice, 'new', 'fresh', 'start', 'restart', 'again', 'over'):
                if ghost_line:
                    blank()
                    separator('░', color=C.DBLUE)
                    typewrite(f"  {ghost_line}", speed='slow', color=C.DBLUE)
                    separator('░', color=C.DBLUE)
                    blank()
                    pause(duration=1.2)
                blank()
                typewrite("  Resuming...", color=C.DGRAY, speed='slow')
                pause(duration=0.8)
                return saved_state, saved_scene
            # Player chose new game — wipe the old save so it can't be resumed
            delete_save()

    # New game path
    return _new_game()


def _check_name(name: str) -> str:
    """
    Returns a rejection reason if the name is inappropriate, else empty string.
    Local blocklist runs first — never depends on the API being available.
    """
    # ── structural checks ─────────────────────────────────────────────────────
    if len(name) > 40:
        return "That name is too long for the terminal to accept."
    if not any(c.isalpha() for c in name):
        return "The terminal doesn't recognise that as a name."

    # ── local slur / hate-speech blocklist ───────────────────────────────────
    # Stored as substrings to catch common variants and deliberate spacings.
    # This list is intentionally minimal but covers the most obvious cases.
    _BLOCKED = [
        "nigger", "nigga", "faggot", "fag", "chink", "kike", "spic",
        "tranny", "retard", "cunt", "whore", "slut", "coon", "gook",
        "wetback", "beaner", "cracker", "dyke", "twat",
    ]
    normalised = name.lower().replace(" ", "").replace("-", "").replace("_", "")
    for term in _BLOCKED:
        if term in normalised:
            return "The terminal won't accept that name. Try another."

    return ""


def _new_game() -> tuple:
    clear()
    blank(3)

    typewrite("  Before you understand your situation, you understand your body.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  Female. Mid-forties.", speed='normal', color=C.WHITE)
    typewrite("  Strong hands. A bloodied bandage wrapped tight around your left forearm.",
              speed='normal', color=C.WHITE)
    typewrite("  You don't remember how it got there. You tried to remove it once.",
              speed='slow', color=C.WHITE)
    typewrite("  You can't explain why you stopped trying.", speed='slow', color=C.DGRAY)
    typewrite("  You carry yourself like someone who is used to being listened to.",
              speed='slow', color=C.WHITE)
    typewrite("  You don't know who you are.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.2)

    typewrite("  The terminal is asking for an identification.",
              speed='slow', color=C.DGRAY)
    typewrite("  You don't know why you know how to answer it.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  SUBJECT IDENTIFICATION:", color=C.DCYAN, speed='instant')
    typewrite("  What is her name?", color=C.DGRAY, speed='instant')
    blank()

    while True:
        name = get_input().strip()
        if not name:
            typewrite("  (a name is required)", color=C.DGRAY, speed='instant')
            continue
        issue = _check_name(name)
        if issue:
            typewrite(f"  {issue}", color=C.DGRAY, speed='slow')
            typewrite("  Try a different name.", color=C.DGRAY, speed='instant')
            blank()
            continue
        break

    blank()
    pause(duration=0.8)

    memory_flash(
        f"Someone is calling your name.\n"
        f"{name}.\n"
        f"You don't know them.\n"
        f"You think you should."
    )

    blank()
    pause(duration=1.0)

    state = GameState(player_name=name)
    return state, "awakening"


# ── DEATH SCREEN ───────────────────────────────────────────────────────────────

def _death_screen(state: GameState):
    delete_save()
    clear()
    blank(2)

    # Reset corruption display before the death screen so the player's name
    # and the death text are always readable, regardless of sanity state.
    from engine.display import set_sanity_level
    set_sanity_level(100)

    audio.stop_heartbeat()
    audio.stop_ambient()

    print_art(GAME_OVER, color=C.DGREEN)
    blank()

    audio.play_impact(volume=0.65)
    horror_flash("YOU ARE DEAD")

    audio.play_ambient("voss_lab")
    blank(2)

    if state.sanity <= 0:
        typewrite("  Your mind gave out before your body did.", speed='slow', color=C.DGRAY)
        typewrite("  In the end, the station took everything.", speed='crawl', color=C.DGRAY)
    else:
        typewrite("  You didn't make it.", speed='slow', color=C.DGRAY)
        typewrite("  Meridian Research Station claims another.", speed='crawl', color=C.DGRAY)

    blank()
    typewrite(f"  {state.player_name}.", speed='crawl', color=C.WHITE)
    typewrite("  Subject terminated.", speed='slow', color=C.DGRAY)
    blank()
    separator('─')
    blank()
    typewrite("  GREENLIT", color=C.DGREEN, speed='instant')
    blank()
    typewrite("  [ press enter ]", color=C.DGRAY, speed='instant')
    try:
        input()
    except (KeyboardInterrupt, EOFError):
        pass


# ── BECOME ENDING CHECK ────────────────────────────────────────────────────────

def _check_become_ending(state: GameState) -> bool:
    # Triggered narratively when Marcus puts the player in a cocoon (consumed flag),
    # not by sanity hitting zero.
    return bool(state.get_flag("consumed"))


# ── MAIN GAME LOOP ─────────────────────────────────────────────────────────────

def _run_game(state: GameState, events: TimedEventManager, start_scene: str):
    current = start_scene

    while current is not None:
        if current not in SCENES:
            typewrite(f"  [missing scene: {current}]", color=C.DRED, speed='instant')
            break

        scene_fn = SCENES[current]
        next_scene = scene_fn(state, events)

        # Death check — skipped once we're already running an ending scene,
        # otherwise a become-ending reached at hp<=0 would re-redirect to
        # itself forever (endings are terminal; nothing resets hp/consumed).
        if current not in _ENDING_SCENES and not state.is_alive():
            if _check_become_ending(state):
                next_scene = "ending_become"
            else:
                events.cancel_all()
                _death_screen(state)
                return

        # Auto-save on transition (but not into endings — those are terminal —
        # and never in dev mode, which must not clobber a real save file)
        if next_scene and next_scene not in _ENDING_SCENES and not state.get_flag("dev_mode"):
            save_game(state, next_scene)

        # Delete save when an ending is reached (run is complete)
        if next_scene in _ENDING_SCENES:
            delete_save()

        current = next_scene


# ── ENTRY POINT ────────────────────────────────────────────────────────────────

def main():
    events = TimedEventManager()
    try:
        _fullscreen_notice()
        real_name_override = _device_check()
        _boot_screen()

        dev = _dev_mode_menu()
        if dev:
            state, start_scene = dev
        else:
            state, start_scene = _start_prompt()

        # Apply override before any scene runs so greenhouse.py finds it already set
        if real_name_override:
            state.flag("plant_real_name", real_name_override)

        # Clock integration — flag if playing after midnight
        hour = datetime.datetime.now().hour
        if 0 <= hour < 4:
            state.flag("late_night")

        # Start idle watcher (fires if player stops for 90s after meeting the plant)
        start_idle_watcher(state)

        # First desktop note only on a fresh awakening start
        if start_scene == "awakening":
            send_note("wake_up", state.player_name, delay=90, state=state)

        _run_game(state, events, start_scene)

    except KeyboardInterrupt:
        # Save on quit so the player can continue later
        try:
            if 'state' in dir() and 'current' in dir():
                pass  # state is saved at each transition already
        except Exception:
            pass
        clear()
        blank()
        typewrite("  GREENLIT", color=C.DGREEN, speed='instant')
        blank()
        typewrite("  Session saved.", color=C.DGRAY, speed='instant')
        blank()
        sys.exit(0)
    finally:
        try:
            stop_idle_watcher()
            events.cancel_all()
            audio.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()
