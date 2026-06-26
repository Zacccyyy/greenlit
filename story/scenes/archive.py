from audio import audio
from engine.display import (
    typewrite, clear, pause, separator, blank,
    get_input, status_bar, C
)
from engine.parser import matches, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from engine.combat import mercy_combat, phase2_subject_okafor
from ai.narrator import narrator_improvise


_OKAFOR_MERCY_TEXT = """You do nothing.

You lower what you were holding and you wait.

She exhales — not relief, exactly.
More like the breath she had been holding for six weeks.

The emergency contact listed in her file. Someone is waiting for her.
You hope they still are."""

_OKAFOR_PLEA = "I had a name. I still — I had a name."

_OKAFOR_SYMBIOTE = (
    "If symbiote_absorbed: you feel it reach toward her. Recognition — she was Phase 2. "
    "She recognizes something in you too. A shared vocabulary of what was taken."
)

_OKAFOR_LINES = [
    "She is standing between you and the filing cabinet. Not blocking it. Just standing.",
    "She looks at your hands. Then at you.",
    "She says something — not words exactly, but the cadence of a question.",
    _OKAFOR_PLEA,
    _OKAFOR_PLEA,
]


def archive_scene(state, events):
    audio.play_ambient("archive")
    clear()
    blank()
    typewrite("  ARCHIVE — RESEARCH RECORDS", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  Cold. Dry. The kind of room that takes pride in orderliness.", speed='slow', color=C.WHITE)
    typewrite("  Steel shelving floor to ceiling. Files arranged by year and project code.",
              speed='slow', color=C.DGRAY)
    typewrite("  A single desk at the far end. A photograph on the wall above it.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.5)

    state.flag("archive_visited")
    return _archive_loop(state, events)


def _archive_loop(state, events):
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
            show_scene_help('archive', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  examine the research files. look at the phase 2 records. find jin's report.",
                      color=C.DGRAY, speed='slow')
            typewrite("  read voss's proposal. look at the photograph. leave.",
                      color=C.DGRAY, speed='slow')
            continue

        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif matches(choice, 'research', 'files', 'general', 'shelves', 'shelf', 'filing') \
                and not matches(choice, 'phase', 'jin', 'voss', 'okafor', 'cabinet'):
            _research_files(state)

        elif matches(choice, 'phase 2', 'phase2', 'classified', 'reclassif') \
                or (matches(choice, 'files') and state.get_flag("knows_phase2_buried") and
                    not state.get_flag("archive_phase2_read")):
            _phase2_records(state)

        elif matches(choice, 'jin', 'subject 73', '73', 'report', 'cabinet', 'personnel'):
            _jin_report(state)

        elif matches(choice, 'voss', 'proposal', 'phase 3', 'phase3', 'desk', 'folder'):
            _voss_proposal(state)

        elif matches(choice, 'photograph', 'photo', 'picture', 'wall', 'image', 'frame'):
            _photograph(state)

        elif matches(choice, 'okafor', 'figure', 'person', 'woman', 'standing') \
                and not state.phase2_encounters["okafor"]["met"]:
            _okafor_combat(state)

        elif matches(choice, 'leave', 'exit', 'go', 'back', 'lab', 'out'):
            events.cancel_all()
            return "lab_wing"

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_archive(state)

        else:
            narrator_improvise(choice, "archive", state)


def _hint_archive(state):
    blank()
    typewrite("  Rows of steel shelving. Files in order.", color=C.WHITE, speed='slow')
    if not state.get_flag("archive_phase2_read"):
        typewrite("  A section with different labeling. Phase 2. Older.", color=C.DGRAY, speed='slow')
    if not state.get_flag("jin_report_read"):
        typewrite("  A filing cabinet along the east wall. Station personnel records.", color=C.WHITE, speed='slow')
    if not state.get_flag("voss_proposal_read"):
        typewrite("  A thick folder on the desk. Open to a proposal document.", color=C.WHITE, speed='slow')
    if not state.get_flag("archive_photo_seen"):
        typewrite("  A photograph on the wall above the desk.", color=C.WHITE, speed='slow')
    if not state.phase2_encounters["okafor"]["met"]:
        typewrite("  Something near the back shelves. Standing. Still.", color=C.DRED, speed='crawl')
    blank()


def _research_files(state):
    blank()
    typewrite("  The general research archive.", speed='slow', color=C.WHITE)
    typewrite("  Project codes. Integration monitoring logs. Environmental impact assessments.",
              speed='slow', color=C.DGRAY)
    blank()

    if not state.get_flag("archive_general_read"):
        typewrite("  The reports are meticulous. Every variable tracked.", speed='slow', color=C.DGRAY)
        typewrite("  The compound's growth rate. Atmospheric composition. Soil conductivity.",
                  speed='slow', color=C.DGRAY)
        blank()
        typewrite("  What's absent is harder to name.", speed='crawl', color=C.WHITE)
        typewrite("  No ethics review. No independent oversight. No second opinions.",
                  speed='slow', color=C.DGRAY)
        typewrite("  The project moved fast and called it efficiency.", speed='crawl', color=C.DGRAY)
        blank()
        state.flag("archive_general_read")
        state.shock(3)
    else:
        typewrite("  Everything meticulous. Everything missing the same things.", color=C.DGRAY, speed='slow')

    blank()
    pause()


def _phase2_records(state):
    blank()

    if not state.get_flag("archive_phase2_read"):
        typewrite("  The Phase 2 section.", speed='slow', color=C.WHITE)
        typewrite("  Older. Thinner files. Twenty-four subjects — 46 through 69.",
                  speed='slow', color=C.DGRAY)
        blank()
        separator('·')
        typewrite("  SUBSTRATE TRIAL — PHASE 2 / OUTCOME SUMMARY", color=C.DCYAN, speed='instant')
        blank()
        typewrite("  18 subjects: RECLASSIFIED — NOT APPLICABLE TO PHASE 3 PARAMETERS",
                  color=C.DRED, speed='slow')
        typewrite("  6 subjects: ADVANCED TO PHASE 3", color=C.DGRAY, speed='instant')
        blank()
        typewrite("  Authorising signature:", color=C.DGRAY, speed='slow')
        typewrite(f"  {state.player_name}", color=C.DRED, speed='crawl')
        separator('·')
        blank()
        state.flag("archive_phase2_read")
        state.flag("knows_phase2_buried")
        state.shock(10)

        blank()
        typewrite("  Behind the summary: a memo.", speed='slow', color=C.WHITE)
        typewrite("  To: Dr. Voss. From: [no name].", speed='slow', color=C.DGRAY)
        blank()
        separator('·')
        typewrite("  [INTERNAL MEMO]", color=C.DGRAY, speed='instant')
        typewrite('  "Regarding Subject 77: the subject refused reclassification.', color=C.DGRAY, speed='slow')
        typewrite('   Granted continued participation on verbal commitment only.', color=C.DGRAY, speed='slow')
        typewrite('   Recommend additional monitoring."', color=C.DGRAY, speed='slow')
        blank()
        typewrite("  The memo is unsigned.", speed='slow', color=C.DGRAY)
        typewrite("  Dated three weeks before Phase 3 began.", speed='slow', color=C.DGRAY)
        separator('·')
        blank()
        state.shock(5)

    else:
        typewrite("  You've already read the Phase 2 summary.", color=C.DGRAY, speed='slow')
        typewrite(f"  Your name on the reclassification. Eighteen people.", speed='crawl', color=C.DRED)

    blank()
    pause()


def _jin_report(state):
    blank()

    if not state.get_flag("jin_report_read"):
        typewrite("  Station personnel — incident reports.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  One folder near the front. Filed within the last few days.", speed='slow', color=C.DGRAY)
        blank()
        separator('·')
        typewrite("  [INCIDENT REPORT — SUBJECT 73 / PARK, JIN]", color=C.DCYAN, speed='instant')
        typewrite("  Filed: Day 2 of containment.", color=C.DGRAY, speed='instant')
        blank()
        typewrite('  "I have isolated myself in Storage Room B as instructed.', color=C.DGRAY, speed='slow')
        typewrite('   I have filed a status report every six hours via the internal system.',
                  color=C.DGRAY, speed='slow')
        typewrite('   None have received a response."', color=C.DGRAY, speed='slow')
        blank()
        typewrite("  Access log, attached:", color=C.DGRAY, speed='slow')
        typewrite(f"  — Report opened by: {state.player_name}", color=C.DRED, speed='instant')
        typewrite("  — Response filed: [none]", color=C.DRED, speed='crawl')
        separator('·')
        blank()
        state.flag("jin_report_read")
        state.flag("jin_knows_player_saw")
        state.shock(8)

        if state.trust("jin") > 0:
            blank()
            typewrite("  He filed it every six hours.", speed='crawl', color=C.DGRAY)
            typewrite("  You opened it.", speed='crawl', color=C.DRED)
            typewrite("  You did not respond.", speed='crawl', color=C.DRED)
            blank()

    else:
        typewrite("  Jin's incident report. Your name in the access log.", color=C.DGRAY, speed='slow')
        typewrite("  Response: none.", speed='crawl', color=C.DRED)

    blank()
    pause()


def _voss_proposal(state):
    blank()

    if not state.get_flag("voss_proposal_read"):
        typewrite("  The folder on the desk.", speed='slow', color=C.WHITE)
        typewrite("  SUBSTRATE TRIAL — PHASE 3: PROPOSAL AND ETHICAL FRAMEWORK",
                  speed='slow', color=C.DGRAY)
        blank()
        typewrite("  Fifty-three pages. Dense. Authoritative.", speed='slow', color=C.DGRAY)
        typewrite("  You read the summary.", speed='slow', color=C.DGRAY)
        blank()
        separator('·')
        typewrite("  [EXECUTIVE SUMMARY]", color=C.DCYAN, speed='instant')
        typewrite('  "Phase 3 represents a controlled, consensual integration study.', color=C.DGRAY, speed='slow')
        typewrite('   Thirty participants selected from Phase 2 candidates who demonstrated',
                  color=C.DGRAY, speed='slow')
        typewrite('   stable integration markers. Full informed consent obtained."',
                  color=C.DGRAY, speed='slow')
        blank()
        typewrite("  A margin note, in red ink:", color=C.DGRAY, speed='slow')
        typewrite('  "The ethics question is political, not scientific. —E"', color=C.YELLOW, speed='crawl')
        separator('·')
        blank()
        state.flag("voss_proposal_read")
        state.shock(6)

        if state.get_flag("voss_confronted"):
            blank()
            typewrite("  E. Dr. Elara Voss.", speed='crawl', color=C.DGRAY)
            typewrite("  You know her handwriting now.", speed='crawl', color=C.DGRAY)
            blank()

    else:
        typewrite("  The Phase 3 proposal. Voss's margin note in red.", color=C.DGRAY, speed='slow')
        typewrite('  "The ethics question is political, not scientific."', color=C.YELLOW, speed='slow')

    blank()
    pause()


def _photograph(state):
    blank()

    if not state.get_flag("archive_photo_seen"):
        typewrite("  The photograph on the wall.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=0.8)
        typewrite("  Two people. Younger.", speed='slow', color=C.WHITE)
        typewrite("  Laughing — genuinely, not for the camera.", speed='slow', color=C.DGRAY)
        blank()
        typewrite("  A whiteboard behind them. Equations.", speed='slow', color=C.WHITE)
        typewrite("  For something that doesn't exist yet in the photograph.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  You recognise one of them.", speed='crawl', color=C.WHITE)
        blank()
        pause(duration=0.8)
        typewrite(f"  It's you.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=0.5)
        typewrite("  The other one is Dr. Voss.", speed='slow', color=C.DGRAY)
        typewrite("  You were laughing at the same thing.", speed='slow', color=C.DGRAY)
        typewrite("  Whatever came after this, there was this first.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.5)
        state.flag("archive_photo_seen")
        state.shock(5)

    else:
        typewrite("  The photograph. You and Voss, younger.", color=C.DGRAY, speed='slow')
        typewrite("  Laughing at something you've forgotten.", color=C.DGRAY, speed='slow')

    blank()
    pause()


def _okafor_combat(state):
    blank()
    typewrite("  The figure near the back shelves.", speed='slow', color=C.WHITE)
    typewrite("  She has been standing there since you entered.", speed='slow', color=C.DGRAY)
    typewrite("  She turns as you approach.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  A name tag still clipped to her coat.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  SUBJECT 58. DR. SABLE OKAFOR.", color=C.DRED, speed='crawl')
    blank()
    pause(duration=1.2)

    state.phase2_encounters["okafor"]["met"] = True

    weapon_name = ""
    weapon_bonus = 0
    for inv_name in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(inv_name):
            weapon_name = inv_name
            weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[inv_name]
            break

    result = mercy_combat(
        state=state,
        enemy=phase2_subject_okafor(),
        mercy_threshold=8,
        subject_name="Dr. Sable Okafor",
        plea_line=_OKAFOR_PLEA,
        info_line="Subject 58. Phase 2. Your signature is on her reclassification.",
        mercy_text=_OKAFOR_MERCY_TEXT,
        mercy_flag="granted_mercy_okafor",
        combat_lines=_OKAFOR_LINES,
        symbiote_info=_OKAFOR_SYMBIOTE,
        weapon_bonus=weapon_bonus,
        weapon_name=weapon_name,
    )

    if result == "mercy":
        state.shift_moral(+0.12)
    elif result == "win":
        state.shift_moral(-0.12)

    blank()
    pause()
