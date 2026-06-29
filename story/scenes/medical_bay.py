from audio import audio
from engine.display import (
    typewrite, clear, pause, separator, blank,
    get_input, memory_flash, status_bar, C
)
from engine.parser import (
    matches, try_use_item, try_calm_down, try_focus_context, crisis_intercept,
    is_hostile_action, npc_deflects_and_flees,
)
from engine.combat import mercy_combat, phase2_subject_medical
from ai.narrator import narrator_improvise
from story.npcs.dr_reyes import DR_REYES
from ai.npc import conversation_loop


_MEDICAL_MERCY_TEXT = """You do what she asked.

It was the most humane thing you had done since you woke up.
It was also something you will never stop carrying.

She had been afraid of something for a long time and then she wasn't afraid anymore.

You gave her that."""

_MEDICAL_PLEA = "...please."


def medical_bay_scene(state, events):
    audio.play_ambient("medical_bay")
    clear()
    blank()
    typewrite("  MEDICAL BAY", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  Examination tables. Sterile under ordinary circumstances.", speed='slow', color=C.WHITE)
    typewrite("  Not sterile now.", speed='crawl', color=C.DGRAY)
    typewrite("  The smell here is different — antiseptic underneath something organic,",
              speed='slow', color=C.DGRAY)
    typewrite("  like a wound that was cleaned and then left.", speed='slow', color=C.DGRAY)
    typewrite("  Emergency lighting. One table overturned. The others intact.", speed='slow', color=C.WHITE)
    blank()
    pause(duration=0.5)

    state.flag("medical_bay_visited")
    return _medical_loop(state, events)


def _medical_loop(state, events):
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
            show_scene_help('medical_bay', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  examine the patient files. search the locked cabinet. go to the procedure room.",
                      color=C.DGRAY, speed='slow')
            continue

        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif matches(choice, 'patient', 'file', 'files', 'folder', 'cabinet', 'intake',
                     'unlock', 'subjects', 'records') and not matches(choice, 'locked', 'phase'):
            _patient_files(state)

        elif matches(choice, 'phase', 'locked', 'phase 2', 'second', 'classified') \
                or (matches(choice, 'cabinet') and state.get_flag("knows_phase2_buried")):
            _phase2_files(state)

        elif matches(choice, 'procedure', 'chair', 'reclining', 'consent', 'amnesia'):
            result = _procedure_room(state)
            if result:
                return result

        elif is_hostile_action(choice, 'reyes', 'doctor', 'woman', 'her', 'figure', 'corner', 'person') and not state.get_flag("reyes_fled"):
            npc_deflects_and_flees(state, "dr_reyes", "Dr. Reyes", "reyes_fled")
            state.flag("reyes_spoken")

        elif state.get_flag("reyes_fled") and matches(choice, 'reyes', 'corner', 'doctor', 'woman', 'dr', 'clara'):
            typewrite("  The corner is empty now.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'reyes', 'corner', 'doctor', 'woman', 'dr', 'clara'):
            if state.get_flag("medical_bay_visited") and not state.get_flag("reyes_spoken"):
                _meet_reyes(state)
            elif state.get_flag("reyes_spoken"):
                typewrite("  Dr. Reyes is still in the corner. Still breathing.", color=C.DGRAY, speed='slow')
            else:
                typewrite("  There's no one here yet.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'storage', 'supply', 'subject', 'unnamed', 'encounter') \
                and not state.phase2_encounters["medical_subject"]["met"]:
            _medical_combat(state)

        elif matches(choice, 'leave', 'exit', 'go', 'corridor', 'back', 'out'):
            events.cancel_all()
            return "corridor"

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_medical(state)

        else:
            narrator_improvise(choice, "medical_bay", state)


def _hint_medical(state):
    blank()
    typewrite("  Examination tables. A cabinet of patient files — unlocked.", color=C.WHITE, speed='slow')
    if not state.get_flag("phase2_data_found") and (
            state.has_item("keycard LEVEL 3") or state.has_item("keycard LEVEL 4")):
        typewrite("  A second cabinet. Locked. SUBSTRATE TRIAL — PHASE 2.", color=C.DRED, speed='slow')
    if not state.get_flag("amnesia_procedure_found"):
        typewrite("  A door at the back. Procedure room.", color=C.DGRAY, speed='slow')
    if state.get_flag("medical_bay_visited") and not state.get_flag("reyes_spoken"):
        typewrite("  In the corner of the procedure room: a figure, facing the wall.", color=C.DRED, speed='slow')
    if not state.phase2_encounters["medical_subject"]["met"]:
        typewrite("  Something in the supply room. The door is ajar.", color=C.DRED, speed='slow')
    blank()


def _patient_files(state):
    blank()
    typewrite("  Patient intake files. Eight folders.", speed='slow', color=C.WHITE)
    typewrite("  Subjects 70 through 77. Each labeled, each filed in order.", speed='slow', color=C.WHITE)
    blank()
    typewrite("  Each folder contains:", color=C.DGRAY, speed='slow')
    typewrite("  — Name, role, date of intake.", color=C.DGRAY, speed='instant')
    typewrite("  — Weekly integration monitoring logs.", color=C.DGRAY, speed='instant')
    typewrite("  — A column labeled AUTONOMY INDEX, decreasing over time.", color=C.DGRAY, speed='instant')
    blank()
    typewrite("  One folder is thicker than the rest.", speed='slow', color=C.WHITE)
    typewrite("  Subject 74. PARK, Yuna.", speed='slow', color=C.WHITE)
    blank()

    if not state.get_flag("yuna_file_read"):
        separator('·')
        typewrite("  SUBJECT 74 — PARK, Y.", color=C.DCYAN, speed='instant')
        typewrite("  Botanist. Research Lead.", color=C.DGRAY, speed='instant')
        blank()
        typewrite("  Week 1:  AUTONOMY INDEX   94", color=C.DGRAY, speed='instant')
        typewrite("  Week 2:  AUTONOMY INDEX   88", color=C.DGRAY, speed='instant')
        typewrite("  Week 3:  AUTONOMY INDEX   71", color=C.DGRAY, speed='instant')
        typewrite("  Week 4:  AUTONOMY INDEX   61", color=C.DRED, speed='instant')
        blank()
        typewrite("  Week 3 physician's note:", color=C.DGRAY, speed='slow')
        typewrite('  "Subject reports persistent sensation of \'being held.\'', color=C.DGRAY, speed='slow')
        typewrite('   No distress indicated. Recommend continued observation."', color=C.DGRAY, speed='slow')
        blank()
        typewrite("  Week 4 physician's note: [blank]", color=C.DRED, speed='slow')
        typewrite("  Just the number.", color=C.DRED, speed='crawl')
        separator('·')
        blank()
        state.flag("yuna_file_read")
        state.shock(8)

    blank()
    pause()


def _phase2_files(state):
    blank()
    if not state.has_item("keycard LEVEL 3") and not state.has_item("keycard LEVEL 4"):
        typewrite("  LEVEL 3 ACCESS REQUIRED.", color=C.DRED, speed='instant')
        typewrite("  The cabinet won't open to your keycard.", color=C.DGRAY, speed='slow')
        blank()
        return

    typewrite("  You open the locked cabinet.", speed='slow', color=C.WHITE)
    blank()

    if not state.get_flag("phase2_data_found"):
        typewrite("  Twenty-four folders. Subjects 46 through 69.", speed='slow', color=C.WHITE)
        typewrite("  Thinner than the Phase 3 files. Less monitoring. Less care.",
                  speed='slow', color=C.DGRAY)
        blank()
        typewrite("  The summary sheet:", color=C.WHITE, speed='slow')
        blank()
        separator('·')
        typewrite("  SUBSTRATE: PHASE 2 TRIAL — SUMMARY", color=C.DCYAN, speed='instant')
        typewrite("  Subject count:   24", color=C.DGRAY, speed='instant')
        typewrite("  Duration:        12 weeks", color=C.DGRAY, speed='instant')
        typewrite("  Outcome column:", color=C.DGRAY, speed='instant')
        blank()
        typewrite("  18 entries: RECLASSIFIED — NOT APPLICABLE TO PHASE 3 PARAMETERS",
                  color=C.DRED, speed='slow')
        blank()
        typewrite("  Authorising signature on reclassification:", color=C.DGRAY, speed='slow')
        typewrite(f"  {state.player_name}", color=C.DRED, speed='crawl')
        typewrite("  Date: six weeks before Phase 3.", color=C.DGRAY, speed='slow')
        separator('·')
        blank()
        state.flag("phase2_data_found")
        state.shock(12)

        blank()
        typewrite("  One folder is thicker than the others.", speed='slow', color=C.WHITE)
        typewrite("  Subject 58. DR. SABLE OKAFOR.", speed='slow', color=C.WHITE)
        blank()
        separator('·')
        typewrite("  [Personal note, handwritten, inside the folder:]", color=C.DGRAY, speed='instant')
        typewrite('  "I feel calmer than I have in years."', color=C.DGRAY, speed='slow')
        typewrite('  "I\'m not sure that\'s good."', color=C.YELLOW, speed='slow')
        blank()
        typewrite("  Emergency contact listed. A name and a phone number.", color=C.DGRAY, speed='slow')
        typewrite("  Someone is waiting for her.", speed='crawl', color=C.WHITE)
        separator('·')
        blank()
        state.flag("okafor_file_read")
    else:
        typewrite("  You've already read what's here.", color=C.DGRAY, speed='slow')
        typewrite("  Eighteen people reclassified. Your name on it.", speed='crawl', color=C.DRED)

    blank()
    pause()


def _procedure_room(state):
    blank()
    typewrite("  The procedure room.", speed='normal', color=C.WHITE)
    typewrite("  A reclining chair. Medical equipment. An IV stand.", speed='slow', color=C.WHITE)
    typewrite("  A consent form in a plastic sleeve mounted to the wall.", speed='slow', color=C.WHITE)
    blank()

    if not state.get_flag("amnesia_procedure_found"):
        separator('·')
        typewrite("  MERIDIAN STATION — INFORMED CONSENT", color=C.DCYAN, speed='instant')
        typewrite("  PROCEDURE: Induced retrograde amnesia", color=C.WHITE, speed='instant')
        typewrite("  SCOPE: All memories related to Project GREENLIT,", color=C.DGRAY, speed='instant')
        typewrite("         GX-7 synthesis, Phase 2 and Phase 3 trials,", color=C.DGRAY, speed='instant')
        typewrite("         and all associated personnel and events.", color=C.DGRAY, speed='instant')
        typewrite("  DURATION: Indefinite. Procedure is not reversible.", color=C.DGRAY, speed='instant')
        blank()
        typewrite("  RATIONALE: [handwritten]", color=C.DGRAY, speed='instant')
        typewrite('  "If I am integrated before I can reach the control room,', color=C.YELLOW, speed='slow')
        typewrite('   I cannot be used. Without memory, the bridge is incomplete.', color=C.YELLOW, speed='slow')
        typewrite('   I am choosing to be unpredictable."', color=C.YELLOW, speed='slow')
        blank()
        typewrite("  I consent. I am choosing this.", color=C.WHITE, speed='slow')
        blank()
        typewrite(f"  [Signature: {state.player_name}]", color=C.DRED, speed='crawl')
        typewrite("   Date: March 3rd", color=C.DGRAY, speed='instant')
        separator('·')
        blank()

        state.flag("amnesia_procedure_found")
        state.shock(15)

        audio.play_memory_flash()
        memory_flash(
            "The chair. The IV.\n"
            "A medic's face you still can't see.\n"
            "Your own hand reaching up to stop them — not in fear.\n"
            "To say: 'Wait. Let me do one thing first.'\n"
            "The memory cuts off before the thing."
        )

        blank()
        typewrite("  On the floor near the chair: a hairline scratch in the concrete.",
                  speed='slow', color=C.WHITE)
        typewrite("  The number 77.", speed='crawl', color=C.DRED)
        blank()
        pause(duration=0.8)
        typewrite("  Now you know who made it.", speed='crawl', color=C.DGRAY)
        blank()
        state.flag("knows_77_origin")

    # Reyes in the corner
    if not state.get_flag("reyes_spoken"):
        blank()
        typewrite("  A figure in the corner.", speed='crawl', color=C.DRED)
        typewrite("  Seated. Lab coat. Back to you. Very still.", speed='slow', color=C.DGRAY)
        blank()

    blank()
    pause()
    return _procedure_room_explore(state)


def _procedure_room_explore(state):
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
            blank()
            typewrite("  You are in the procedure room.", color=C.DGRAY, speed='slow')
            typewrite("  examine the chair. read the consent form. talk to the figure in the corner.",
                      color=C.DGRAY, speed='slow')
            typewrite("  Type 'back' or 'leave' to return to the main bay.", color=C.DGRAY, speed='slow')
            blank()
            continue

        if matches(choice, 'help', 'hint'):
            blank()
            typewrite("  examine the chair. read the consent form. talk to the figure.",
                      color=C.DGRAY, speed='slow')
            typewrite("  The way back is through the main bay.", color=C.WHITE, speed='slow')
            blank()
            continue

        if matches(choice, 'leave', 'exit', 'go', 'back', 'out', 'return', 'main', 'bay'):
            blank()
            typewrite("  You step back into the main bay.", color=C.DGRAY, speed='slow')
            blank()
            return None

        elif matches(choice, 'look', 'examine', 'search', 'around', 'room', 'where', 'survey'):
            blank()
            typewrite("  The procedure room.", color=C.DGRAY, speed='slow')
            typewrite("  A reclining chair. IV stand. Medical equipment.", color=C.DGRAY, speed='slow')
            typewrite("  Consent form mounted to the wall.", color=C.DGRAY, speed='slow')
            typewrite("  A hairline scratch in the concrete near the chair: 77.", color=C.DRED, speed='slow')
            if not state.get_flag("reyes_spoken"):
                typewrite("  A figure in the corner. Still there.", color=C.DRED, speed='slow')
            typewrite("  The way back is through the main bay.", color=C.WHITE, speed='slow')
            blank()

        elif matches(choice, 'chair', 'reclining', 'seat', 'armrest'):
            blank()
            typewrite("  The reclining chair. Worn leather.", color=C.DGRAY, speed='slow')
            typewrite("  A groove in the armrest where someone gripped it very hard.",
                      color=C.DGRAY, speed='slow')
            if state.get_flag("knows_77_origin"):
                blank()
                typewrite("  You sat here.", speed='crawl', color=C.DGRAY)
            blank()

        elif matches(choice, 'consent', 'form', 'sign', 'signature', 'amnesia', 'paper', 'document'):
            blank()
            typewrite("  PROCEDURE: Induced retrograde amnesia.", color=C.DGRAY, speed='slow')
            typewrite("  SCOPE: All memories related to Project GREENLIT.", color=C.DGRAY, speed='slow')
            typewrite(f"  [Signature: {state.player_name}]", color=C.DRED, speed='slow')
            typewrite("   Date: March 3rd", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, '77', 'scratch', 'concrete', 'floor', 'number', 'mark', 'number'):
            blank()
            if state.get_flag("knows_77_origin"):
                typewrite("  You know who made this.", color=C.DGRAY, speed='slow')
                typewrite("  You did. Before the procedure.", speed='crawl', color=C.DGRAY)
            else:
                typewrite("  A hairline scratch in the concrete. 77.", color=C.DGRAY, speed='slow')
                typewrite("  The same number from the awakening room.", color=C.DGRAY, speed='slow')
            blank()

        elif matches(choice, 'iv', 'stand', 'needle', 'equipment', 'tray', 'instrument', 'medical'):
            blank()
            typewrite("  An IV stand. A sealed tray of instruments.", color=C.DGRAY, speed='slow')
            typewrite("  Standard sedation kit. Still intact.", color=C.DGRAY, speed='slow')
            blank()

        elif is_hostile_action(choice, 'reyes', 'doctor', 'woman', 'her', 'figure', 'corner', 'person') and not state.get_flag("reyes_fled"):
            npc_deflects_and_flees(state, "dr_reyes", "Dr. Reyes", "reyes_fled")
            state.flag("reyes_spoken")

        elif matches(choice, 'figure', 'corner', 'woman', 'person', 'reyes', 'dr', 'doctor',
                     'talk', 'approach', 'address', 'speak', 'hello', 'she', 'her'):
            blank()
            if state.get_flag("reyes_fled"):
                typewrite("  The corner is empty now.", color=C.DGRAY, speed='slow')
            elif not state.get_flag("reyes_spoken"):
                _meet_reyes(state)
            else:
                typewrite("  Dr. Reyes is still in the corner.", color=C.DGRAY, speed='slow')
                typewrite("  Still breathing.", color=C.DGRAY, speed='slow')
            blank()

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        else:
            narrator_improvise(choice, "medical_bay", state)

    return None


def _meet_reyes(state):
    blank()
    typewrite("  You address her.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    typewrite("  She speaks.", speed='slow', color=C.DGRAY)
    typewrite("  Not in answer to your words.", speed='slow', color=C.DGRAY)
    typewrite("  In continuation of something she was already saying.", speed='crawl', color=C.DGRAY)
    blank()

    conversation_loop(DR_REYES, state)

    if state.trust("dr_reyes") >= 2 and not state.get_flag("reyes_keycard_found"):
        blank()
        typewrite("  On the floor near her chair: a secondary keycard.", speed='slow', color=C.WHITE)
        typewrite("  On the back, in pen:", speed='slow', color=C.DGRAY)
        typewrite('  "If you\'re reading this, it worked. Good."', speed='slow', color=C.YELLOW)
        blank()
        state.add_item(
            "Subject 77 ID",
            "Pre-amnesia backup ID. No access function. On the back: 'If you're reading this, it worked. Good.'",
            uses=None
        )
        state.flag("reyes_keycard_found")

    state.flag("reyes_spoken")
    blank()
    pause()


def _medical_combat(state):
    blank()
    typewrite("  The supply room door is ajar.", speed='slow', color=C.WHITE)
    typewrite("  Something is inside.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  It hears you. It moves.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=0.5)

    state.phase2_encounters["medical_subject"]["met"] = True

    weapon_name = ""
    weapon_bonus = 0
    for w, inv_name in [("ceremonial sword", "ceremonial sword"), ("fire axe", "fire axe"),
                         ("baseball bat", "baseball bat")]:
        if state.has_item(inv_name):
            weapon_name = inv_name
            weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[inv_name]
            break

    result = mercy_combat(
        state=state,
        enemy=phase2_subject_medical(),
        mercy_threshold=6,
        subject_name="[Subject — no ID]",
        plea_line=_MEDICAL_PLEA,
        info_line="",
        mercy_text=_MEDICAL_MERCY_TEXT,
        mercy_flag="granted_mercy_medical",
        combat_lines=[
            "A low, continuous exhalation. Like someone trying to stay calm.",
            "They do not speak. That sound is all there is.",
            "The sound continues. Uninterrupted. Underneath everything else.",
            "...please.",
            "...please.",
        ],
        symbiote_info=None,
        weapon_bonus=weapon_bonus,
        weapon_name=weapon_name,
    )

    if result == "mercy":
        state.shift_moral(+0.1)
    elif result in ("win",):
        state.shift_moral(-0.1)

    blank()
    pause()
