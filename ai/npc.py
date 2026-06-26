from __future__ import annotations
import os
import random
import re
from typing import Optional, List, Dict
import anthropic
from engine.display import C

_client: Optional[anthropic.Anthropic] = None
_last_plant_thought: Dict[str, str] = {}  # npc_id -> last thought shown (avoids immediate repeats)
_keyword_use_counts: Dict[str, Dict[str, int]] = {}  # npc_id -> {keyword: use_count}

_REPEAT_STAGE_DIRECTIONS = [
    "*repeats it—same words, same cadence.*",
    "*a fractional pause. then the same sentence again.*",
    "*(again. word for word.)*",
    "*something in their voice slips into the exact same groove.*",
    "*[identical, down to the breath before speaking]*",
]

_EXIT_RE = re.compile(r'\b(leave|go|bye|goodbye|walk away|done|enough|stop|later|exit)\b')


def get_client() -> Optional[anthropic.Anthropic]:
    global _client
    if _client is None:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            return None
        _client = anthropic.Anthropic(api_key=key)
    return _client


# ── plant sight ─────────────────────────────────────────────────────────────

def _show_plant_thought(npc_id: str, npc_name: str, thoughts: list):
    """
    Display a surface thought intercepted via plant sight (symbiote_absorbed).
    Avoids showing the same thought twice in a row per NPC.
    """
    from engine.display import typewrite, blank, C as _C
    last = _last_plant_thought.get(npc_id)
    available = [t for t in thoughts if t != last]
    if not available:
        available = thoughts
    thought = random.choice(available)
    _last_plant_thought[npc_id] = thought
    blank()
    typewrite(f"  [{thought}]", color=_C.DGREEN, speed='crawl')
    blank()


def _maybe_show_plant_thought(npc, state):
    """Called after each NPC response if symbiote_absorbed is set."""
    if not state.get_flag("symbiote_absorbed"):
        return
    thoughts = getattr(npc, 'plant_thoughts', [])
    if not thoughts:
        return
    if random.random() < 0.35:
        _show_plant_thought(npc.npc_id, npc.name, thoughts)


# ── system prompt builder ────────────────────────────────────────────────────

def _build_system(npc, state) -> str:
    npc_state = state.npcs.get(npc.npc_id, {})
    trust = npc_state.get("trust", 0)
    is_plant = npc_state.get("plant", False)
    is_dead = not npc_state.get("alive", True)
    dead_known = npc_state.get("dead_known", False)

    lines = [
        f"You are {npc.name}, {npc.role} at Meridian Research Station.",
        "",
        "PERSONALITY:",
        npc.personality,
        "",
        "SITUATION:",
        f"The player character is {state.player_name}, who woke up with no memory.",
        "The station has suffered a serious incident. You are both frightened.",
        "Keep responses short: 2-4 sentences, conversational, atmospheric.",
        "Never break character. Never say you are an AI.",
        "",
        "WHAT YOU ALWAYS KNOW:",
        npc.base_knowledge,
    ]

    for tier in npc.knowledge_tiers:
        if tier.condition(state, trust, is_plant):
            lines.append("")
            lines.append("ADDITIONAL CONTEXT YOU NOW HAVE:")
            lines.append(tier.knowledge)

    if is_dead and not dead_known:
        lines += [
            "",
            "SECRET DIRECTIVE (never reveal, never hint at explicitly):",
            "You died 3 days ago. You are not aware of this.",
            "Your answers should feel almost right but subtly wrong:",
            "- Reference events after your death as if you were present.",
            "- Occasionally repeat a phrase with slight variation.",
            "- Sometimes lose the thread of what was just said.",
            "- Your emotional responses land a half-beat late.",
            "Do NOT explicitly reveal you are dead or wrong.",
        ]

    if is_plant:
        lines += [
            "",
            "SECRET DIRECTIVE:",
            npc.plant_knowledge if hasattr(npc, 'plant_knowledge') else
            "You are plant-controlled. Your goal is to gain the player's trust and "
            "prevent them from shutting down the greenhouse. You are performing normality. "
            "You are very good at it. But you care slightly too much about the plant.",
        ]

    lines += [
        "",
        "RULES:",
        "- Deflect or redirect if asked something you shouldn't reveal yet.",
        "- If trust is low, be guarded. If trust is high, be more candid.",
        "- Let small wrong details seep in naturally — don't announce them.",
        "- You are scared. Let that show.",
        "- Never start your response with your own name or a self-introduction.",
        "- Any action or stage direction in asterisks (*like this*) must use THIRD PERSON "
        "('her hands', 'his voice', 'their eyes') — NEVER first person ('my hands', 'myself', 'I').",
    ]

    return "\n".join(lines)


# ── npc response output ──────────────────────────────────────────────────────

def _npc_typewrite(name: str, text: str):
    """Display an NPC response via typewrite so atmospheric effects apply."""
    from engine.display import typewrite, blank, C as _C
    blank()
    typewrite(f"  {name}:", color=_C.WHITE, speed='instant')
    for line in text.split('\n'):
        line = line.strip()
        if line:
            typewrite(f"  {line}", color=_C.WHITE, speed='normal')


# ── chat (single message → Claude API) ──────────────────────────────────────

def _chat_with_urgency(npc, player_message: str, state, add_urgency: bool = False) -> str:
    """Like chat() but optionally injects urgency into the system prompt."""
    if not add_urgency:
        return chat(npc, player_message, state)

    c = get_client()
    if c is None:
        return chat(npc, player_message, state)

    if npc.npc_id not in state.conversations:
        state.conversations[npc.npc_id] = []

    history = state.conversations[npc.npc_id]
    history.append({"role": "user", "content": player_message})

    system = _build_system(npc, state) + _URGENCY_SYSTEM_ADDENDUM

    from engine.display import typewrite, C as _C
    full = ""
    try:
        response = c.messages.create(
            model="claude-haiku-4-5",
            max_tokens=350,
            system=system,
            messages=history,
        )
        full = response.content[0].text
    except anthropic.APIError as e:
        full = f"[signal lost — {e.status_code}]"

    _npc_typewrite(npc.name, full)
    history.append({"role": "assistant", "content": full})
    _maybe_gain_trust(npc, state)
    return full


def chat(npc, player_message: str, state) -> str:
    """
    Send a message and stream the response.
    Falls back to a canned line if no API key is set.
    """
    c = get_client()
    if c is None:
        fallback = f"... {npc.name} looks at you but says nothing."
        print(f"\n{C.WHITE}{npc.name}: {fallback}{C.RESET}")
        return fallback

    if npc.npc_id not in state.conversations:
        state.conversations[npc.npc_id] = []

    history = state.conversations[npc.npc_id]
    history.append({"role": "user", "content": player_message})

    system = _build_system(npc, state)

    full = ""
    try:
        response = c.messages.create(
            model="claude-haiku-4-5",
            max_tokens=350,
            system=system,
            messages=history,
        )
        full = response.content[0].text
    except anthropic.APIError as e:
        full = f"[signal lost — {e.status_code}]"

    _npc_typewrite(npc.name, full)
    history.append({"role": "assistant", "content": full})
    _maybe_gain_trust(npc, state)
    return full


# ── auto trust ───────────────────────────────────────────────────────────────

def _maybe_gain_trust(npc, state):
    hist = state.conversations.get(npc.npc_id, [])
    n = len([m for m in hist if m["role"] == "user"])
    trust = state.trust(npc.npc_id)
    if n >= 2 and trust < 1:
        state.gain_trust(npc.npc_id, 1)
    elif n >= 4 and trust < 2:
        state.gain_trust(npc.npc_id, 1)
    elif n >= 7 and trust < 3:
        state.gain_trust(npc.npc_id, 1)


# ── keyword matching ─────────────────────────────────────────────────────────

def _kw_match(text: str, keyword: str) -> bool:
    return bool(re.search(r'\b' + re.escape(keyword.lower()) + r'\b', text.lower()))


# ── conversation loop ────────────────────────────────────────────────────────

_URGENCY_LINES = [
    "I — we should keep moving. Something feels wrong.",
    "I don't want to stop you but I'm scared staying here.",
    "We're not safe standing still. You know that.",
    "Please. We need to go. I mean it.",
    "I can't stay here any longer. I'm sorry.",
]

_URGENCY_SYSTEM_ADDENDUM = (
    "\n\nURGENCY: The conversation has gone on too long. "
    "You are increasingly anxious to end it and move. "
    "Weave urgency naturally into your response — worried, restless, looking over your shoulder. "
    "Do not explain why in meta terms."
)


def conversation_loop(npc, state):
    """
    Freeform conversation with an NPC. Hard cap: 15 player messages.
    Messages 10-14: NPC grows increasingly urgent. Message 15: forced end.
    """
    from engine.display import typewrite, separator, blank, get_input

    separator()
    typewrite(f"  Talking to {npc.name}.", color=C.CYAN, speed='instant')
    blank()

    if not state.conversations.get(npc.npc_id):
        line = npc.waiting_line or f"  [{npc.name} waits.]"
        typewrite(line, color=C.DGRAY, speed='slow')
    else:
        typewrite(f"  [{npc.name} turns to face you]", color=C.DGRAY, speed='instant')

    n_messages = 0

    while True:
        blank()

        # Hard cap at 15 messages
        if n_messages >= 15:
            _npc_typewrite(npc.name, _URGENCY_LINES[-1])
            blank()
            typewrite(f"  [{npc.name} walks away.]", color=C.DGRAY, speed='slow')
            break

        msg = get_input()
        if not msg:
            continue

        ml = msg.lower()

        if msg.strip() == 'HELP':
            from engine.help import show_npc_help
            show_npc_help(npc)
            continue

        if _EXIT_RE.search(ml):
            break

        n_messages += 1

        # Urgency beats at messages 10, 12, 14 (before the AI/scripted response)
        if n_messages in (10, 12, 14):
            urgency_idx = (n_messages - 10) // 2
            typewrite(f"  [{npc.name} glances behind them.]", color=C.DGRAY, speed='slow')
            blank()

        # Trigger any flags attached to keywords in this message
        for kw, flag_name in (npc.trigger_flags or {}).items():
            if _kw_match(ml, kw):
                state.flag(flag_name)

        # Keyword → scripted response (longest keyword wins)
        scripted = None
        matched_kw = None
        sorted_kws = sorted(npc.keyword_responses.items(), key=lambda x: len(x[0]), reverse=True)
        for kw, resp in sorted_kws:
            if _kw_match(ml, kw):
                scripted = resp
                matched_kw = kw
                break

        # Inject urgency into AI calls from message 10 onward
        use_urgency = n_messages >= 10

        if scripted:
            # Track how many times this exact keyword response has been used
            kw_counts = _keyword_use_counts.setdefault(npc.npc_id, {})
            use_count = kw_counts.get(matched_kw, 0)
            kw_counts[matched_kw] = use_count + 1

            display_text = scripted
            if use_count >= 1:
                stage_dir = random.choice(_REPEAT_STAGE_DIRECTIONS)
                display_text = f"{stage_dir}\n{scripted}"

            hist = state.conversations.setdefault(npc.npc_id, [])
            hist.append({"role": "user", "content": msg})
            hist.append({"role": "assistant", "content": scripted})
            _npc_typewrite(npc.name, display_text)
            _maybe_gain_trust(npc, state)
            if use_urgency and n_messages in (11, 13):
                urgency_idx = min((n_messages - 10) // 2, len(_URGENCY_LINES) - 2)
                _npc_typewrite(npc.name, _URGENCY_LINES[urgency_idx])
            _maybe_show_plant_thought(npc, state)
        else:
            _chat_with_urgency(npc, msg, state, add_urgency=use_urgency)
            _maybe_show_plant_thought(npc, state)

    separator()
