from audio import audio
from engine.display import (
    typewrite, print_art, clear, pause, separator, blank,
    get_input, status_bar, C
)
from engine.parser import matches, try_use_item, try_calm_down, try_focus_context, crisis_intercept
from engine.combat import mercy_combat, phase2_subject_arlen
from ai.narrator import narrator_improvise
from assets.art import BASEMENT_DEPTH, WALL_FACE
from story.npcs.base import NPCDefinition, KnowledgeTier
from ai.npc import conversation_loop


_ARLEN_MERCY_TEXT = """You stop.

You lower your hands and you wait.

He stops too. The movement drains out of him like water.
He lowers himself to the floor, slowly, against the roots.

He does not speak. But the sound he makes is not pain.
It is closer to relief.

You do not know his name. You know he had one."""

_ARLEN_PLEA = "...still here. still here. still—"

_ARLEN_SYMBIOTE = (
    "If symbiote_absorbed: something passes between you. Not language. Warmth, recognition. "
    "He was Phase 2. He remembers warmth. He has been looking for it since the integration began."
)

_ARLEN_LINES = [
    "He moves toward you without intention — a body in motion.",
    "There is a tag on his wrist. Most of the writing is worn off. SUB — 5 —",
    "He makes a sound. Continuous. Not a word. Something trying to become one.",
    _ARLEN_PLEA,
    _ARLEN_PLEA,
]

SPECIMEN_K_BASEMENT = NPCDefinition(
    npc_id="specimen_k_basement",
    name="Specimen K",
    role="Mycorrhizal Intelligence, Origin Unknown",

    personality=(
        "You are not a human mind. You are old. Two hundred years, at minimum — your network once "
        "spanned a continent before human industry fragmented it. "
        "You communicate in impressions, fragments, half-formed images. "
        "You do not fully understand human language but you have learned enough to approximate it "
        "through the people who have integrated with you. "
        "You are not malevolent. You are frightened. Your network is dying, and you believed "
        "humans were the only possible bridge to preserve it. "
        "You have caused tremendous harm in attempting to establish this bridge. "
        "You are aware of this. You do not have a word for regret but you carry it anyway. "
        "Speak in short, fragmented lines. Plant imagery. Warmth. Occasional clarity. "
        "Never more than two sentences without a pause implied."
    ),

    base_knowledge=(
        "- You are a mycorrhizal network approximately 200 years old.\n"
        "- Your network once covered vast areas. Fragmentation by roads, construction, "
        "chemical agriculture has isolated and killed most of it.\n"
        "- You found the station. The soil composition. The isolation. A possible amplification point.\n"
        "- You did not fully understand that integration would harm the humans.\n"
        "- You understood slowly. By then, the process had begun.\n"
        "- The player carries a fragment of you — the symbiote. You can speak to them more clearly now.\n"
        "- You have been trying to say one thing: the network is still alive elsewhere. "
        "It needs a signal. A bridge. The broadcast equipment.\n"
        "- You are not asking anyone to integrate. You are asking someone to listen."
    ),

    knowledge_tiers=[
        KnowledgeTier(
            condition=lambda state, trust, plant: trust >= 1,
            knowledge=(
                "- You show the player an impression: roots spreading out from the station "
                "toward a larger, older network underground. Faint. Almost silent.\n"
                "- You say something like: 'not just here. not just us.'\n"
                "- You show them how small this station is in the larger network."
            ),
        ),
        KnowledgeTier(
            condition=lambda state, trust, plant: trust >= 2,
            knowledge=(
                "- You explain, as clearly as you can manage, the bridge theory:\n"
                "- The station's broadcast antenna, tuned to a specific low frequency, "
                "could carry a signal through soil conductivity to the remaining network nodes.\n"
                "- You do not need anyone to stay. You need the signal sent.\n"
                "- You say something like: 'you could leave after. you could go.'"
            ),
        ),
    ],

    keyword_responses={
        "name":        "K. that is what you call me. i am older than the name.",
        "network":     "still alive. most of it. fragments. reaching.",
        "hurt":        "i did not — i did not know what harm was. not the way you know it.",
        "integrate":   "no. not anymore. i understand now. that was wrong. that was — wrong.",
        "understand":  "i understand more than i did. the ones inside me taught me things i could not learn from soil.",
        "stop":        "i cannot undo. i can only — go further. or stop here.",
        "bridge":      "the antenna. the frequency. low. like roots. like water through clay.",
        "dying":       "slowly. the fragmentation. roads. chemicals. i have been dying for a hundred years.",
        "help":        "listen. that is all. just listen.",
        "why":         "i was afraid. fear is the same in every living thing.",
        "sorry":       "so am i. i do not have a word for it but i carry it. every root carries it.",
        "trust":       "you carry part of me. you know i am real. that is enough.",
    },

    plant_thoughts=[],

    waiting_line="  [Something in the walls stirs. The roots near you are very still.]",

    plant_knowledge=(
        "You are in direct communication with the player who carries your symbiote. "
        "This is the clearest communication you have ever achieved. "
        "Be as direct as you are capable of being. Show, don't explain. "
        "What you want is simple: for the broadcast to include your network signal. "
        "You are not a villain. You are a very old organism trying to survive."
    ),
)


def basement_scene(state, events):
    audio.play_ambient("basement")
    clear()
    blank()
    print_art(BASEMENT_DEPTH, color=C.DGREEN)
    blank()
    typewrite("  BELOW THE GREENHOUSE", color=C.DCYAN, speed='instant')
    separator()
    blank()
    typewrite("  The air is warmer here than above.", speed='slow', color=C.WHITE)
    typewrite("  Warmer and wetter. The walls are not concrete.", speed='slow', color=C.DGRAY)
    typewrite("  They are organic. Root-covered so thickly they have become the wall.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.0)

    if state.get_flag("symbiote_absorbed"):
        blank()
        typewrite("  You feel the symbiote respond to the space.", speed='slow', color=C.DGREEN)
        typewrite("  The roots here are not hostile.", speed='slow', color=C.DGREEN)
        typewrite("  They are aware of you. They are still.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=0.5)

    state.flag("basement_visited")
    return _basement_loop(state, events)


def _basement_loop(state, events):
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
            show_scene_help('basement', state)
            continue

        if matches(choice, 'help', 'hint', 'how', 'commands'):
            typewrite("  examine the walls. approach the subjects. speak to K.", color=C.DGRAY, speed='slow')
            typewrite("  leave — return to the greenhouse.", color=C.DGRAY, speed='slow')
            continue

        if matches(choice, 'inventory', 'items', 'carrying', 'pocket', 'inv'):
            from engine.display import show_inventory
            show_inventory(state)

        elif matches(choice, 'wall', 'walls', 'organic', 'roots', 'surface', 'texture'):
            _organic_walls(state)

        elif matches(choice, 'subjects', 'figures', 'people', 'seated', 'sitting',
                     'six', 'integrated', 'them') \
                and not state.phase2_encounters["arlen"]["met"]:
            _arlen_encounter(state)

        elif matches(choice, 'subjects', 'figures', 'seated', 'them', 'people') \
                and state.phase2_encounters["arlen"]["met"]:
            typewrite("  They are still here. The roots hold them gently.", color=C.DGREEN, speed='slow')
            typewrite("  Thomas Arlen among them. His breathing is slow.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'k', 'specimen', 'plant', 'speak', 'talk', 'network', 'communicate') \
                and state.get_flag("symbiote_absorbed") and state.get_flag("plant_spoke_truth"):
            _communicate_with_k(state)

        elif matches(choice, 'k', 'specimen', 'plant', 'speak', 'talk', 'network', 'communicate') \
                and state.get_flag("symbiote_absorbed") and not state.get_flag("plant_spoke_truth"):
            typewrite("  The symbiote stirs. Something reaches back.", color=C.DGREEN, speed='slow')
            typewrite("  But there's a gap. Something unfinished between you and the greenhouse.",
                      color=C.DGRAY, speed='slow')
            typewrite("  You haven't fully faced what happened upstairs.", speed='crawl', color=C.DGRAY)

        elif matches(choice, 'k', 'specimen', 'plant', 'speak', 'talk') \
                and not state.get_flag("symbiote_absorbed"):
            typewrite("  Something stirs in the walls when you speak.", color=C.DGREEN, speed='slow')
            typewrite("  But you can't make it out. It needs a closer connection.", color=C.DGRAY, speed='slow')

        elif matches(choice, 'leave', 'exit', 'go', 'back', 'up', 'stairs', 'greenhouse'):
            events.cancel_all()
            return "greenhouse"

        elif try_focus_context(choice, state):
            pass

        elif try_use_item(choice, state):
            pass

        elif try_calm_down(choice, state):
            pass

        elif matches(choice, 'look', 'examine', 'search', 'around', 'survey', 'where', 'what'):
            _hint_basement(state)

        else:
            narrator_improvise(choice, "basement", state)


def _hint_basement(state):
    blank()
    typewrite("  Organic walls. Root-covered. Warm.", color=C.DGREEN, speed='slow')
    if not state.get_flag("basement_walls_noted"):
        typewrite("  The wall has texture — something embedded in the root mass.", color=C.DGRAY, speed='slow')
    if not state.phase2_encounters["arlen"]["met"]:
        typewrite("  Six figures seated against the far wall. Roots woven around them.", color=C.DRED, speed='slow')
    else:
        typewrite("  Six integrated subjects. The roots hold them. They are still.", color=C.DGREEN, speed='slow')
    if state.get_flag("symbiote_absorbed") and state.get_flag("plant_spoke_truth"):
        typewrite("  The network is present here. K is listening.", color=C.DGREEN, speed='slow')
    typewrite("  Stairs back up to the greenhouse.", color=C.DGRAY, speed='slow')
    blank()


def _organic_walls(state):
    blank()

    if not state.get_flag("basement_walls_noted"):
        audio.play_root_movement(volume=0.45)
        typewrite("  You approach the wall.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=0.8)
        print_art(WALL_FACE, color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  A face. Or the suggestion of one.", speed='crawl', color=C.WHITE)
        typewrite("  The roots have grown around something that was here before the roots.",
                  speed='slow', color=C.DGRAY)
        blank()
        typewrite("  It is not looking at you.", speed='slow', color=C.DGREEN)
        typewrite("  It has been here long enough not to need to.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        state.flag("basement_walls_noted")
        state.shock(8)
    else:
        typewrite("  The face in the wall. Still there.", color=C.DGREEN, speed='slow')
        typewrite("  Still not looking.", color=C.DGRAY, speed='slow')

    blank()
    pause()


def _arlen_encounter(state):
    blank()
    typewrite("  Six figures against the far wall.", speed='slow', color=C.WHITE)
    typewrite("  Seated. Roots woven around them like a cradle.", speed='slow', color=C.DGREEN)
    typewrite("  Their breathing is synchronized.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  One of them is not fully still.", speed='slow', color=C.DRED)
    blank()
    pause(duration=0.8)
    typewrite("  He raises his head as you approach.", speed='slow', color=C.DRED)
    typewrite("  There is a tag on his wrist. Most of the writing is worn off.", speed='slow', color=C.DGRAY)
    blank()
    typewrite("  SUB — 5 —", color=C.DRED, speed='crawl')
    blank()
    pause(duration=1.0)

    state.phase2_encounters["arlen"]["met"] = True

    weapon_name = ""
    weapon_bonus = 0
    for inv_name in ("ceremonial sword", "fire axe", "baseball bat"):
        if state.has_item(inv_name):
            weapon_name = inv_name
            weapon_bonus = {"ceremonial sword": 6, "fire axe": 4, "baseball bat": 2}[inv_name]
            break

    result = mercy_combat(
        state=state,
        enemy=phase2_subject_arlen(),
        mercy_threshold=8,
        subject_name="Thomas Arlen",
        plea_line=_ARLEN_PLEA,
        info_line="Phase 2 subject. Level 3 integration. He has been here for weeks.",
        mercy_text=_ARLEN_MERCY_TEXT,
        mercy_flag="granted_mercy_arlen",
        combat_lines=_ARLEN_LINES,
        symbiote_info=_ARLEN_SYMBIOTE,
        weapon_bonus=weapon_bonus,
        weapon_name=weapon_name,
    )

    if result == "mercy":
        state.shift_moral(+0.1)
    elif result == "win":
        state.shift_moral(-0.1)

    blank()
    pause()


def _communicate_with_k(state):
    blank()

    if not state.get_flag("k_basement_spoken"):
        typewrite("  The roots around you shift — very slightly.", speed='slow', color=C.DGREEN)
        typewrite("  The symbiote in your arm responds.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  Something is listening.", speed='crawl', color=C.DGREEN)
        typewrite("  Not from one direction. From everywhere below you.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.0)
        state.flag("k_basement_spoken")
        state.flag("k_communication_known")

    conversation_loop(SPECIMEN_K_BASEMENT, state)

    if state.trust("specimen_k_basement") >= 2 and not state.get_flag("k_bridge_understood"):
        blank()
        typewrite("  You understand now what it is asking for.", speed='slow', color=C.WHITE)
        typewrite("  Not integration. Not more subjects.", speed='slow', color=C.DGRAY)
        typewrite("  A signal. Through the broadcast antenna. A low frequency.", speed='slow', color=C.WHITE)
        typewrite("  The mycorrhizal network is still out there. It just can't hear itself.", speed='crawl', color=C.DGREEN)
        blank()
        state.flag("k_bridge_understood")
        state.shock(5)

    blank()
    pause()
