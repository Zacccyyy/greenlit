# GREENLIT

**A terminal horror interactive-fiction engine where the NPCs are driven by Claude — and some of them are lying to you for reasons even they don't know.**

You wake up in Meridian Research Station with no memory, a bloodied bandage on your forearm, and the sense that you used to be in charge of something. The rest of the staff are still here. Some of them are not entirely staff anymore. You'll have to talk to them to find out which.

GREENLIT is a from-scratch text adventure: no game engine, no markup-based dialogue trees — just Python, a turn-based parser, and the Anthropic API standing in for every character who isn't you.

## What makes it interesting

**NPCs run on hidden system prompts, not branching dialogue trees.** Every character is built from an `NPCDefinition` (`story/npcs/`) with a personality, a base knowledge string, and a list of `KnowledgeTier`s that unlock as trust rises. At runtime, `ai/npc.py` assembles all of that into a system prompt and hands the conversation to `claude-haiku-4-5`. The interesting part is what gets appended silently: some characters carry a `SECRET DIRECTIVE` the model is instructed to act on but never state outright — one NPC is dead and doesn't know it (so their answers are subtly time-displaced), others are plant-controlled and performing normality a little too well. The player never sees the prompt. They just notice the conversation feels *off* in a way they can't quite name — which is the point.

**"Plant sight" turns dialogue into a tell.** Late in the story, absorbing the station's symbiote (`symbiote_absorbed`) gives the player a chance, after any NPC response, to intercept a `plant_thought` — a line of what that character is actually thinking, contradicting whatever they just said out loud. It's a small mechanic, but it retroactively recontextualizes every conversation that came before it.

**Combat rewards writing, not button-mashing.** Typing `attack` works, but it's the floor, not the strategy. Longer, more specific actions are run through the same LLM and rated `STANDARD` / `CLEVER` / `BRUTAL` / `EXCEPTIONAL`, each with its own damage multiplier — and on top of that, a deterministic "detail score" (distinct-word count, immune to padding or pasted walls of text) adds its own to-hit and damage bonus. Body-part targeting persists per-injury rather than overwriting, so a creature that's already limping keeps limping even after you also injure its arm. Scout an enemy's pattern first and your next hit lands harder.

**Six endings, none of them a simple good/bad split.** The control room offers four terminals (broadcast, lockdown, vent purge, self-destruct) and which ending you get depends on accumulated trust, moral drift, and which optional truths you actually uncovered along the way — not a single dialogue choice at the end.

**The station occasionally reaches outside the terminal.** A few story beats write "recovered data" files to the player's real desktop and open them automatically; the game also reads the OS login name once, late on, for one specific unsettling beat. Both are deliberate, scoped, single-purpose effects — nothing is persisted beyond the local save file.

## How it works

- **Scenes as a state machine.** `story/scenes/__init__.py` maps scene names to scene functions; `main.py`'s game loop calls the current scene, gets back the next scene name (or `None` for death), and autosaves on every transition. Each scene module (`awakening`, `corridor`, `lab_wing`, `greenhouse`, `control_room`, …) owns its own input loop and local hint state.
- **A keyword parser, not a command grammar.** `engine/parser.py`'s `matches()` does word-boundary keyword matching rather than strict verb-noun parsing, which is what lets the same scene loop recognize "investigate the console," "check the console," and "look at the console" as the same intent. Specialized helpers (`try_use_item`, `try_calm_down`, `try_companion_status`, `is_hostile_action`) are layered on top for cross-cutting behavior used by multiple scenes.
- **One `GameState`, everywhere.** `engine/state.py` holds HP/sanity/moral, inventory, story flags, per-NPC trust/integration levels, and conversation history, and is the only thing passed between scenes, combat, and the AI layer. `engine/save.py` serializes it to a single JSON save file; a sanity-zero "crisis" state (`engine/parser.py::crisis_intercept`) can temporarily hijack player input system-wide.
- **NPC dialogue generation.** Covered above — `ai/npc.py` builds the system prompt per-NPC per-turn from `NPCDefinition` + live trust/flags, falls back to scripted `keyword_responses` for known topics (cheaper and more consistent for major beats), and calls the API only for genuinely freeform input. A 15-message hard cap with an escalating "we need to keep moving" urgency beat keeps any single conversation from running forever.
- **Atmosphere as infrastructure, not polish.** `engine/display.py` centralizes a custom typewriter renderer, sanity-reactive text corruption (a hidden acrostic message bleeds through station logs as sanity drops), an idle watcher, and live-ticking countdown prompts — all built on raw ANSI escapes, no curses dependency.
- **Everything degrades without a key.** If `ANTHROPIC_API_KEY` isn't set, `ai/npc.py::get_client()` returns `None` and every AI call site (`chat`, `narrator_improvise`, the combat rating call) falls back to a scripted or neutral response instead of crashing — confirmed in code, not just claimed.

## Run it yourself

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-own-key-here   # see .env.example — optional, see below
python3 main.py
```

On Windows (cmd.exe), set the key with `set ANTHROPIC_API_KEY=your-own-key-here` instead of `export`; in PowerShell use `$env:ANTHROPIC_API_KEY="your-own-key-here"`. The game runs natively on Windows, macOS, and Linux — terminal input, audio, and the desktop-note files are all handled through cross-platform code paths (no `curses`, no POSIX-only system calls).

An Anthropic API key is needed for the LLM-driven NPC conversations and the creative-combat rating system to actually call the model. The key is only ever read from your own `ANTHROPIC_API_KEY` environment variable (`ai/npc.py::get_client()`) — nothing is hardcoded or shipped in this repo, and no `.env` file is loaded automatically, so you must export your own key into your shell session as shown above (`.env.example` is just a reference for the variable name). Without a key, the game still runs start to finish — NPCs fall back to a flat "looks at you but says nothing" line, the narrator falls back to scripted dead-ends, and combat rates everything as `STANDARD` — so you can explore the engine, but the conversations are the part worth a key for.

Best experienced in a maximized terminal window with sound on. On Windows, [Windows Terminal](https://aka.ms/terminal) or a recent PowerShell renders the colour/animation effects better than legacy `cmd.exe`.

## Tech

Python 3, the [Anthropic API](https://www.anthropic.com) (`claude-haiku-4-5`) for narration and dialogue, `pygame` for ambient audio/SFX layering. No external game framework — the scene graph, parser, combat system, and save format are all hand-rolled.

---

**Suggested repo description:** *An LLM-driven horror interactive-fiction engine — Claude-powered NPCs with hidden agendas, writing-rewarded combat, and six branching endings.*

**Suggested topics:** `python` `anthropic` `claude` `llm` `interactive-fiction` `text-adventure` `terminal-game` `horror-game` `ai-npc` `game-dev`
