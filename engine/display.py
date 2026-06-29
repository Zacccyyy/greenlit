import sys
import time
import os
import select
import random
import threading

# Set when typewrite() is actively printing character-by-character.
# Timer callbacks spin-wait on this so they don't inject mid-sentence.
_printing = False
# Updated at the end of every typewrite() call — timers also wait until
# at least 0.25s has elapsed since the last call finished, so rapid
# consecutive typewrite() calls don't create injection windows.
_last_print_time: float = 0.0


class C:
    RESET   = '\033[0m'
    BOLD    = '\033[1m'
    DIM     = '\033[2m'
    ITALIC  = '\033[3m'

    RED     = '\033[91m'
    GREEN   = '\033[92m'
    YELLOW  = '\033[93m'
    BLUE    = '\033[94m'
    CYAN    = '\033[96m'
    WHITE   = '\033[97m'

    DRED    = '\033[31m'
    DGREEN  = '\033[32m'
    DYELLOW = '\033[33m'
    DBLUE   = '\033[34m'
    DCYAN   = '\033[36m'
    DGRAY   = '\033[90m'

    BG_BLACK = '\033[40m'


_CORRUPT_MAP = {
    'e': 'a', 'a': 'e', 'n': 'm', 'm': 'n',
    'i': 'o', 'o': 'i', 't': 'r', 'r': 't', 's': 'z',
}

# Pre-authored station log fragments. Bracketed letters [X] appear in red.
# Read the red letters left-to-right to find the hidden message.
_CORRUPTED_LINES = [
    # RUN
    "The co[R]ridor is q[U]iet [N]ow.",
    # FLEE
    "The [F]an in shaft three stopped at 0300. It took forty minutes "
    "for the a[L]arm to silence itself. By th[E]n, [E]xposure was complete.",
    # DEAD
    "The station has no record of the [D]oor being forc[E]d. "
    "Whatever happened to the crew h[A]ppened from insi[D]e.",
    # GROW
    "The specimen was classified as [G]rade two on a[R]rival. "
    "It exceeded grade five within the first week. "
    "The [O]verride requires authorization you no longer have. Something [W]atered it.",
    # MINE
    "The for[M] was filed without a counter-signature. "
    "The record shows one w[I]tness: you. "
    "[N]o second party is listed. [E]verything that followed is yours.",
    # WAKE
    "Something touched the [W]all twice. "
    "The [A]ir recycler clicked once. "
    "[K]eycard 77 was last logged thr[E]e days ago.",
    # HELP
    "T[H]e station override requires level-four clearance. "
    "All lev[E]l-four personnel are unaccounted for. "
    "Emergency [L]ocks were armed at 0300. No one re[P]orted in.",
    # STAY
    "[S]omething is wrong with the east corridor. "
    "[T]he sensors there have been manually disabled. "
    "[A]ccess logs show unusual traffic after midnight. "
    "[Y]our keycard appears in four of those entries.",
    # KNOW
    "The specimen brea[K]s silence on day forty when a researcher says her name. "
    "[N]o one had spoken her name inside the greenhouse before that. "
    "The [O]bservers were not told why the study continued. "
    "They did not ask [W]hy the notes were sealed.",
    # YOURS
    "[Y]our name appears in the authorization log three times. "
    "Once [O]n the primary form. Once on the ethics waiver. "
    "Once on a document with no title. All thr[U]ee signatures match. "
    "The date on the last one [R]eads March 3rd. "
    "The station went quiet [S]even hours later.",
    # LEAVE
    "The director left a note before the [L]ockdown: "
    "'If you're r[E]ading this, the second phase h[A]s already begun. "
    "Do not use the [V]ents. Th[E] outer door is the only option.'",
    # WATCH
    "[W]alk quietly. The specimen responds to [A]uditory stimuli at close range. "
    "[T]he cameras in this section are offline. "
    "[C]orridor seven is not monitored. No one knows you are [H]ere.",
]


def _parse_corrupted_markup(marked: str):
    """Parse [X] markup into list of (char, is_highlighted) pairs."""
    chars = []
    i = 0
    while i < len(marked):
        if marked[i] == '[' and i + 2 < len(marked) and marked[i + 2] == ']':
            chars.append((marked[i + 1], True))
            i += 3
        else:
            chars.append((marked[i], False))
            i += 1
    return chars


def _typewrite_corrupted(marked: str):
    """Typewrite a pre-authored line; highlighted [X] characters appear in bright red."""
    chars = _parse_corrupted_markup(marked)
    sys.stdout.write(f"  {C.DGRAY}")
    sys.stdout.flush()
    for ch, is_red in chars:
        if ch == '\n':
            sys.stdout.write(f"\n  {C.DGRAY}")
        elif is_red:
            sys.stdout.write(C.RED + ch + C.DGRAY)
        else:
            sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(SPEEDS['slow'])
    sys.stdout.write(C.RESET + '\n')
    sys.stdout.flush()


def maybe_corrupted_line(chance=0.05):
    """At low sanity, occasionally surface a station log with a hidden word in red."""
    if _current_sanity > 35 or random.random() > chance:
        return
    blank()
    _typewrite_corrupted(random.choice(_CORRUPTED_LINES))
    blank()

SPEEDS = {
    'crawl':   0.08,
    'slow':    0.05,
    'normal':  0.025,
    'fast':    0.010,
    'instant': 0,
}

# ── module-level state ─────────────────────────────────────────────────────────

_current_sanity: int   = 100
_plant_name: str       = None
_last_input_time: float = time.time()
_idle_active: bool     = False
_idle_thread           = None
_current_moral: float  = 0.0
_idle_stage: int       = 0
_last_event_text: str  = ""

# Stanley Parable-style narrator aside when the player retypes the exact same
# thing repeatedly — a deliberate, jokey break from the game's cold tone.
_repeat_last_input: str = ""
_repeat_count: int      = 0

_REPETITION_REMARKS = [
    "  [a voice, unrelated to anything] You've typed that three times now. The station remains unmoved, but the narrator is taking notes.",
    "  [the same voice, mildly impressed] Some would call this persistence. Others would call it the same sentence, four times, to a room that isn't listening.",
    "  [the voice again, now just narrating] Truly a testament to the human spirit. Or stubbornness. Hard to tell from here.",
    "  [the voice, scribbling] Subject continues attempting an action that has already failed. Repeatedly. Possibly worth a follow-up study.",
    "  [the voice, gently] This isn't going to work. You know this. And yet.",
]

# Pull-based event queue: timed events push here; flushed at each input prompt
# so they never interleave with active typewrite/display output.
_pending_events: list  = []
_pending_lock          = threading.Lock()


def push_pending_event(fn):
    """Queue a callable to run at the next user input prompt."""
    with _pending_lock:
        _pending_events.append(fn)


def _flush_pending_events():
    """Drain and execute all queued event callbacks. Called before every prompt."""
    with _pending_lock:
        events = list(_pending_events)
        _pending_events.clear()
    for fn in events:
        fn()


def set_last_event(text: str):
    global _last_event_text
    _last_event_text = text.strip()


def get_last_event() -> str:
    return _last_event_text


def set_sanity_level(n: int):
    global _current_sanity
    _current_sanity = n


def set_plant_name(name: str):
    global _plant_name
    _plant_name = name


def set_moral_level(n: float):
    global _current_moral
    _current_moral = n


def _reset_idle():
    global _last_input_time, _idle_stage
    _last_input_time = time.time()
    _idle_stage = 0


# ── typewrite ──────────────────────────────────────────────────────────────────

def typewrite(text, speed='normal', color=None, newline=True, indent=0):
    global _printing, _last_print_time
    prefix = ' ' * indent
    base_delay = SPEEDS.get(speed, 0.025)
    _printing = True
    try:
        if color:
            sys.stdout.write(color)
        if indent:
            sys.stdout.write(prefix)

        for char in text:
            # Sanity < 12: occasionally swap a letter for a similar-looking one
            if _current_sanity < 12 and base_delay > 0 and char.isalpha() and random.random() < 0.015:
                wrong = _CORRUPT_MAP.get(char.lower(), char.lower())
                char = wrong.upper() if char.isupper() else wrong

            # Sanity < 30: slight uneven hesitation between characters
            delay = base_delay
            if _current_sanity < 30 and random.random() < 0.03:
                delay += random.uniform(0.02, 0.06)

            sys.stdout.write(char)
            sys.stdout.flush()
            if delay:
                time.sleep(delay)

        if color:
            sys.stdout.write(C.RESET)
        if newline:
            sys.stdout.write('\n')
            # Sanity < 15: plant name bleeds through at end of line
            if _current_sanity < 15 and _plant_name and random.random() < 0.08:
                time.sleep(0.25)
                sys.stdout.write(f"  {C.DGREEN}{_plant_name}{C.RESET}\n")
                sys.stdout.flush()
                time.sleep(0.35)
        sys.stdout.flush()
    finally:
        _last_print_time = time.time()
        _printing = False


# ── core display ───────────────────────────────────────────────────────────────

def print_art(art, color=C.DGREEN):
    print(f"{color}{art}{C.RESET}")


def clear():
    os.system('clear' if os.name != 'nt' else 'cls')


def pause(prompt='[press enter]', duration=None):
    global _last_print_time
    if duration:
        time.sleep(duration)
        # Extend the timer grace period through deliberate narrative pauses so
        # timed events don't fire mid-scene between consecutive pause() calls.
        _last_print_time = time.time()
    else:
        sys.stdout.write(f"\n{C.DGRAY}{prompt}{C.RESET}")
        sys.stdout.flush()
        input()
        _reset_idle()


def horror_flash(text, flashes=2):
    try:
        from audio import audio as _audio
        _audio.play_impact(volume=0.70)
    except Exception:
        pass
    for _ in range(flashes):
        sys.stdout.write(f"\r{C.RED}{C.BOLD}{text}{C.RESET}")
        sys.stdout.flush()
        time.sleep(0.15)
        sys.stdout.write(f"\r{' ' * (len(text) + 2)}")
        sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write(f"\r{C.RED}{C.BOLD}{text}{C.RESET}\n")
    sys.stdout.flush()


def separator(char=None, width=56, color=C.DGRAY):
    if char is None:
        if _current_moral > 0.3:
            char = '·'
        elif _current_moral < -0.3:
            char = '╌'
        else:
            char = '─'
    print(f"{color}{char * width}{C.RESET}")


def blank(lines=1):
    print('\n' * (lines - 1))


def bell():
    """System notification sound. Used at horror peaks."""
    sys.stdout.write('\a')
    sys.stdout.flush()


def _maybe_flag_repetition(text):
    global _repeat_last_input, _repeat_count
    norm = text.strip().lower()
    if not norm:
        return
    if norm == _repeat_last_input:
        _repeat_count += 1
    else:
        _repeat_last_input = norm
        _repeat_count = 1
    if _repeat_count % 3 == 0:
        idx = min(_repeat_count // 3 - 1, len(_REPETITION_REMARKS) - 1)
        blank()
        typewrite(_REPETITION_REMARKS[idx], color=C.DCYAN, speed='slow')
        blank()


def get_input(prompt='', color=C.CYAN):
    _flush_pending_events()
    sys.stdout.write(f"\n{color}> {C.RESET}")
    sys.stdout.flush()
    result = _blocking_readline().strip()
    _reset_idle()
    _maybe_flag_repetition(result)
    return result


# ── Windows stdin handling ──────────────────────────────────────────────────
#
# select() only works on sockets on native Windows (not stdin/pipes), so timed
# reads there need a different approach. A naive "spawn one reader thread per
# call, abandon it on timeout" design leaks a thread blocked on readline()
# forever every time a prompt times out — and a second call's reader thread
# then races the orphaned one for the next line of input, which can silently
# swallow whatever the player types. Instead we run exactly ONE persistent
# background reader for the lifetime of the process, feeding every line into
# a single shared queue; every stdin read (timed or not) drains that same
# queue, so there's never more than one reader and nothing typed is ever lost
# — at worst it's waiting in the queue for the next prompt.
import queue as _queue

_stdin_queue: "_queue.Queue" = None
_stdin_reader_started = False


def _ensure_stdin_reader():
    global _stdin_queue, _stdin_reader_started
    if _stdin_reader_started:
        return
    _stdin_reader_started = True
    _stdin_queue = _queue.Queue()

    def _reader():
        while True:
            try:
                line = sys.stdin.readline()
            except Exception:
                line = ''
            _stdin_queue.put(line.rstrip('\n'))
            if line == '':   # EOF
                break

    threading.Thread(target=_reader, daemon=True).start()


def _blocking_readline():
    """Cross-platform: block until a full line is available, no timeout."""
    if os.name != 'nt':
        return sys.stdin.readline().rstrip('\n')
    _ensure_stdin_reader()
    return _stdin_queue.get()


def _readline_with_timeout(timeout):
    """Cross-platform: read a line within timeout seconds, else give up.
    Returns the line (no trailing newline) or None on timeout."""
    if os.name != 'nt':
        ready, _, _ = select.select([sys.stdin], [], [], timeout)
        if ready:
            return sys.stdin.readline().rstrip('\n')
        return None

    _ensure_stdin_reader()
    try:
        return _stdin_queue.get(timeout=timeout)
    except _queue.Empty:
        return None


def timed_input(prompt='', timeout=30, color=C.CYAN):
    _flush_pending_events()
    sys.stdout.write(f"\n{color}> {C.RESET}")
    sys.stdout.flush()
    line = _readline_with_timeout(timeout)
    if line is not None:
        _reset_idle()
        return line.strip()
    sys.stdout.write('\n')
    sys.stdout.flush()
    return None


def _countdown_label(remaining, timeout, prompt):
    return f"{C.YELLOW}[{remaining:02d}s]{C.RESET}  {prompt}"


def countdown_input(prompt, timeout=30, color=C.YELLOW):
    global _last_input_time
    _flush_pending_events()
    sys.stdout.write(f"\n{_countdown_label(timeout, timeout, prompt)}")
    sys.stdout.write(f"\n\n{C.CYAN}> {C.RESET}")
    sys.stdout.flush()

    # Live-tick the timer line in place (two rows above the input row) using
    # save/restore cursor so the user's in-progress keystrokes are undisturbed.
    stop_tick = threading.Event()

    def _tick():
        remaining = timeout
        while not stop_tick.wait(1.0):
            remaining -= 1
            if remaining < 0:
                return
            sys.stdout.write("\0337")        # save cursor position
            sys.stdout.write("\033[2A\r")    # up to the timer line, column 0
            sys.stdout.write(_countdown_label(remaining, timeout, prompt))
            sys.stdout.write("\0338")        # restore cursor position
            sys.stdout.flush()

    ticker = threading.Thread(target=_tick, daemon=True)
    ticker.start()

    line = _readline_with_timeout(timeout)
    stop_tick.set()
    if line is not None:
        _reset_idle()
        return line.strip()
    sys.stdout.write(f"\n{C.RED}[TIME]{C.RESET}\n")
    sys.stdout.flush()
    return None


def memory_flash(text, color=C.DBLUE):
    blank()
    separator('░', color=color)
    for line in text.strip().split('\n'):
        typewrite(line.strip(), speed='slow', color=color, indent=4)
    separator('░', color=color)
    blank()
    time.sleep(0.8)
    try:
        from audio import audio as _audio
        _audio.stop_sfx()
    except Exception:
        pass


def status_bar(state):
    set_sanity_level(state.sanity)
    set_plant_name(state.player_name)
    set_moral_level(state.moral)
    hp_color  = C.GREEN if state.hp > 50     else (C.YELLOW if state.hp > 25     else C.RED)
    san_color = C.CYAN  if state.sanity > 50 else (C.YELLOW if state.sanity > 25 else C.RED)
    items = len(state.inventory)
    bar = (
        f"{C.DGRAY}[ {hp_color}HP {state.hp:3d}{C.DGRAY} | "
        f"{san_color}SAN {state.sanity:3d}{C.DGRAY} | "
        f"{C.WHITE}ITEMS {items}{C.DGRAY} ]{C.RESET}"
    )
    print(bar)
    maybe_corrupted_line()


def show_inventory(state):
    separator()
    if not state.inventory:
        typewrite("  You are carrying nothing.", color=C.DGRAY)
    else:
        typewrite("INVENTORY:", color=C.CYAN, speed='instant')
        for name, data in state.inventory.items():
            typewrite(f"  {name}", color=C.WHITE, speed='instant')
            typewrite(f"    {data['desc']}", color=C.DGRAY, speed='instant')
    separator()


# ── jump scare / big flash ─────────────────────────────────────────────────────

def jumpscare(art: str, color: str = None, hold: float = 0.9):
    color = color or C.DRED
    try:
        from audio import audio as _audio
        _audio.play_jumpscare()
    except Exception:
        pass
    bell()
    clear()
    blank(2)
    sys.stdout.write(color)
    sys.stdout.write(art)
    sys.stdout.write(C.RESET)
    sys.stdout.flush()
    time.sleep(hold)
    clear()


def big_text_flash(art: str, color: str = None, flashes: int = 2):
    color = color or C.RED
    bell()
    for _ in range(flashes):
        clear()
        blank(3)
        sys.stdout.write(color + C.BOLD)
        sys.stdout.write(art)
        sys.stdout.write(C.RESET)
        sys.stdout.flush()
        time.sleep(0.35)
        clear()
        time.sleep(0.08)
    clear()
    blank(3)
    sys.stdout.write(color + C.BOLD)
    sys.stdout.write(art)
    sys.stdout.write(C.RESET)
    sys.stdout.flush()
    time.sleep(1.0)


# ── plant whisper ──────────────────────────────────────────────────────────────

def maybe_whisper(player_name: str, active: bool, chance: float = 0.12):
    """~12% chance of the plant quietly inserting the player's name mid-scene."""
    if not active or random.random() > chance:
        return
    blank()
    time.sleep(0.6)
    sys.stdout.write(C.DGREEN)
    for ch in player_name:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(0.10)
    sys.stdout.write(f".{C.RESET}\n")
    sys.stdout.flush()
    time.sleep(0.7)


# ── phone transmission ─────────────────────────────────────────────────────────

def phone_transmission(fragment: str, is_final: bool = False):
    """Interrupt the current scene with a text from 3 days ago."""
    try:
        from audio import audio as _audio
        _audio.start_transmission_static()
        _audio.play_phone_vibrate()
    except Exception:
        pass
    blank()
    separator('·', color=C.DCYAN)
    typewrite("  CRACKED PHONE  —  INCOMING MESSAGE", color=C.DCYAN, speed='instant')
    typewrite("  SOURCE: UNKNOWN     /     TIMESTAMP: 3 DAYS AGO", color=C.DGRAY, speed='instant')
    separator('·', color=C.DCYAN)
    blank()
    typewrite(f'  "{fragment}"', color=C.YELLOW, speed='slow')
    blank()
    separator('·', color=C.DCYAN)
    blank()
    try:
        from audio import audio as _audio
        if is_final:
            _audio.play_fragment_5()
        else:
            _audio.play_transmission_cutoff()
        _audio.stop_transmission()
    except Exception:
        pass


# ── idle watcher ───────────────────────────────────────────────────────────────

def start_idle_watcher(state):
    """Daemon: three escalating stages if idle after meeting the plant.
    Stage 1 @ 45s: single _ blinks and vanishes.
    Stage 2 @ 70s: GROW flashes briefly.
    Stage 3 @ 90s: plant types your name.
    Any keypress resets all stages.
    """
    global _idle_active, _idle_thread

    _idle_active = True

    def _watch():
        while _idle_active:
            time.sleep(5)
            if not _idle_active:
                break
            if not state.get_flag("met_plant"):
                continue
            idle = time.time() - _last_input_time
            if _idle_stage == 0 and idle >= 45:
                _idle_stage1()
            elif _idle_stage == 1 and idle >= 70:
                _idle_stage2()
            elif _idle_stage == 2 and idle >= 90:
                _idle_stage3(state.player_name)

    _idle_thread = threading.Thread(target=_watch, daemon=True)
    _idle_thread.start()


def stop_idle_watcher():
    global _idle_active
    _idle_active = False


def _idle_stage1():
    global _idle_stage
    _idle_stage = 1
    sys.stdout.write(f"\n  {C.DGRAY}_{C.RESET}")
    sys.stdout.flush()
    time.sleep(0.5)
    sys.stdout.write("\r   \r")
    sys.stdout.flush()


def _idle_stage2():
    global _idle_stage
    _idle_stage = 2
    blank()
    sys.stdout.write(f"{C.DGREEN}{C.DIM}  GROW{C.RESET}")
    sys.stdout.flush()
    time.sleep(0.7)
    sys.stdout.write("\r       \r")
    sys.stdout.flush()
    blank()


def _idle_stage3(player_name: str):
    _reset_idle()  # resets stage to 0 and timer

    blank()
    time.sleep(0.5)
    sys.stdout.write(C.DGREEN)
    for ch in player_name:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(0.13)
    sys.stdout.write(f"?{C.RESET}")
    sys.stdout.flush()
    time.sleep(3.5)
    blank()
    typewrite("  you're still there.", speed='crawl', color=C.DGREEN)
    blank()
