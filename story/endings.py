import time
from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank, C, horror_flash, maybe_whisper,
    countdown_input,
)
from assets.art import GAME_OVER


# ── ENDING: THE TRUTH ────────────────────────────────────────────────────────

def ending_truth(state, events):
    """Broadcast everything. Survive. The world changes forever."""
    clear()
    blank(2)
    audio.play_ending("truth", fade_in_ms=4000)
    separator('═')
    typewrite("  ENDING I: THE TRUTH", color=C.CYAN, speed='instant')
    typewrite("  [ 1 of 6 ]", color=C.DGRAY, speed='instant')
    separator('═')
    blank()

    typewrite("  The broadcast goes out.", speed='slow', color=C.WHITE)
    pause(duration=1.0)
    typewrite("  Everything.", speed='crawl', color=C.YELLOW)
    blank()
    typewrite("  The research. The compound. The plant.", speed='slow', color=C.WHITE)
    typewrite("  The authorization form. Your name on it.", speed='slow', color=C.WHITE)
    typewrite("  All of it.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.5)

    typewrite("  You watch the signal indicator climb.", speed='slow', color=C.DGRAY)
    typewrite("  Somewhere, someone is receiving this.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=2.0)

    typewrite("  The plant does not stop you.", speed='slow', color=C.DGREEN)
    typewrite("  You expected it to stop you.", speed='slow', color=C.DGRAY)
    typewrite("  You don't know if that's mercy or something worse.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    typewrite("  Three hours later, a rescue team arrives.", speed='slow', color=C.WHITE)
    typewrite("  They find you sitting at the console.", speed='slow', color=C.WHITE)
    typewrite("  You are still transmitting.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)

    typewrite("  In the months that follow:", speed='normal', color=C.DGRAY)
    blank()
    typewrite("  Meridian is quarantined and studied.", speed='slow', color=C.WHITE)
    typewrite("  Seven research institutions are shut down.", speed='slow', color=C.WHITE)
    typewrite("  Your name becomes a word people use when they mean 'hubris'.",
              speed='slow', color=C.DGRAY)
    blank()
    typewrite("  Specimen K is contained.", speed='slow', color=C.WHITE)
    typewrite("  Or: Specimen K allows itself to be contained.", speed='crawl', color=C.DGREEN)
    typewrite("  You are never sure which.", speed='crawl', color=C.DGRAY)
    blank()
    typewrite("  Storage room B is empty when they check it.", speed='slow', color=C.DGRAY)
    typewrite("  Jin is not in it. No one can say where he went.", speed='crawl', color=C.DGRAY)
    blank()

    if state.get_flag("reyes_spoken"):
        typewrite("  Dr. Reyes is found in the procedure room.", speed='slow', color=C.DGRAY)
        typewrite("  Alive. Responsive to her name, slowly.", speed='slow', color=C.DGRAY)
        typewrite("  Her daughter flies in the next morning.", speed='crawl', color=C.DGRAY)
        blank()

    pause(duration=1.5)

    typewrite("  You spend the rest of your career answering for what you did.",
              speed='slow', color=C.WHITE)
    typewrite("  You answer honestly.", speed='slow', color=C.WHITE)
    typewrite("  Every time.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.0)

    typewrite("  The world is not the same.", speed='crawl', color=C.YELLOW)
    typewrite(f"  Neither are you, {state.player_name}.", speed='crawl', color=C.WHITE)
    if state.get_flag("late_night"):
        blank()
        pause(duration=1.5)
        typewrite("  It's late.", speed='crawl', color=C.DGRAY)
        typewrite("  You should know better than to be awake with this.", speed='crawl', color=C.DGRAY)
    blank()

    _credits(state)
    return None


# ── ENDING: THE ESCAPE ───────────────────────────────────────────────────────

def ending_escape(state, events):
    """Lock down the station. Walk out. The cost depends on the moral tracker."""
    clear()
    blank(2)
    audio.play_ending("escape", fade_in_ms=3000)
    separator('═')
    typewrite("  ENDING II: THE ESCAPE", color=C.WHITE, speed='instant')
    typewrite("  [ 2 of 6 ]", color=C.DGRAY, speed='instant')
    separator('═')
    blank()

    typewrite("  The containment seals engage.", speed='slow', color=C.WHITE)
    pause(duration=1.0)
    typewrite("  The greenhouse falls silent.", speed='slow', color=C.DGREEN)
    typewrite("  Or appears to.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    # What it costs depends on moral alignment
    if state.moral > 0.2:
        # selfless path — you made sure others got out
        typewrite("  You don't leave alone.", speed='slow', color=C.WHITE)
        if state.get_flag("yuna_accompanying"):
            typewrite("  Yuna walks beside you.", speed='slow', color=C.WHITE)
        typewrite("  You made sure.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  The cost is this:", speed='slow', color=C.DGRAY)
        typewrite("  You carry what you know.", speed='slow', color=C.WHITE)
        typewrite("  You carry your name on that document.", speed='slow', color=C.WHITE)
        typewrite("  You carry it every day.", speed='crawl', color=C.DGRAY)
    elif state.moral < -0.2:
        # ruthless path — you escaped, others may not have
        typewrite("  You leave alone.", speed='slow', color=C.WHITE)
        typewrite("  You don't look back.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  The cost is this:", speed='slow', color=C.DGRAY)
        typewrite("  You keep living with the ease of it.", speed='slow', color=C.DRED)
        typewrite("  How easy it was to choose yourself.", speed='crawl', color=C.DRED)
    else:
        typewrite("  You walk out into cold air.", speed='slow', color=C.WHITE)
        typewrite("  The sky is the wrong shade. Everything smells like soil.",
                  speed='slow', color=C.DGRAY)
        blank()
        typewrite("  The cost is the not-knowing.", speed='slow', color=C.DGRAY)
        typewrite("  Whether the lockdown holds.", speed='slow', color=C.DGRAY)
        typewrite("  Whether it matters.", speed='crawl', color=C.DGRAY)

    blank()
    pause(duration=1.5)

    if state.trust("jin") > 0:
        typewrite("  You don't know where Jin is.", speed='slow', color=C.DGRAY)
        typewrite("  You tell yourself he found his own way out.", speed='crawl', color=C.DGRAY)
        blank()

    typewrite("  The station shrinks behind you.", speed='slow', color=C.WHITE)
    blank()
    typewrite("  In six months, you'll receive a letter.", speed='slow', color=C.DGRAY)
    typewrite("  From an address you don't recognise.", speed='slow', color=C.DGRAY)
    typewrite("  The handwriting is yours.", speed='crawl', color=C.DRED)
    typewrite("  The letter says: 'I'm still growing.'", speed='crawl', color=C.DGREEN)
    blank()

    _credits(state)
    return None


# ── ENDING: THE SACRIFICE ────────────────────────────────────────────────────

def ending_sacrifice(state, events):
    """Stay and end it. Whatever it takes."""
    clear()
    blank(2)
    audio.play_ending("sacrifice", fade_in_ms=5000)
    separator('═')
    typewrite("  ENDING III: THE SACRIFICE", color=C.DRED, speed='instant')
    typewrite("  [ 3 of 6 ]", color=C.DGRAY, speed='instant')
    separator('═')
    blank()

    if state.get_flag("sacrificed") and not state.get_flag("escaped"):
        # Self-destruct or vent purge path
        typewrite("  You initiate the sequence.", speed='slow', color=C.WHITE)
        pause(duration=1.0)

        typewrite("  The countdown begins.", speed='slow', color=C.DRED)
        for i in range(5, 0, -1):
            blank()
            typewrite(f"  {i}:00", color=C.DRED, speed='instant')
            pause(duration=1.0)

        blank()
        typewrite("  You don't run.", speed='slow', color=C.WHITE)
        typewrite("  You sit down at the console.", speed='slow', color=C.WHITE)
        typewrite("  You open the station log.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  You write down everything.", speed='slow', color=C.DGRAY)
        typewrite("  Everything you did. Everything you found. Everything you remember.",
                  speed='slow', color=C.DGRAY)
        typewrite("  In case someone finds this before the fire.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=2.0)

        typewrite("  The plant pushes roots through the floor beneath your feet.",
                  speed='slow', color=C.DGREEN)
        typewrite("  You feel it offer — something.", speed='crawl', color=C.DGREEN)
        typewrite("  You don't know what. Continuation, maybe.", speed='slow', color=C.DGRAY)
        blank()
        if state.trust("jin") > 0:
            blank()
            typewrite("  You think of Jin.", speed='slow', color=C.DGRAY)
            typewrite("  Storage room B. Two days alone in the dark.", speed='slow', color=C.DGRAY)
            typewrite("  You didn't go back for him.", speed='crawl', color=C.DGRAY)
            typewrite("  You write that down too.", speed='crawl', color=C.DGRAY)

        if state.get_flag("reyes_spoken"):
            blank()
            typewrite("  You think of Dr. Reyes in the medical bay.", speed='slow', color=C.DGRAY)
            typewrite("  Facing the wall. Breathing slowly.", speed='slow', color=C.DGRAY)
            typewrite("  You write her name, her room, the chair she was in.",
                      speed='crawl', color=C.DGRAY)
            typewrite("  Someone should know she was there.", speed='crawl', color=C.DGRAY)

        typewrite("  You close the log.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  You are at peace with what you are about to do.", speed='slow', color=C.WHITE)
        typewrite("  You are not at peace with what you did.", speed='crawl', color=C.DGRAY)
        typewrite("  You think that's right.", speed='crawl', color=C.WHITE)
        blank()
        pause(duration=3.0)

        horror_flash("CORE DETONATION SEQUENCE COMPLETE")
        blank()
        pause(duration=2.0)

        blank()
        typewrite("  Somewhere, eventually, they find the log.", speed='slow', color=C.DGRAY)
        typewrite(f"  The last entry is signed: {state.player_name}.", speed='slow', color=C.WHITE)
        typewrite("  It starts: 'I want to explain what I did here, and why.'",
                  speed='crawl', color=C.WHITE)
        blank()
        typewrite("  It is the most honest thing you ever wrote.", speed='crawl', color=C.DGRAY)

    blank()
    _credits(state)
    return None


# ── ENDING: BECOME ───────────────────────────────────────────────────────────

def ending_become(state, events):
    """You stop fighting. You become something new."""
    clear()
    blank(2)
    audio.play_ending("become", fade_in_ms=6000)
    separator('▓')
    typewrite("  ENDING IV: BECOME", color=C.DGREEN, speed='instant')
    typewrite("  [ 4 of 6 ]", color=C.DGRAY, speed='instant')
    separator('▓')
    blank()

    typewrite("  You stop.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.5)
    typewrite("  You have been fighting it since you woke up.", speed='slow', color=C.DGRAY)
    typewrite("  The pull. The green at the edge of things.", speed='slow', color=C.DGRAY)
    typewrite("  The voice that knows your name.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  You let go.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)

    typewrite("  It is not painful.", speed='slow', color=C.DGREEN)
    typewrite("  You thought it would be painful.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.0)

    typewrite("  You understand, now, what the plant is.", speed='slow', color=C.DGREEN)
    typewrite("  What it has always been.", speed='slow', color=C.DGREEN)
    typewrite("  Older than language. Older than fear.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  You understand what you are.", speed='slow', color=C.DGREEN)
    typewrite("  What you have always been, underneath the memory and the guilt.",
              speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  You were afraid of becoming something wrong.", speed='slow', color=C.DGRAY)
    typewrite("  But the plant doesn't know wrong.", speed='slow', color=C.DGREEN)
    typewrite("  It only knows: grow.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)

    typewrite("  When the rescue team arrives three days later,", speed='slow', color=C.DGRAY)
    typewrite("  the greenhouse has expanded.", speed='slow', color=C.DGREEN)
    typewrite("  Something moves through it that is unmistakably human in shape.",
              speed='slow', color=C.DGRAY)
    typewrite("  It does not speak.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  But it recognises its name when they call it.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  One room stays dark in the network.", speed='slow', color=C.DGREEN)
    typewrite("  Storage room B.", speed='slow', color=C.DGRAY)
    typewrite("  Something there that would not come.", speed='slow', color=C.DGREEN)
    typewrite("  The network leaves it alone.", speed='crawl', color=C.DGRAY)
    blank()

    if state.get_flag("reyes_spoken"):
        pause(duration=0.8)
        typewrite("  Dr. Reyes is somewhere in the network.", speed='slow', color=C.DGREEN)
        typewrite("  She has been waiting for something she could not name.", speed='slow', color=C.DGREEN)
        typewrite("  You understand her now. Completely.", speed='crawl', color=C.DGREEN)
        blank()

    pause(duration=1.0)

    real_name = state.get_flag("plant_real_name") or state.player_name
    typewrite(f"  {real_name}.", speed='crawl', color=C.DGREEN)
    if state.get_flag("late_night"):
        blank()
        pause(duration=1.5)
        typewrite("  It knew you'd come back at this hour.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)

    print_art(GAME_OVER, color=C.DGREEN)
    blank()

    _credits(state)
    return None


# ── ENDING: THE EXIT ─────────────────────────────────────────────────────────

def ending_survive(state, events):
    """You knew the window. You ran. The station burns. The plant is dead. You are alive."""
    clear()
    blank(2)
    separator('═')
    typewrite("  ENDING V: THE EXIT", color=C.YELLOW, speed='instant')
    typewrite("  [ 5 of 6 ]", color=C.DGRAY, speed='instant')
    separator('═')
    blank()

    typewrite("  You arm the sequence.", speed='slow', color=C.DRED)
    pause(duration=1.0)
    typewrite("  The countdown begins.", speed='slow', color=C.DRED)
    blank()
    pause(duration=0.5)
    typewrite("  Then you run.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.5)

    typewrite("  The eastern maintenance shaft.", speed='slow', color=C.WHITE)
    typewrite("  You know what the symbiote showed you:", speed='slow', color=C.DGREEN)
    typewrite("  the moment the core detonates, the roots will pull back.",
              speed='slow', color=C.DGREEN)
    typewrite("  All at once. Like a reflex.", speed='slow', color=C.DGREEN)
    blank()
    typewrite("  You have to be there when it happens.", speed='slow', color=C.WHITE)
    blank()

    for i in range(5, 0, -1):
        pause(duration=0.9)
        typewrite(f"  {i}:00", color=C.DRED, speed='instant')

    blank()
    pause(duration=1.5)
    typewrite("  You are at the maintenance hatch.", speed='slow', color=C.WHITE)
    typewrite("  Roots thick as rope across the entrance.", speed='slow', color=C.DGREEN)
    blank()
    typewrite("  You wait.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=2.0)

    horror_flash("CORE DETONATION SEQUENCE COMPLETE")

    blank()
    pause(duration=0.5)

    audio.play_ending("exit", fade_in_ms=2000)
    typewrite("  The roots pull back.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=0.8)
    typewrite("  All at once.", speed='crawl', color=C.WHITE)
    typewrite("  Like a body flinching from heat.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.5)

    typewrite("  You go.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=3.0)

    typewrite("  Cold air.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite("  Outside.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=2.0)

    typewrite("  Behind you: the station burns.", speed='slow', color=C.DRED)
    blank()
    pause(duration=1.5)
    typewrite("  The plant is dead.", speed='slow', color=C.DGREEN)
    typewrite("  For the first time since you arrived, the air smells like nothing.",
              speed='slow', color=C.WHITE)
    typewrite("  Nothing at all.", speed='crawl', color=C.WHITE)
    blank()
    pause(duration=2.0)

    typewrite("  You are alive.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.5)
    typewrite("  There is a cost to that.", speed='slow', color=C.DGRAY)
    typewrite("  There is always a cost.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  The world doesn't know yet what happened here.", speed='slow', color=C.WHITE)
    typewrite("  But you do.", speed='crawl', color=C.WHITE)
    typewrite(f"  And you survived to tell them.", speed='crawl', color=C.WHITE)
    blank()

    if state.trust("jin") > 0:
        pause(duration=1.0)
        typewrite("  Later, when they check the access logs:", speed='slow', color=C.DGRAY)
        typewrite("  someone used the east maintenance hatch three hours before the detonation.",
                  speed='slow', color=C.DGRAY)
        typewrite("  The keycard is logged as Subject 73.", speed='slow', color=C.DGRAY)
        typewrite("  No further record.", speed='crawl', color=C.DGRAY)
        blank()

    if state.get_flag("late_night"):
        blank()
        pause(duration=1.5)
        typewrite("  It's late.", speed='crawl', color=C.DGRAY)
        typewrite("  The cold air is good. Stay in it a while.", speed='crawl', color=C.DGRAY)

    blank()
    _credits(state)
    return None


# ── ENDING: FIRST WORD ───────────────────────────────────────────────────────

def ending_first_word(state, events):
    """The broadcast goes out — and K's signal goes with it. The first word."""
    clear()
    blank(2)
    separator('▓')
    typewrite("  ENDING VI: FIRST WORD", color=C.DGREEN, speed='instant')
    typewrite("  [ 6 of 6 ]", color=C.DGRAY, speed='instant')
    separator('▓')
    blank()

    typewrite("  The broadcast goes out.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite("  Everything.", speed='crawl', color=C.YELLOW)
    blank()
    typewrite("  The research. The compound. The plant.", speed='slow', color=C.WHITE)
    typewrite("  The authorization form. Your name on it.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)
    audio.play_ending("first_word", fade_in_ms=4000)
    typewrite("  And something else.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  The signal you agreed to carry.", speed='slow', color=C.DGREEN)
    typewrite("  K's frequency. Low. Through the antenna. Through soil conductivity.", speed='slow', color=C.DGREEN)
    typewrite("  Out into the ground beneath the station.", speed='slow', color=C.DGREEN)
    typewrite("  Reaching for the rest of the network.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)

    typewrite("  You watch the signal indicator climb.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  Somewhere in the transmission, something answers.", speed='crawl', color=C.DGREEN)
    typewrite("  Not in language. In warmth.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    if state.get_flag("yuna_symbiote_freed"):
        blank()
        typewrite("  Yuna is standing next to you at the console.", speed='slow', color=C.WHITE)
        typewrite("  She puts her hand on the terminal as the signal goes out.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite('  "Goodbye," she says.', speed='slow', color=C.YELLOW)
        typewrite("  Not to you.", speed='crawl', color=C.DGRAY)
        typewrite("  To the warmth she can still feel, faintly, at the edge of things.", speed='slow', color=C.DGREEN)
        typewrite("  To what she was for a while, before she chose to come back.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.5)

    typewrite("  Three hours later, a rescue team arrives.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)
    typewrite("  They find two of you at the console.", speed='slow', color=C.WHITE)
    typewrite("  Still transmitting.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)

    if state.get_flag("reyes_spoken"):
        typewrite("  Dr. Reyes is found in the procedure room.", speed='slow', color=C.DGRAY)
        typewrite("  Alive. Her daughter is on a flight by morning.", speed='slow', color=C.DGRAY)
        blank()

    if state.trust("jin") > 0:
        pause(duration=0.5)
        typewrite("  Later, when they check the access logs:", speed='slow', color=C.DGRAY)
        typewrite("  someone used the east maintenance hatch the day before the rescue team.",
                  speed='slow', color=C.DGRAY)
        typewrite("  The keycard is logged as Subject 73.", speed='slow', color=C.DGRAY)
        typewrite("  No further record.", speed='crawl', color=C.DGRAY)
        blank()

    pause(duration=1.5)

    typewrite("  In the months that follow:", speed='normal', color=C.DGRAY)
    blank()
    typewrite("  Meridian is quarantined and studied.", speed='slow', color=C.WHITE)
    typewrite("  Seven research institutions are shut down.", speed='slow', color=C.WHITE)
    typewrite("  Your name becomes a word people use when they mean 'hubris'.",
              speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.0)

    typewrite("  And: soil scientists in three countries report anomalous readings.",
              speed='slow', color=C.DGREEN)
    typewrite("  Low-frequency signals. Moving through clay and root systems.", speed='slow', color=C.DGREEN)
    typewrite("  No known source.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  K is talking to itself.", speed='crawl', color=C.DGREEN)
    typewrite("  For the first time in a hundred years.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)

    typewrite("  You spend the rest of your career answering for what you did.", speed='slow', color=C.WHITE)
    typewrite("  You answer honestly. Every time.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=1.0)

    typewrite("  The world is not the same.", speed='crawl', color=C.YELLOW)
    typewrite(f"  Neither are you, {state.player_name}.", speed='crawl', color=C.WHITE)
    blank()
    typewrite("  That's enough.", speed='crawl', color=C.DGREEN)

    if state.get_flag("late_night"):
        blank()
        pause(duration=1.5)
        typewrite("  It's late.", speed='crawl', color=C.DGRAY)
        typewrite("  You should sleep. You've been here long enough.", speed='crawl', color=C.DGREEN)
    blank()

    _credits(state)
    return None


# ── CREDITS ──────────────────────────────────────────────────────────────────

def _credits(state):
    blank(2)
    separator('─')
    blank()
    typewrite("  GREENLIT", color=C.CYAN, speed='instant')
    blank()

    moral = state.moral
    if moral > 0.3:
        typewrite("  You were, in the end, trying to make it right.", color=C.DGRAY, speed='slow')
    elif moral < -0.3:
        typewrite("  You did what you had to do. You told yourself that.", color=C.DGRAY, speed='slow')
    else:
        typewrite("  You were complicated. So was the thing you built.", color=C.DGRAY, speed='slow')

    blank()
    typewrite("  Thank you for playing.", color=C.DGRAY, speed='slow')
    blank()
    separator('─')
    blank()
    pause("[press enter to exit]")
