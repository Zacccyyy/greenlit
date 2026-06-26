import os
import platform
import subprocess
import threading
import time
from pathlib import Path

DESKTOP = Path.home() / "Desktop"

_NOTE_FILENAMES = {
    "wake_up":       "DATA_ENTRY_001.txt",
    "wake_up_late":  "DATA_ENTRY_001.txt",
    "almost_there":  "DATA_ENTRY_002.txt",
    "they_lie":      "DATA_ENTRY_003.txt",
    "the_experiment":"DATA_ENTRY_004.txt",
    "final":         "DATA_ENTRY_005.txt",
    "accounting":    "DATA_ENTRY_006.txt",
    "voss_letter":   "DATA_ENTRY_007.txt",
}

_NOTE_NUMBERS = {
    "wake_up": "001", "wake_up_late": "001",
    "almost_there": "002", "they_lie": "003",
    "the_experiment": "004", "final": "005",
    "accounting": "006", "voss_letter": "007",
}

def _header(note_id: str) -> str:
    n = _NOTE_NUMBERS.get(note_id, "000")
    return (
        f"MERIDIAN STATION — RECOVERED DATA ENTRY {n}\n"
        f"─────────────────────────────────────────────\n"
        f"\n"
    )


# note_id -> callable(player_name) -> str
NOTES: dict = {

    "wake_up": lambda n: f"""wake up {n}

you signed the order.
you chose this.
you chose ALL of this.

— {n}
""",

    "wake_up_late": lambda n: f"""wake up {n}

it's late.
this is the wrong hour for this.

you signed the order.
you chose this.
you chose ALL of this.

it knows you're awake right now.

— {n}
""",

    "they_lie": lambda n: f"""one of them is gone.
has been gone for days.

you have been talking to it.
it has been answering you.

do not trust what moves in the green.

— {n}
""",

    "the_experiment": lambda n: f"""MERIDIAN INTERNAL — CLASSIFIED
Project SUBSTRATE: Phase 3

Behavioral modification via Compound GX-7
(synthesised from Specimen K, Greenhouse B)

All station staff designated as subjects.
Consent: WAIVED.

Authorized by:  {n}
Date: March 3rd

you did this.
you did this.
YOU DID THIS.
""",

    "almost_there": lambda n: f"""you are almost remembering.

it hurts because you want to forget.
it hurts because you SHOULD forget.

but you made a choice
and choices don't disappear just because you do.

find the greenhouse.
find what you grew.

— {n}
""",

    "final": lambda n: f"""there is no version of this where you leave clean.

you know what you are.
you know what you did.
you know what is still growing.

the question is what you do with that.

the question is who you want to be
now that you know who you were.

— {n}
""",

    "accounting": lambda n: f"""PHASE 2 TRIAL — SUBJECT COUNT: 24
INTEGRATION EVENTS: 18
RECLASSIFIED: 18
PHASE 3 AUTHORISED: YES

PHASE 3 TRIAL — SUBJECT COUNT: 8
INTEGRATION EVENTS: 7
DECEASED: 2
UNCONTROLLED: 1
AMNESIAC: 1

TOTAL SUBJECTS AFFECTED: 32

No names. No dates. No sender.
""",

    "voss_letter": lambda n: f"""{n} —

I think what you did was right.

Not for the reasons you think. You did it because you believed in the work
and you were afraid of what it would mean if it went wrong and you weren't
inside it. I know you. That's why you put yourself on the list.

But I think it was right for a different reason.

You gave yourself the chance to choose again. Without the memory.
Without the belief getting in the way.

I don't know which choice you'll make when you get here.
I know you'll make one.

That's enough. That's always been enough.

I'm sorry I didn't tell you sooner what K was trying to say.
I thought we had more time.

— E
""",
}


TRANSMISSION_FRAGMENTS = [
    "subject 77 is still responding. how is that possible.",
    "it is in the water. it has been in the water for weeks.",
    "I think it knows we are counting the subjects. I think it knows.",
    "do not let it end here. please. whatever you do do not",
    "she signed it. i watched her sign it. i don't think she knew what she was signing.",
    "day 18. something in the peripheral vision. not sure if it is real.",
]


def send_note(note_id: str, player_name: str, delay: float = 0, state=None):
    """Write a note to ~/Desktop, optionally after a delay. Silently skips if already sent."""
    if state is not None:
        if note_id in state.notes_sent:
            return
        state.notes_sent.add(note_id)

    if delay > 0:
        def _delayed():
            time.sleep(delay)
            _write(note_id, player_name)
        t = threading.Thread(target=_delayed, daemon=True)
        t.start()
    else:
        _write(note_id, player_name)


def _write(note_id: str, player_name: str):
    fn = NOTES.get(note_id)
    if fn is None:
        return
    try:
        filename = _NOTE_FILENAMES.get(note_id, f"DATA_ENTRY_{note_id}.txt")
        path = DESKTOP / filename
        content = _header(note_id) + fn(player_name)
        path.write_text(content)
        _open_file(path)
    except Exception:
        pass


def _open_file(path: Path):
    """Open the file in the system default text editor, non-blocking."""
    try:
        from audio import audio as _audio
        _audio.play_desktop_chime()
    except Exception:
        pass
    try:
        from engine.display import typewrite, pause, C
        typewrite("  [ DATA ENTRY SAVED — file opened on desktop ]", color=C.DGRAY, speed='instant')
        time.sleep(0.3)
    except Exception:
        pass
    try:
        system = platform.system()
        if system == "Darwin":
            subprocess.Popen(["open", str(path)])
        elif system == "Windows":
            os.startfile(str(path))
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception:
        pass


def check_accounting_note(state, events=None):
    """Schedule the accounting desktop note when moral drops to -0.4 for the first time."""
    if state.moral > -0.4:
        return
    if "accounting" in state.notes_sent:
        return
    if events is not None:
        events.schedule(
            "accounting_note", 10,
            lambda: send_note("accounting", state.player_name, state=state)
        )
    else:
        send_note("accounting", state.player_name, delay=10, state=state)
