from audio import audio
from engine.display import (
    typewrite, clear, pause, separator, blank,
    get_input, status_bar, C
)
from engine.parser import matches, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from engine.desktop import send_note
from ai.narrator import narrator_improvise


_JOURNALS = {
    1: (
        "NOTEBOOK 1",
        [
            ("  Week 1. GX-7 shows consistent mycorrhizal propagation in sterile media.", C.DGRAY),
            ("  Airborne transmission at 0.3% — within safe parameters.", C.DGRAY),
            ("  K is responding to acoustic stimuli. Formally noted as incidental.", C.DGRAY),
            ("  I do not yet have language for what it is responding to.", C.WHITE),
        ]
    ),
    2: (
        "NOTEBOOK 2",
        [
            ("  The substrate integration data from Phase 1 is extraordinary.", C.DGRAY),
            ("  Subjects report sensory expansion. Calm. The absence of fear.", C.DGRAY),
            ("  I keep writing 'incidental' in the margins.", C.WHITE),
            ("  I have not yet asked what it would mean if it wasn't.", C.DGRAY),
        ]
    ),
    3: (
        "NOTEBOOK 3",
        [
            ("  What if integration were voluntary?", C.WHITE),
            ("  Not as a symptom. As a choice.", C.DGRAY),
            ("  I raised the question in the Phase 2 debrief.", C.DGRAY),
            ("  No one wrote it down. I didn't push.", C.DRED),
            ("  That was the first mistake.", C.DRED),
        ]
    ),
    4: (
        "NOTEBOOK 4",
        [
            ("  Phase 2 reclassifications went through.", C.DGRAY),
            ("  I reviewed the numbers. Eighteen people.", C.DGRAY),
            ("  The signature on the reclassification form was not mine.", C.WHITE),
            ("  I told myself: someone more senior, someone with the full picture.", C.DRED),
            ("  I have spent four months not thinking about that.", C.DRED),
        ]
    ),
    5: (
        "NOTEBOOK 5",
        [
            ("  I have made a decision.", C.WHITE),
            ("  If Phase 3 proceeds — and it will proceed —", C.DGRAY),
            ("  I will not watch it from outside.", C.DGRAY),
            ("  I put myself on the list.", C.DRED),
            ("  Not because I believe it's safe.", C.DRED),
            ("  Because I believe I should have to know.", C.WHITE),
        ]
    ),
    6: (
        "NOTEBOOK 6",
        [
            ("  It is warm.", C.DGREEN),
            ("  That is the only word I have for it.", C.DGREEN),
            ("  Not metaphorically. Physically warm.", C.DGRAY),
            ("  Like standing in afternoon light.", C.DGREEN),
            ("  I am still here. I am not less.", C.WHITE),
            ("  I am not sure yet what I am more of.", C.DGRAY),
        ]
    ),
    7: (
        "NOTEBOOK 7",
        [
            ("  K is old.", C.DGREEN),
            ("  Older than the station. Older than the research.", C.DGREEN),
            ("  I think it has been trying to say something for a very long time.", C.WHITE),
            ("  It can only say it through what it does to the people inside its range.", C.DGRAY),
            ("  That is an imperfect medium for what it wants to communicate.", C.DGREEN),
            ("  I think it knows that.", C.WHITE),
            ("  I think it is sorry about it.", C.DGREEN),
        ]
    ),
}


def voss_lab_scene(state, events):
    audio.play_ambient("voss_lab")
    clear()
    blank()
    typewrite("  DR. VOSS — PRIVATE LABORATORY", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  Small. Cluttered in the precise way of someone who knows", speed='slow', color=C.WHITE)
    typewrite("  exactly where everything is.", speed='slow', color=C.DGRAY)
    typewrite("  A workbench. A wall of sealed specimen jars. Seven notebooks in a row.",
              speed='slow', color=C.WHITE)
    typewrite("  A desk in the corner. An envelope on it, unsealed.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=0.5)

    state.flag("voss_lab_visited")
    return _voss_lab_loop(state, events)


def _voss_lab_loop(state, events):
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
            from engine.help import show_scene_help
            show_scene_help('voss_lab', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  read the notebooks. read the letter. look around. leave.",
                      color=C.DGRAY, speed='slow')
            continue

        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif matches(choice, 'notebook', 'journal', 'notes', 'book', 'notebooks'):
            _read_journals(state, choice)

        elif matches(choice, 'letter', 'envelope', 'unsent', 'desk', 'note', 'paper'):
            _unsent_letter(state)

        elif matches(choice, 'specimen', 'jar', 'jars', 'samples', 'wall', 'shelves'):
            _specimen_wall(state)

        elif matches(choice, 'leave', 'exit', 'go', 'back', 'control', 'out'):
            events.cancel_all()
            return "control_room"

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_voss_lab(state)

        else:
            narrator_improvise(choice, "voss_lab", state)


def _hint_voss_lab(state):
    blank()
    typewrite("  Seven notebooks in a row on the workbench.", color=C.WHITE, speed='slow')
    if not state.get_flag("voss_unsent_letter_found"):
        typewrite("  An envelope on the desk. Unsealed. Your name isn't on it.", color=C.WHITE, speed='slow')
    typewrite("  A wall of specimen jars. Sealed. Labeled.", color=C.DGRAY, speed='slow')
    blank()


def _read_journals(state, choice):
    blank()

    read_any = any(state.get_flag(f"voss_journal_{n}") for n in range(1, 8))

    num = None
    for n in range(1, 8):
        if str(n) in choice or f"notebook {n}" in choice.lower() or f"journal {n}" in choice.lower():
            num = n
            break

    if num is None:
        if not read_any:
            typewrite("  Seven notebooks. Numbered spines.", speed='slow', color=C.WHITE)
            typewrite("  Which one? (type a number 1-7)", speed='slow', color=C.DGRAY)
            blank()
            return
        else:
            typewrite("  Seven notebooks. Which one? (type a number 1-7)", color=C.DGRAY, speed='slow')
            blank()
            return

    flag = f"voss_journal_{num}"
    title, lines = _JOURNALS[num]

    separator('·')
    typewrite(f"  {title}", color=C.DCYAN, speed='instant')
    blank()
    for text, color in lines:
        typewrite(text, color=color, speed='slow')
    separator('·')
    blank()

    if not state.get_flag(flag):
        state.flag(flag)
        state.shock(3 if num not in (6, 7) else 5)

    if num == 7 and not state.get_flag("voss_journal_7_noted"):
        blank()
        typewrite("  The last entry cuts off mid-page.", speed='slow', color=C.DGRAY)
        typewrite("  The rest of the notebook is blank.", speed='crawl', color=C.DGRAY)
        state.flag("voss_journal_7_noted")

    pause()


def _unsent_letter(state):
    blank()

    if not state.get_flag("voss_unsent_letter_found"):
        typewrite("  The envelope on the desk.", speed='slow', color=C.WHITE)
        typewrite("  No name on the front. No stamp. It was never going to be sent.",
                  speed='slow', color=C.DGRAY)
        blank()
        pause(duration=0.8)
        typewrite("  You open it.", speed='slow', color=C.DGRAY)
        blank()

        separator('·')
        typewrite(f"  {state.player_name} —", color=C.WHITE, speed='instant')
        blank()
        typewrite("  I think what you did was right.", color=C.DGRAY, speed='slow')
        blank()
        typewrite("  Not for the reasons you think. You did it because you believed in the work",
                  color=C.DGRAY, speed='slow')
        typewrite("  and you were afraid of what it would mean if it went wrong and you weren't",
                  color=C.DGRAY, speed='slow')
        typewrite("  inside it. I know you. That's why you put yourself on the list.", color=C.DGRAY, speed='slow')
        blank()
        typewrite("  But I think it was right for a different reason.", color=C.WHITE, speed='slow')
        blank()
        typewrite("  You gave yourself the chance to choose again.", color=C.DGRAY, speed='slow')
        typewrite("  Without the memory. Without the belief getting in the way.", color=C.DGRAY, speed='slow')
        blank()
        typewrite("  I don't know which choice you'll make when you get here.", color=C.DGRAY, speed='slow')
        typewrite("  I know you'll make one.", color=C.WHITE, speed='slow')
        blank()
        typewrite("  That's enough. That's always been enough.", color=C.WHITE, speed='crawl')
        blank()
        typewrite("  I'm sorry I didn't tell you sooner what K was trying to say.", color=C.DGRAY, speed='slow')
        typewrite("  I thought we had more time.", color=C.DGRAY, speed='slow')
        blank()
        typewrite("  — E", color=C.YELLOW, speed='crawl')
        separator('·')
        blank()

        state.flag("voss_unsent_letter_found")
        state.flag("k_communication_known")
        state.shock(10)
        send_note("voss_letter", state.player_name, delay=0, state=state)

        blank()
        typewrite("  She knew you would come.", speed='crawl', color=C.DGRAY)
        typewrite("  She wrote this before the integration.", speed='crawl', color=C.DGRAY)
        typewrite("  She addressed it to you anyway.", speed='crawl', color=C.WHITE)
        blank()

    else:
        typewrite("  The letter. You've read it.", color=C.DGRAY, speed='slow')
        typewrite('  "That\'s always been enough."', color=C.YELLOW, speed='slow')

    blank()
    pause()


def _specimen_wall(state):
    blank()
    typewrite("  Sealed specimen jars. Dozens of them.", speed='slow', color=C.WHITE)
    typewrite("  Each labeled with a date and a substrate variant code.", speed='slow', color=C.DGRAY)
    blank()

    if not state.get_flag("voss_specimens_noted"):
        typewrite("  The earliest ones are from eleven years ago.", speed='slow', color=C.DGRAY)
        typewrite("  Long before Project GREENLIT. Long before the trials.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  She has been watching it grow for a long time.", speed='crawl', color=C.WHITE)
        typewrite("  The last jar is labeled: K-ORIGINAL. SPECIMEN: MERIDIAN, YEAR 0.",
                  speed='slow', color=C.DGREEN)
        typewrite("  The jar is empty.", speed='crawl', color=C.DRED)
        blank()
        state.flag("voss_specimens_noted")
        state.shock(4)
    else:
        typewrite("  Eleven years of samples.", color=C.DGRAY, speed='slow')
        typewrite("  The last jar is empty. K-ORIGINAL.", color=C.DRED, speed='slow')

    blank()
    pause()
