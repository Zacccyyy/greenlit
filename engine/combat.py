import re
import random
from dataclasses import dataclass, field
from engine.display import (
    typewrite, separator, blank, get_input, status_bar, C, horror_flash, pause,
    countdown_input, show_inventory,
)
from engine.parser import matches as _m

_BASIC_ATTACK_VERBS = {
    'attack', 'hit', 'strike', 'fight', 'stab', 'swing', 'slash',
    'cut', 'charge', 'lunge', 'kick', 'punch',
}

# Weapons that exist in the game — keyword → inventory name
_GAME_WEAPONS = {
    'sword':        'ceremonial sword',
    'axe':          'fire axe',
    'baseball bat': 'baseball bat',
    'bat':          'baseball bat',
}

_WEAPON_ITEMS = frozenset(_GAME_WEAPONS.values())  # canonical names of all weapon items


def _extract_item_name_from_choice(cl: str, state) -> str:
    """Return canonical inventory item name found in choice text, or '' if none.
    Checks weapon keywords first (longest match wins), then inventory items."""
    for keyword, item_name in sorted(_GAME_WEAPONS.items(), key=lambda x: -len(x[0])):
        if re.search(r'\b' + re.escape(keyword) + r'\b', cl):
            return item_name
    for item_name in sorted(state.inventory, key=len, reverse=True):
        if re.search(r'\b' + re.escape(item_name.lower()) + r'\b', cl):
            return item_name
    return ''


# Things that cannot exist in this station (or at all, ever)
_IMPOSSIBLE_ITEMS = {
    'gun', 'pistol', 'revolver', 'shotgun', 'rifle', 'firearm',
    'knife', 'dagger',
    'grenade', 'explosive', 'dynamite', 'bomb', 'tnt',
    'chainsaw', 'hammer', 'crowbar', 'taser', 'mace', 'spear',
    'fireball', 'magic', 'spell', 'lightning', 'thunder', 'arcane',
    'teleport', 'fly', 'summon', 'levitate',
}


@dataclass
class Enemy:
    name:        str
    hp:          int
    attack:      int
    defense:     int
    description: str
    hit_text:         list  = field(default_factory=list)
    death_text:       str   = ""
    horror:           int   = 0
    flee_dc:          int   = 10
    plant_weak:       bool  = False
    is_infected:      bool  = False   # plant-infected: unnatural dodge behaviour
    can_grab_weapon:  bool  = False   # Marcus: can snatch bat at 50% HP
    dodge_chance:     float = 1.0     # multiplier over base per-target dodge rates
    injury_states:       dict = field(default_factory=dict)
    dodge_text:          dict = field(default_factory=dict)    # {'unnatural': [...], 'natural': [...]}
    injury_text:         dict = field(default_factory=dict)    # {'leg': [...], 'arm': [...], ...]
    injured_attack_text: dict = field(default_factory=dict)    # {'leg': [...], 'arm': [...], ...]
    max_hp:              int  = field(init=False)

    def __post_init__(self):
        self.max_hp = self.hp


# ── enemy definitions ────────────────────────────────────────────────────────

def plant_spawn() -> Enemy:
    return Enemy(
        name="Mycelial Spawn",
        hp=25, attack=10, defense=4,
        description="It moves on too many legs. The legs are not legs.",
        hit_text=[
            "Tendrils rake across your arm.",
            "It presses forward, smelling of soil and copper.",
            "Something warm transfers from it to you.",
            "A limb finds your shoulder and pulls.",
            "It moves around you rather than at you, then closes in.",
        ],
        death_text="It collapses into a smell. Something sweet. Something you recognise.",
        horror=10, flee_dc=8, plant_weak=True, is_infected=True, dodge_chance=1.4,
        dodge_text={
            'unnatural': [
                "A limb folds back through itself — an inward joint no structure should have. Your strike hits air.",
                "It drops below the floor. Rises behind you. You don't understand how.",
                "Three of its limbs reverse direction simultaneously. It faces the other way without pivoting.",
                "It contracts into a shape smaller than its mass should allow, then opens again. Already out of range.",
                "The limb you were targeting retracts into the body. Something else extends in its place.",
            ],
        },
        injury_text={
            'leg': [
                "A limb severs. The remaining ones redistribute weight instantly. Its gait shifts. It barely registers it.",
                "One leg goes dark and trails. It compensates immediately — it has too many to miss one.",
            ],
            'arm': [
                "A tendril-arm goes limp. The others compensate, reaching from new angles.",
                "One reaching limb goes dark and hangs. Another extends beside it, fresh and glistening.",
            ],
            'head': [
                "Where a head would be, something retracts. The whole structure dims and reorients. Still coming.",
                "The cluster at its apex collapses inward. A brief pause. Then it reorganises.",
            ],
            'torso': [
                "The body cavity ruptures. Mycelium spills from the breach. It slows — not enough.",
                "You open a seam in its centre. It folds around the wound and keeps moving.",
            ],
        },
        injured_attack_text={
            'leg': [
                "Its stride is asymmetric. Still reaching you from an unexpected angle.",
                "One limb gone. The remaining ones compensate in patterns that are harder to read.",
                "It hits you from the side — the missing limb shifted its approach geometry.",
            ],
            'arm': [
                "One tendril trails. Three others still find you.",
                "The dead tendril swings as a counterweight while the good ones reach.",
                "Less of it, directed at more of you.",
            ],
        },
    )


def vine_tendril() -> Enemy:
    return Enemy(
        name="Root Tendril",
        hp=18, attack=8, defense=2,
        description="A root cluster, animate. It moves with purpose.",
        hit_text=[
            "It wraps around your wrist. Cold and dry.",
            "The tendril lashes across your face.",
            "It reaches for your throat.",
            "It coils around your ankle before you can react.",
            "A whip-strike catches your cheek. Draws blood.",
        ],
        death_text="The root goes still and dark. A sweet smell lingers.",
        horror=6, flee_dc=5, plant_weak=True, is_infected=True, dodge_chance=0.8,
        dodge_text={
            'unnatural': [
                "Its base retracts from the floor. It hovers, momentarily, a thing that should not hover. Your strike misses.",
                "The tendril's tip retracts to a nub, then extends from a different angle. Your aim was wrong.",
                "It folds into a shape like slow liquid. Your strike passes through the shape it was.",
                "It whips around your weapon, using it as a guide to pull out of range.",
            ],
        },
        injury_text={
            'leg': [
                "Half-severed at the base. Its reach shortens. It makes up for it with desperation.",
                "The root tears. It tilts toward you, using gravity where it can no longer use leverage.",
            ],
            'arm': [
                "The tip goes dark. A split forms lower on the stalk. Two shorter tips emerge.",
                "The active end goes limp. Something shifts below the surface and it begins again.",
            ],
            'torso': [
                "You open a gash along its body. Dark fluid oozes from the breach. Still moving.",
                "A section delaminates. Both halves continue — smaller, faster.",
            ],
            'head': [
                "The cluster at its tip splits. Both halves continue to reach, from different heights.",
            ],
        },
        injured_attack_text={
            'leg': [
                "Half-rooted, it flails with what it has. Less precise. More desperate.",
                "It has to lunge to reach you now. The range is shorter. The intent isn't.",
            ],
            'arm': [
                "The new tips are smaller but faster than the old one.",
                "Two short tendrils where one long one was. They reach from different angles.",
            ],
        },
    )


def marcus_infected() -> Enemy:
    return Enemy(
        name="Marcus Webb",
        hp=45, attack=13, defense=8,
        description="His eyes are fully green. He moves like he knows where you'll step.",
        hit_text=[
            "He grabs your shoulder. His grip is root-strong.",
            "A fist connects. He follows through without hesitation.",
            "He speaks while he fights. Words you almost recognise.",
            "He closes distance faster than you tracked. The blow finds your ribs.",
            "He catches your arm mid-swing and twists. Pain flares through your wrist.",
        ],
        death_text="He drops. Something moves under the skin of his arm, then stops.",
        horror=12, flee_dc=13, plant_weak=False,
        is_infected=True, can_grab_weapon=True, dodge_chance=1.3,
        dodge_text={
            'unnatural': [
                "He catches your strike and redirects it — wrist bent back past any natural limit, releasing. He was waiting for you.",
                "He drops one knee to the floor and rises back in one fluid motion. The green in his eyes flares.",
                "He steps through your attack. His shoulder rotates too far and your weapon finds nothing.",
                "He doesn't move. Your strike slows against him like hitting wet cement. He breathes. He says nothing.",
                "His head tilts beyond what any neck should allow. Your aim passes over him. He straightens.",
            ],
        },
        injury_text={
            'leg': [
                "He goes down on one knee. Comes back up, jaw set, making no sound. Something recalculates behind his eyes.",
                "His leg buckles. He catches himself on the wall. A long pause — then he comes back, still.",
            ],
            'arm': [
                "One arm goes down. He rearranges his stance around it without acknowledgement. The other arm rises.",
                "He looks at the arm. His eyes go distant for a moment. Then the arm comes back up, wrong-angled, still functional.",
            ],
            'head': [
                "He reels. For a moment his eyes lose the green. Then it floods back and he straightens.",
                "He staggers. One hand goes to his face. Comes away clean. He looks at his hand. He keeps coming.",
            ],
            'torso': [
                "He folds slightly, braces against the pain, and drives forward through it.",
                "He takes the hit full. Stays standing. Looks down at the damage. Looks up. Keeps going.",
            ],
        },
        injured_attack_text={
            'leg': [
                "He crawls one step and launches from the floor. Lower than expected, and from the wrong angle.",
                "He pivots on his good leg and catches you with his bad one as a brace — momentum transferred anyway.",
                "He lurches, but grabs your jacket on the way through. Root-strong, even limping.",
            ],
            'arm': [
                "One arm hangs. The other reaches for your throat.",
                "He grabs your shoulder with his good hand. His grip doesn't account for the missing arm.",
                "He uses his elbow as a ram. The dead arm swings for balance and catches you anyway.",
            ],
            'both_arms': [
                "Both arms compromised. He closes the distance and drives his forehead into yours.",
                "He can't grab you. He uses his weight instead — a full-body slam.",
                "Arms useless, he presses his shoulder into you and shoves.",
            ],
            'has_bat': [
                "He swings your own bat. He's learned its weight faster than seems possible.",
                "The bat connects with your ribs. It feels different when the weight is against you.",
                "He reverses the bat, driving the handle into your sternum.",
                "He uses it one-handed, which should reduce the power. It doesn't.",
            ],
        },
    )


def mimicry_form(colleague_name: str) -> Enemy:
    return Enemy(
        name=f"{colleague_name} [?]",
        hp=40, attack=14, defense=6,
        description=f"It wears {colleague_name}'s face. The mouth opens too wide.",
        hit_text=[
            f"It speaks in {colleague_name}'s voice. It says your name.",
            "It reaches for you. The hand is wrong.",
            "It tilts its head at an angle a neck shouldn't allow.",
            "It moves and the movement is almost right. Almost.",
            f"It knows how {colleague_name} stood. It uses that knowledge now.",
        ],
        death_text=f"The face dissolves. A name echoes in the corridor: {colleague_name}.",
        horror=20, flee_dc=14, plant_weak=False, is_infected=True, dodge_chance=1.6,
        dodge_text={
            'unnatural': [
                "It removes its leg. The leg remains where it was. The rest of it steps out of range. Both watch you.",
                "It tilts back at ninety degrees, suspended. Gravity doesn't seem to apply. It tilts forward again.",
                "It separates at the waist. Top half floats. Bottom half stays. They look at you from different angles.",
                "It faces you, then faces you from the other direction simultaneously. The face is calm on both sides.",
                "The limb you were targeting is no longer where it was. The face watches from where the limb should be.",
            ],
        },
        injury_text={
            'leg': [
                f"The leg bends the wrong way. It adopts this as a new gait. {colleague_name}'s face doesn't change.",
                "One leg goes dark. It sprouts from the hip again — shorter, paler. It walks on the new one.",
            ],
            'arm': [
                "The arm drops at the shoulder. It generates another. Smaller. Darker. Already reaching.",
                f"It looks at the injured arm with {colleague_name}'s face. Interested. Not concerned.",
            ],
            'head': [
                "The face retracts. Another forms below it, upside-down, and looks at you.",
                f"{colleague_name}'s face goes blank for a moment. Then it rearranges. Still watching.",
            ],
            'torso': [
                "It opens the wound and looks at it. Then closes it again, slowly.",
                "The body cavity shows something that isn't human. It looks back at you through the gap.",
            ],
        },
        injured_attack_text={
            'leg': [
                "It moves with the reverse-jointed leg leading. The gait is harder to anticipate.",
                "It drags the broken leg behind it, ignoring it, reaching with both arms.",
                f"It says {colleague_name}'s name. In {colleague_name}'s voice. It moves.",
            ],
            'arm': [
                "It reaches with the new arm. Smaller but more precise.",
                "One arm is gone. The other reaches across the full distance.",
                f"It speaks in {colleague_name}'s voice. It says your name. It closes the gap.",
            ],
        },
    )


def mr_fluffy() -> Enemy:
    return Enemy(
        name="Mr. Fluffy",
        hp=12, attack=6, defense=1,
        description="A rabbit. It should not move like that. Its eyes are entirely green.",
        hit_text=[
            "Small teeth find your ankle. Hot and fast.",
            "It launches itself. You get your arm up in time. Barely.",
            "It moves faster than anything that size should.",
            "It ricochets off the wall and finds you before you reorient.",
            "It bites and releases and is already repositioning.",
            "It comes up under your guard. You feel it before you see it.",
            "It hits your shin and doesn't slow down.",
            "It drops below your centre of gravity and bites upward.",
            "Something lands on your shoulder. You weren't watching that direction.",
            "It uses the wall as a launch point. The angle is wrong in a way you can't block.",
        ],
        death_text="It stops. Eyes dim from green to grey. A smell: soil and something sweet. You stand over what was a rabbit.",
        horror=8, flee_dc=3, plant_weak=True, is_infected=True, dodge_chance=1.8,
        dodge_text={
            'unnatural': [
                "It lifts one hind leg perpendicular to its body — the joint simply bends the wrong way — and your strike passes beneath.",
                "Its torso twists at an angle its skeleton shouldn't allow. It faces you from behind itself. It waits.",
                "It isn't where it was. It is three feet to the left, completely still, watching.",
                "It goes flat. Completely flat, as if boneless. Your strike passes through the space it vacated.",
                "It folds into a shape you have no word for, and your attack finds nothing.",
                "It rotates once around its own spine. Like a key in a lock. Your strike catches the air beside it.",
                "The thing that should be its shoulder socket inverts. Your aim was perfect. There was nothing there to hit.",
                "It doesn't move. The space it occupies rearranges around the incoming blow.",
                "It drops below the floor level — then doesn't, because there is no below — and comes back up already repositioned.",
                "It simply isn't there. It was there. Now it isn't. You don't know when it moved.",
            ],
        },
        injury_text={
            'leg': [
                "It drops to three legs. For a moment, nothing. Then it launches from its haunches — faster, somehow, compensating in a way you don't understand.",
                "One hind leg trails. The others do something that redistributes the load. Its posture becomes something new.",
            ],
            'arm': [
                "A front leg hangs wrong. It tilts its weight to the other and recalibrates instantly.",
                "One front limb stops working. It uses the other three. The change makes its movements harder to predict.",
            ],
            'head': [
                "It shakes itself. The green in its eyes dims briefly. Then intensifies.",
                "Its head droops. Then snaps back up. It looks at you differently. Still coming.",
            ],
            'torso': [
                "It absorbs the blow with its whole small body and keeps moving. The sound it makes isn't a rabbit sound.",
                "You land it solidly. It tumbles, rights itself, and launches again. Small and inexorable.",
            ],
        },
        injured_attack_text={
            'leg': [
                "It launches from its back legs alone, skipping the compromised front. The angle is unexpected.",
                "It comes in low, using the missing leg's absence as a hinge. You weren't expecting the geometry.",
                "Three-legged and still crossing the distance faster than it should.",
            ],
            'arm': [
                "It scrambles with three working limbs. The fourth trails. No less determined.",
                "It compensates with posture — lower, wider, harder to track.",
                "It uses the bad leg as a pivot and swings the good ones at you.",
            ],
        },
    )


def infected_guard() -> Enemy:
    return Enemy(
        name="Infected Guard",
        hp=35, attack=12, defense=7,
        description="His eyes are the wrong colour. Green at the edges.",
        hit_text=[
            "A fist connects with your ribs.",
            "He grabs your wrist. His grip is cold.",
            "He says nothing. He just keeps coming.",
            "He catches your sleeve and uses it to drag you toward him.",
            "A blow lands on your shoulder — aimed at your head, but close enough.",
        ],
        death_text="He drops. Something moves under the skin of his arm, then stops.",
        horror=8, flee_dc=11, plant_weak=False, is_infected=True, dodge_chance=1.1,
        dodge_text={
            'unnatural': [
                "He pivots on one heel and the other leg rises to an angle no spine should allow. Your strike passes over him. He settles back.",
                "His arm snaps backward past the elbow. The joint makes a sound. He doesn't react.",
                "He turns away from your swing mid-arc and the blow catches only jacket. He was already repositioning.",
                "His head drops below your strike angle in a way that requires his neck to bend too far. He straightens again.",
            ],
        },
        injury_text={
            'leg': [
                "His leg gives. He presses through it — the plant compensating. He tilts forward and keeps going.",
                "One leg drags now. He leans to the functioning side. Slower. Not stopped.",
            ],
            'arm': [
                "The arm hangs wrong. He switches — the other comes up without hesitation. The dead one twitches at his side.",
                "He rotates his functional shoulder forward. Adapts without acknowledgement.",
            ],
            'head': [
                "He reels. His eyes go dim then refocus, the green flooding back.",
                "He shakes it off. Whatever hit him registered. He keeps coming.",
            ],
            'torso': [
                "He absorbs the blow and uses it — leans into the hit to close distance.",
                "He folds slightly, stabilises, looks at you. Keeps moving.",
            ],
        },
        injured_attack_text={
            'leg': [
                "He comes in uneven, off his back foot. Still reaching.",
                "A fist finds your shoulder. He's slower. He isn't slow.",
                "He grabs for you with his good leg as leverage and throws all of it into one arm.",
            ],
            'arm': [
                "He catches your sleeve with his good hand. Cold grip.",
                "The one working arm swings at your ribs.",
                "He uses his shoulder as a ram instead. No arm required.",
            ],
        },
    )


def dr_moran_enemy() -> Enemy:
    return Enemy(
        name="Dr. Moran",
        hp=38, attack=14, defense=8,
        description="Phase 5 integration. The roots are her now. She barely registers you're there.",
        hit_text=[
            "A root-wrapped arm catches you across the shoulder. She wasn't looking at you when she did it.",
            "The roots move through her and reach for you. Her hands close on your arm. Cold and very strong.",
            "She steps through you more than toward you. The impact is incidental.",
            "Her arm swings without warning — no windup, no tell. Something older than muscle moving the joint.",
            "She reaches past your guard. Her grip is plant-cold and inexact and still finds you.",
            "The roots floor-level trip you. She is the follow-through.",
            "She exhales. It sounds like breathing. Then she's already hitting you.",
        ],
        death_text="She goes still. The roots that held her slowly release. You stand in the silence of something that was a person.",
        horror=15, flee_dc=14, plant_weak=True, is_infected=True, dodge_chance=1.0,
        dodge_text={
            'unnatural': [
                "Her body tilts backward past any natural angle — hinged at the hip by nothing — and your strike passes over her.",
                "She doesn't move. Your strike moves through the space she occupied. She is somewhere else now.",
                "The roots carry her sideways. Her feet leave the floor for a moment. She returns somewhere different.",
                "Her torso rotates further than a spine permits. She faces away from you. She is still looking at you.",
                "She bends in the middle — both ways, almost simultaneously. Your attack finds neither version.",
                "The floor roots catch her weight and pass her to a different position. Instantaneous. Silent.",
                "Her knees fold forward instead of back. She drops below your swing and rises behind it.",
            ],
        },
        injury_text={
            'leg': [
                "A root compensates immediately, anchoring her from below. The leg becomes irrelevant.",
                "She buckles slightly. The mycelium beneath the floor catches her weight and pushes her upright.",
            ],
            'arm': [
                "The arm falls. A root alongside it takes approximately the same position. She continues.",
                "She looks at the arm. Then continues.",
            ],
            'head': [
                "Her head snaps back. For a moment: complete stillness. Then the roots reassert her posture.",
                "She blinks. Something behind her eyes rearranges. She keeps coming.",
            ],
            'torso': [
                "The blow lands solidly. She barely registers it. The network absorbs the impact for her.",
                "She folds slightly, stabilises, looks at you. Keeps moving.",
            ],
        },
        injured_attack_text={
            'leg': [
                "A root-wrapped arm swings at your ribs. She no longer needs the leg.",
                "She reaches for you from her knees. Still close enough.",
                "She compensates through the floor — the root system becomes a second set of limbs.",
            ],
            'arm': [
                "The root that occupied the arm's position finds your throat instead.",
                "One arm. Enough.",
                "She uses her shoulder as a ram. The arm isn't necessary.",
            ],
        },
    )


def symbiote_sequence_from_moran(state) -> str:
    """
    Called after the Moran fight in the lab wing.
    A plant symbiote detaches from the root network around her and approaches the player's bandaged arm.
    Returns 'absorbed', 'crushed', or 'fled' and sets the matching state flag.
    """
    blank()
    pause(duration=1.5)
    typewrite("  She is still.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  But the roots aren't.", speed='slow', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Something moves in the tangle at her shoulder.", speed='slow', color=C.DGREEN)
    typewrite("  Not her. Something inside the network. Small.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    typewrite("  It drops to the floor.", speed='crawl', color=C.DGREEN)
    typewrite("  Thumb-sized. It steadies itself.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    typewrite("  It turns toward you.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Then toward your arm.", speed='slow', color=C.DRED)
    typewrite("  Your bandage.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=2.0)

    separator()
    typewrite("  absorb    — reach out. let it come to you.", color=C.DGREEN, speed='instant')
    typewrite("  crush     — end it.", color=C.DRED, speed='instant')
    typewrite("  step back — see what it does.", color=C.DGRAY, speed='instant')
    separator()
    blank()
    typewrite("  You have 30 seconds.", color=C.DGRAY, speed='instant')
    blank()

    choice = countdown_input("your choice", timeout=30)
    cl = (choice or "").lower()

    if _m(cl, 'crush', 'kill', 'stomp', 'smash', 'squash', 'destroy', 'stop', 'hit', 'stamp'):
        blank()
        typewrite("  You bring your heel down.", speed='slow', color=C.DRED)
        blank()
        pause(duration=0.5)
        horror_flash("YOUR ARM EXPLODES IN PAIN.")
        blank()
        typewrite("  Not your heel. Your arm.", speed='slow', color=C.DRED)
        typewrite("  From elbow to fingertip. White and electric.", speed='crawl', color=C.DRED)
        typewrite("  The bandage smokes at the edges.", speed='slow', color=C.DRED)
        blank()
        pause(duration=1.5)
        typewrite("  The pain clears slowly.", speed='slow', color=C.DGRAY)
        typewrite("  And with it — understanding.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.0)
        typewrite("  The network is connected. All of it.", speed='slow', color=C.DGRAY)
        typewrite("  If you destroy the source — the core beneath the greenhouse floor —",
                  speed='slow', color=C.DGREEN)
        typewrite("  the mycelium would retract. All at once.", speed='crawl', color=C.DGREEN)
        typewrite("  Like a body pulling back from heat.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  There would be a window.", speed='crawl', color=C.WHITE)
        typewrite("  Not long. But a window.", speed='crawl', color=C.DGRAY)
        blank()
        state.damage(8)
        state.flag("symbiote_crushed")
        blank()
        pause()
        return "crushed"

    if _m(cl, 'absorb', 'take', 'hold', 'reach', 'accept', 'yes', 'arm', 'hand', 'allow'):
        blank()
        typewrite("  You hold out your arm.", speed='slow', color=C.DGREEN)
        typewrite("  The creature moves toward you.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=2.0)
        typewrite("  It reaches the bandage.", speed='crawl', color=C.DGREEN)
        typewrite("  Presses against it.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  The bandage falls away.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  Your arm is clean underneath.", speed='slow', color=C.WHITE)
        typewrite("  No wound. No mark.", speed='slow', color=C.WHITE)
        typewrite("  Just warmth.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  Something new at the edge of your thoughts.", speed='slow', color=C.DGREEN)
        typewrite("  A second rhythm. Not yours. Not quite the plant's either.",
                  speed='crawl', color=C.DGREEN)
        typewrite("  Something in between.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  You understand what you've done.", speed='slow', color=C.DGRAY)
        typewrite("  You don't yet understand what you've received.", speed='crawl', color=C.DGRAY)
        blank()
        state.flag("symbiote_absorbed")
        state.flag("bandage_removed")
        blank()
        pause()
        return "absorbed"

    # Default / timeout: symbiote retreats back into the root network
    blank()
    typewrite("  You step back.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    typewrite("  The creature pauses.", speed='crawl', color=C.DGREEN)
    typewrite("  Considers you.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)
    typewrite("  Then it moves back to the roots.", speed='slow', color=C.DGREEN)
    typewrite("  Into the wall. Gone.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  You still have the bandage.", speed='slow', color=C.DGRAY)
    typewrite("  Whatever was under it stays under it.", speed='crawl', color=C.DGRAY)
    blank()
    pause()
    return "fled"


def phase2_subject_medical() -> Enemy:
    return Enemy(
        name="[Subject — no ID]",
        hp=28, attack=9, defense=4,
        description="They move purposefully. Level 3 integration. Their eyes track you with something still in them.",
        hit_text=[
            "They move into you. No anger. No fear.",
            "Their hands find your shoulder. Cold and deliberate.",
            "A low, steady exhalation. They keep coming.",
            "They reach with both arms. The grip is methodical.",
            "They press close. You smell soil and something organic.",
        ],
        death_text="They go still. The exhalation stops. There is a smell like soil after rain.",
        horror=10, flee_dc=9, plant_weak=True, is_infected=True, dodge_chance=1.0,
        dodge_text={
            'unnatural': [
                "Their body leans further than any spine should allow. They correct. Your strike grazes nothing.",
                "They step sideways without looking — a fraction too early, a fraction too precise.",
                "Their head pivots to watch your strike coming. They aren't afraid. Just watching.",
                "An arm interposes between your weapon and their body without them seeming to decide it.",
            ],
        },
        injury_text={
            'leg': [
                "They go down on one knee. Rise. Continue. No acknowledgement.",
                "The leg twists. They use the new angle to lean into their movement rather than fight it.",
            ],
            'arm': [
                "The arm goes down. They switch. Seamless. The plant compensates.",
                "One arm hangs. They reorient. The other extends.",
            ],
            'head': [
                "They pause. A long pause. Then the pause ends and they come back.",
                "Their eyes close briefly. Open. The same purpose. Still coming.",
            ],
            'torso': [
                "They continue. They may not have felt it the way you'd feel it.",
                "They absorb it and keep moving. The methodology doesn't change.",
            ],
        },
        injured_attack_text={
            'leg': [
                "They move on a damaged leg. Slower. Still deliberate.",
                "They lurch forward, off-footing, but the hands are still purposeful.",
                "They reach for your shoulder. The approach is slower. The intent isn't.",
            ],
            'arm': [
                "One arm. Still methodical.",
                "They close distance and press their good shoulder into yours.",
                "They reach with what works. Still precise.",
            ],
        },
    )


def phase2_subject_okafor() -> Enemy:
    return Enemy(
        name="Dr. Sable Okafor",
        hp=35, attack=11, defense=5,
        description="Level 2 integration sliding toward 3. She fights every step the plant takes. You can see it.",
        hit_text=[
            "Her hands reach for you. She looks horrified by them.",
            "A blow that lands wrong — like she pulled it at the last moment.",
            "She speaks while she moves. Words almost recognisable.",
            "She reaches and then flinches back, then reaches again. The plant wins.",
            "Her grip is uncertain. She holds on anyway.",
        ],
        death_text="She goes down slowly. Like someone choosing to sit. The green dims from her eyes.",
        horror=12, flee_dc=8, plant_weak=True, is_infected=True, dodge_chance=1.0,
        dodge_text={
            'unnatural': [
                "Her arm jerks back with a speed she didn't choose. She looks at it. 'I'm trying,' she says. Unclear to whom.",
                "She stumbles — then recovers with more precision than the stumble allowed. The plant correcting the error.",
                "She pivots. Her face shows something like apology. Your strike finds empty space.",
                "She flinches away from your aim before you've committed. Something in her saw it coming.",
            ],
        },
        injury_text={
            'leg': [
                "She drops. Her face shows genuine pain before the plant smooths it away. She gets up.",
                "She limps. She's still in there. 'Don't stop,' she says. Her voice. Hers.",
            ],
            'arm': [
                "Her arm drops. She stares at it. 'It's okay,' she says, softly. 'Keep going.' Her words. You think.",
                "The arm goes dead. She looks frightened — briefly. Then something smooths the fear out.",
            ],
            'head': [
                "She staggers. Her hand goes to her head. 'I can feel it,' she says. 'I can still feel it.'",
                "The blow lands. She blinks. For a moment her eyes are clearer. Then the green comes back.",
            ],
            'torso': [
                "She makes a sound you recognise as pain. Then it's gone. 'It doesn't matter,' she says.",
                "She takes it. Folds slightly. 'Okay,' she says, to herself. Still moving.",
            ],
        },
        injured_attack_text={
            'leg': [
                "She comes in off her bad leg. A pulled punch — not from mercy. From limitation.",
                "She reaches with both hands. Her face is somewhere else.",
                "She drags the damaged leg forward. The reach is still there.",
            ],
            'arm': [
                "She uses her good arm. Pulls back slightly at the last moment.",
                "Her hands reach for you. She looks horrified by them.",
                "One arm, extended with uncertainty she can't quite express.",
            ],
        },
    )


def phase2_subject_arlen() -> Enemy:
    return Enemy(
        name="Thomas Arlen",
        hp=30, attack=10, defense=4,
        description="Level 3 sliding toward 4. More gone than Okafor. His movement is purposeful but fractured.",
        hit_text=[
            "He lurches forward. More the plant than him.",
            "Something warm touches your arm. Recoils when you move.",
            "He says something. Most of it is gone.",
            "He reaches and the motion has no hesitation left in it.",
            "A shove — unbalanced, still effective.",
        ],
        death_text="He folds. Slowly. The roots in the floor briefly reach toward him, then withdraw.",
        horror=10, flee_dc=7, plant_weak=True, is_infected=True, dodge_chance=1.1,
        dodge_text={
            'unnatural': [
                "His body jags sideways — too fast for what he looks like. The plant running his frame.",
                "He steps aside and his eyes follow a full second later.",
                "His arm interposes itself between your strike and his body without him seeming to decide it.",
                "He leans away before you've fully committed. Something in him reads your intent.",
            ],
        },
        injury_text={
            'leg': [
                "He doesn't register it at first. Then he does. Then the plant overrides it and he keeps going.",
                "He goes down on the wrong leg, catches himself wrong, rises wrong. Still rises.",
            ],
            'arm': [
                "The arm stops. He looks at it for a moment. It twitches. Continues on anyway.",
                "One arm drops. He uses the other. Less of him than before.",
            ],
            'head': [
                "He stumbles. His eyes lose focus entirely. Then focus returns — different focus.",
                "He pauses. Something inside him reasserts. Which part of him, you can't tell.",
            ],
            'torso': [
                "He absorbs it. The fraction of him that noticed it doesn't communicate to the rest.",
                "He keeps moving. The hit happened. He doesn't know what to do with that.",
            ],
        },
        injured_attack_text={
            'leg': [
                "He lurches more than before. Still reaching. Still almost there.",
                "He says something. Most of it is gone. He closes the distance anyway.",
                "Something warm reaches for your arm. Recoils. Tries again.",
            ],
            'arm': [
                "One arm. What's left of him drives it forward.",
                "He reaches with his good arm. More the plant than him.",
                "He uses his shoulder instead — no finesse, just direction.",
            ],
        },
    )


# ── dice ─────────────────────────────────────────────────────────────────────

def d20() -> int:  return random.randint(1, 20)
def d8()  -> int:  return random.randint(1, 8)
def d6()  -> int:  return random.randint(1, 6)


# ── phantom item detection ────────────────────────────────────────────────────

def _check_phantom_item(choice, state):
    """
    Returns the phantom item name if the player referenced something they don't
    have or that doesn't exist. Returns None if the action is plausible.
    """
    cl = choice.lower()

    for keyword in sorted(_GAME_WEAPONS, key=len, reverse=True):
        if re.search(r'\b' + re.escape(keyword) + r'\b', cl):
            if not state.has_item(_GAME_WEAPONS[keyword]):
                return keyword

    for item in _IMPOSSIBLE_ITEMS:
        if re.search(r'\b' + re.escape(item) + r'\b', cl):
            return item

    return None


def _narrate_phantom(choice, phantom_item, enemy):
    blank()

    is_magic = phantom_item in {
        'fireball', 'magic', 'spell', 'lightning', 'thunder', 'arcane',
        'teleport', 'fly', 'summon', 'levitate',
    }

    if is_magic:
        typewrite(f"  You attempt it.", color=C.WHITE, speed='fast')
        pause(duration=0.6)
        typewrite("  Nothing happens.", color=C.DGRAY, speed='fast')
        pause(duration=0.4)
        typewrite("  The universe declines.", color=C.DGRAY, speed='fast')
    else:
        action_verbs = ['swing', 'bring', 'raise', 'drive', 'slam', 'stab',
                        'slash', 'throw', 'fire', 'shoot', 'hurl', 'pull out']
        verb = next((w for w in action_verbs if w in choice.lower()), 'swing')
        typewrite(f"  You {verb} the {phantom_item} in a wide, decisive sweep.",
                  color=C.WHITE, speed='fast')
        pause(duration=0.5)
        typewrite("  It deals no damage.", color=C.DGRAY, speed='fast')
        pause(duration=0.4)
        typewrite(f"  ...you realise you don't have a {phantom_item}.",
                  color=C.DGRAY, speed='fast')

    blank()
    reactions = [
        f"  {enemy.name} tilts its head.",
        f"  {enemy.name} stops. That was apparently not a threat.",
        f"  {enemy.name} watches. A very long moment passes.",
    ]
    typewrite(random.choice(reactions), color=C.DGRAY, speed='fast')
    blank()


# ── body-part targeting ───────────────────────────────────────────────────────

_TARGET_DODGE_BASE = {
    'leg':   0.30,
    'arm':   0.25,
    'head':  0.38,
    'torso': 0.16,
}

_GENERIC_UNNATURAL_DODGE = [
    "It moves in a direction that does not exist. You hit air.",
    "Its limb bends past any natural limit. Your strike passes through.",
    "It folds into itself and expands from a different position.",
    "The part you were targeting is no longer where it was.",
]

_GENERIC_NATURAL_DODGE = [
    "They step back. Your strike misses.",
    "They turn with the blow. It doesn't land clean.",
    "They move faster than you expected.",
    "The aim was right. The timing wasn't.",
]


def _detect_target(choice: str) -> str:
    """Returns 'leg', 'arm', 'head', 'torso', or None."""
    cl = choice.lower()
    if re.search(r'\b(leg|knee|shin|ankle|foot|feet|thigh|calf|hind leg)\b', cl):
        return 'leg'
    if re.search(r'\b(arm|elbow|wrist|hand|shoulder|fist|forearm|tentacle|tendril|limb)\b', cl):
        return 'arm'
    if re.search(r'\b(head|face|jaw|skull|temple|eye|eyes|neck|throat)\b', cl):
        return 'head'
    if re.search(r'\b(torso|chest|ribs|stomach|gut|belly|body|trunk|core|side)\b', cl):
        return 'torso'
    return None


def _try_targeted_dodge(enemy: Enemy, target: str) -> tuple:
    """Returns (dodged: bool, description: str)."""
    base = _TARGET_DODGE_BASE.get(target, 0.25)
    chance = min(0.72, base * enemy.dodge_chance)

    if random.random() < chance:
        if enemy.is_infected:
            pool = enemy.dodge_text.get('unnatural') or _GENERIC_UNNATURAL_DODGE
        else:
            pool = enemy.dodge_text.get('natural') or _GENERIC_NATURAL_DODGE
        return True, random.choice(pool)
    return False, ""


def _apply_injury(enemy: Enemy, target: str) -> str:
    """Applies injury state and returns a narrative consequence string."""
    if target == 'leg':
        if enemy.injury_states.get('leg'):
            return ""
        enemy.injury_states['leg'] = True
        texts = enemy.injury_text.get('leg', [])
        return random.choice(texts) if texts else ""

    if target == 'arm':
        arms_hit = enemy.injury_states.get('arms_hit', 0) + 1
        enemy.injury_states['arms_hit'] = arms_hit
        if arms_hit >= 2:
            enemy.injury_states['both_arms'] = True
            enemy.injury_states['one_arm'] = False
            texts = enemy.injury_text.get('both_arms') or enemy.injury_text.get('arm', [])
        else:
            enemy.injury_states['one_arm'] = True
            texts = enemy.injury_text.get('arm', [])
        return random.choice(texts) if texts else ""

    if target == 'head':
        if enemy.injury_states.get('head'):
            return ""
        enemy.injury_states['head'] = True
        texts = enemy.injury_text.get('head', [])
        return random.choice(texts) if texts else ""

    if target == 'torso':
        if enemy.injury_states.get('torso'):
            return ""
        enemy.injury_states['torso'] = True
        texts = enemy.injury_text.get('torso', [])
        return random.choice(texts) if texts else ""

    return ""


# ── enemy attack resolution ───────────────────────────────────────────────────

def _get_enemy_attack_modifiers(enemy: Enemy) -> tuple:
    """
    Returns (dmg_multiplier: float, miss_dc_bonus: int, hit_text_pool: list).
    Injury states reduce damage and/or increase miss DC.
    """
    dmg_mult = 1.0
    miss_dc_bonus = 0
    pool_keys = []

    if enemy.injury_states.get('both_arms'):
        dmg_mult *= 0.50
        pool_keys.append('both_arms')
    elif enemy.injury_states.get('one_arm'):
        dmg_mult *= 0.75
        pool_keys.append('arm')

    if enemy.injury_states.get('leg'):
        dmg_mult *= 0.85
        pool_keys.append('leg')

    if enemy.injury_states.get('head'):
        miss_dc_bonus += 4
        pool_keys.append('head')

    if enemy.injury_states.get('torso'):
        dmg_mult *= 0.70
        pool_keys.append('torso')

    if enemy.injury_states.get('has_bat'):
        # Marcus holding your bat overrides all other injury flavour text.
        pool_keys = ['has_bat']

    # Every active injury keeps contributing its own flavour text — targeting
    # a new body part should never make an earlier injury's text disappear.
    hit_pool = []
    for key in pool_keys:
        hit_pool.extend(enemy.injured_attack_text.get(key, []))
    if not hit_pool:
        hit_pool = enemy.hit_text

    return dmg_mult, miss_dc_bonus, hit_pool


def _enemy_miss_text(enemy: Enemy) -> str:
    if enemy.injury_states.get('leg') and enemy.injury_states.get('head'):
        return f"{enemy.name} stumbles, swings blind. Misses."
    if enemy.injury_states.get('head'):
        return f"{enemy.name} swings erratically. It doesn't find you."
    if enemy.injury_states.get('leg'):
        return f"{enemy.name} lurches. The blow goes wide."
    return f"{enemy.name}'s strike misses you."


def _enemy_attack_turn(enemy: Enemy, state, attack_scale: float = 1.0) -> None:
    """Resolve one enemy attack, applying injury modifiers."""
    blinded = enemy.injury_states.get('blinded', 0)
    if blinded > 0:
        enemy.injury_states['blinded'] = blinded - 1
        if blinded == 2:
            typewrite("  Blinded — swings wide, hits nothing.", color=C.DGRAY, speed='fast')
        else:
            typewrite("  Still dazed from the light. The swing goes nowhere.", color=C.DGRAY, speed='fast')
        return
    dmg_mult, miss_dc_bonus, hit_pool = _get_enemy_attack_modifiers(enemy)
    roll = d20()
    if roll >= 8 + miss_dc_bonus:
        base = d6() + int(enemy.attack * attack_scale) // 4
        dmg = max(1, int(base * dmg_mult))
        state.damage(dmg)
        if hit_pool:
            typewrite(f"  {random.choice(hit_pool)}", color=C.DRED, speed='normal')
        typewrite(f"  −{dmg} HP.", color=C.RED, speed='fast')
        if enemy.horror > 0:
            state.shock(2)
    else:
        typewrite(f"  {_enemy_miss_text(enemy)}", color=C.DGRAY, speed='fast')


# ── Marcus bat-grab mechanic ─────────────────────────────────────────────────

def _marcus_grab_bat(state, enemy: Enemy, cur_weapon_name: str) -> tuple:
    """
    Marcus catches the baseball bat mid-swing at ≤50% HP.
    Returns (new_weapon_name: str, new_weapon_bonus: int).
    """
    enemy.injury_states['grab_attempted'] = True

    blank()
    typewrite("  He catches the bat.", color=C.DRED, speed='crawl')
    pause(duration=0.8)
    typewrite("  Mid-swing. His hand closes around the barrel without flinching.",
              color=C.DRED, speed='slow')
    pause(duration=0.6)
    typewrite("  He twists.", color=C.DRED, speed='crawl')
    blank()

    roll = d20()
    if roll >= 14:
        typewrite("  You hold. Your knuckles go white.", color=C.WHITE, speed='slow')
        typewrite("  He releases. His face doesn't change.", color=C.DGRAY, speed='slow')
        blank()
        return cur_weapon_name, 2

    typewrite("  Your grip breaks.", color=C.DRED, speed='slow')
    pause(duration=0.5)
    typewrite("  He holds it now.", color=C.DRED, speed='crawl')
    blank()
    pause(duration=1.0)

    state.remove_item("baseball bat")
    enemy.injury_states['has_bat'] = True

    has_axe   = state.has_item("fire axe")
    has_sword = state.has_item("ceremonial sword")

    if has_axe:
        typewrite("  The axe. You reach for it.", color=C.WHITE, speed='slow')
        blank()
        return "fire axe", 4
    if has_sword:
        typewrite("  The sword. You draw it.", color=C.WHITE, speed='slow')
        blank()
        return "ceremonial sword", 3

    typewrite("  Your hands are empty.", color=C.WHITE, speed='slow')
    typewrite("  You close the distance instead.", color=C.DGRAY, speed='slow')
    blank()
    return "", 0


# ── combat loop ──────────────────────────────────────────────────────────────

def run_combat(state, enemy: Enemy, weapon_bonus: int = 0, weapon_name: str = "",
               env_actions: dict = None) -> str:
    """
    Freeform turn-based combat.
    Returns: "win" | "flee" | "death" | env_actions["action_result"] if triggered.

    env_actions (optional) enables discoverable environmental actions:
        look_keywords  — words that trigger the look turn (costs a turn, enemy attacks)
        look_text      — callable() that prints what the player finds
        action_keywords — words that trigger the special action (only after looking)
        action_text    — callable() that narrates the action
        action_result  — str returned as the combat result
        _state         — [False] mutable flag for discovery tracking
    """
    blank()
    horror_flash(enemy.description)
    state.shock(enemy.horror)
    blank()
    pause(duration=1.2)

    cur_weapon_name  = weapon_name
    cur_weapon_bonus = weapon_bonus

    while enemy.hp > 0 and state.hp > 0:
        separator()
        status_bar(state)
        typewrite(f"\n  {enemy.name}  [HP {enemy.hp}]", color=C.DRED, speed='instant')
        if cur_weapon_name:
            typewrite(f"  Weapon: {cur_weapon_name}", color=C.DGRAY, speed='instant')
        _show_injury_status(enemy)
        blank()
        typewrite("  describe your action / use item / flee", color=C.DGRAY, speed='instant')

        choice = get_input()

        # Inventory check — free action, no enemy turn
        if _m(choice, 'inventory', 'inv', 'bag', 'pack', 'what do i have', 'what have i got'):
            show_inventory(state)
            continue

        # Environmental action: use discovered item/opportunity (only after looking)
        if (env_actions and env_actions["_state"][0]
                and not env_actions.get("action_used", False)
                and _m(choice, *env_actions["action_keywords"])):
            env_actions["action_text"]()
            on_action = env_actions.get("on_action")
            if on_action:
                on_action(enemy, state)
                env_actions["action_used"] = True
                # turn consumed — fall through to enemy attack below
            else:
                return env_actions["action_result"]

        # Environmental action: look around — costs a turn, enemy gets free attack
        elif env_actions and _m(choice, *env_actions["look_keywords"]):
            if not env_actions["_state"][0]:
                env_actions["look_text"]()
                env_actions["_state"][0] = True
                if enemy.hp > 0 and state.hp > 0:
                    _enemy_attack_turn(enemy, state)
                continue  # enemy turn already handled above
            else:
                typewrite("  You already clocked it. Use what you found.", color=C.DGRAY, speed='fast')

        elif _m(choice, 'use', 'item', 'heal', 'kit', 'first', 'aid', 'bandage',
                'sedative', 'flashlight', 'inject'):
            _target = _extract_item_name_from_choice(choice.lower(), state)
            if _target in _WEAPON_ITEMS:
                # "use the axe/sword/bat" — route as a weapon attack
                phantom = _check_phantom_item(choice, state)
                if phantom:
                    _narrate_phantom(choice, phantom, enemy)
                else:
                    plant_bonus = 3 if (enemy.plant_weak and _target in ("ceremonial sword", "fire axe")) else 0
                    _handle_attack(choice, enemy, cur_weapon_bonus, cur_weapon_name, plant_bonus, state)
                    if (enemy.can_grab_weapon
                            and not enemy.injury_states.get('grab_attempted')
                            and cur_weapon_name == "baseball bat"
                            and enemy.hp <= enemy.max_hp // 2
                            and random.random() < 0.50):
                        cur_weapon_name, cur_weapon_bonus = _marcus_grab_bat(
                            state, enemy, cur_weapon_name
                        )
            elif _target:
                _use_combat_item(state, _target, enemy)
            elif not state.inventory:
                typewrite("  You have nothing.", color=C.DGRAY, speed='fast')
            else:
                typewrite("  Items: " + ", ".join(state.inventory.keys()),
                          color=C.WHITE, speed='instant')
                name = get_input().lower().strip()
                _use_combat_item(state, name, enemy)

        elif _m(choice, 'weakness', 'opening', 'pattern', 'tell', 'rhythm') and \
                _m(choice, 'study', 'observe', 'watch', 'analyze', 'analyse', 'identify',
                   'find', 'look for', 'search for', 'scout', 'read'):
            blank()
            if enemy.injury_states.get('weakness_marked'):
                typewrite("  You already know where to hit it. Use it.", color=C.DGRAY, speed='fast')
            else:
                typewrite(f"  You hold back and watch {enemy.name}'s movements.",
                          color=C.WHITE, speed='slow')
                typewrite("  There — a beat it always repeats. An opening.", color=C.DGREEN, speed='slow')
                enemy.injury_states['weakness_marked'] = True
            blank()
            if enemy.hp > 0 and state.hp > 0:
                _enemy_attack_turn(enemy, state)
            continue

        elif (_m(choice, 'flee', 'run', 'escape', 'retreat', 'back', 'leave', 'go')
              and not bool(_BASIC_ATTACK_VERBS & set(choice.lower().split()))):
            if d20() >= enemy.flee_dc:
                blank()
                typewrite("  You run. You don't look back.", color=C.YELLOW, speed='normal')
                blank()
                return "flee"
            else:
                typewrite("  No way out.", color=C.DRED, speed='fast')

        else:
            phantom = _check_phantom_item(choice, state)
            if phantom:
                _narrate_phantom(choice, phantom, enemy)
            else:
                plant_bonus = 3 if (enemy.plant_weak and cur_weapon_name in ("ceremonial sword", "fire axe")) else 0
                _handle_attack(choice, enemy, cur_weapon_bonus, cur_weapon_name, plant_bonus, state)

                # Marcus bat-grab: triggers once when he reaches 50% HP
                if (enemy.can_grab_weapon
                        and not enemy.injury_states.get('grab_attempted')
                        and cur_weapon_name == "baseball bat"
                        and enemy.hp <= enemy.max_hp // 2
                        and random.random() < 0.50):
                    cur_weapon_name, cur_weapon_bonus = _marcus_grab_bat(
                        state, enemy, cur_weapon_name
                    )

        # Enemy turn
        if enemy.hp > 0 and state.hp > 0:
            _enemy_attack_turn(enemy, state)

    if state.hp <= 0:
        return "death"

    blank()
    typewrite(f"  {enemy.death_text}", color=C.DGREEN, speed='slow')
    blank()
    return "win"


def _show_injury_status(enemy: Enemy):
    """Prints a one-line injury summary when the enemy has active injuries."""
    parts = []
    if enemy.injury_states.get('leg'):
        parts.append("limping")
    if enemy.injury_states.get('both_arms'):
        parts.append("both arms compromised")
    elif enemy.injury_states.get('one_arm'):
        parts.append("one arm down")
    if enemy.injury_states.get('head'):
        parts.append("disoriented")
    if enemy.injury_states.get('torso'):
        parts.append("torso wounded")
    if enemy.injury_states.get('has_bat'):
        parts.append("armed with your bat")
    if parts:
        typewrite(f"  [{', '.join(parts)}]", color=C.DGREEN, speed='instant')


_PASTED_TEXT_REPLIES = [
    "It pauses, genuinely confused by the wall of text. So are you. Nothing happens.",
    "You recite what might be the station's entire OSHA compliance manual at it. It is unmoved.",
    "Ctrl+V is not a weapon this station's armoury recognises. It waits for you to try something real.",
    "Somewhere, a screenwriter weeps. Untouched by your paste job, it takes a step closer.",
]


def _looks_pasted(text: str) -> bool:
    """Heuristic for pasted walls of text gaming the detail bonus below:
    newlines (a paste artefact get_input() wouldn't otherwise produce),
    excessive length, or a low ratio of distinct words to total words
    (the same phrase copied over and over)."""
    if '\n' in text or '\r' in text:
        return True
    if len(text) > 400:
        return True
    words = text.lower().split()
    if len(words) >= 10 and len(set(words)) / len(words) < 0.35:
        return True
    return False


def _detail_score(text: str) -> int:
    """0-3 score for descriptive effort, based on distinct words (not raw
    length, so padding/repetition doesn't count). Rewards an intricate,
    specific action over a one-word verb."""
    distinct = len(set(re.findall(r"[a-zA-Z']+", text.lower())))
    if distinct >= 12:
        return 3
    if distinct >= 7:
        return 2
    if distinct >= 4:
        return 1
    return 0


def _handle_attack(choice: str, enemy: Enemy, weapon_bonus: int, weapon_name: str,
                   plant_bonus: int, state=None):
    if _looks_pasted(choice):
        typewrite(f"  {random.choice(_PASTED_TEXT_REPLIES)}", color=C.DYELLOW, speed='fast')
        return

    words  = set(choice.lower().split())
    is_basic = len(words) <= 2 and bool(_BASIC_ATTACK_VERBS & words)
    target = _detect_target(choice)
    detail = _detail_score(choice)
    weakness_marked = enemy.injury_states.get('weakness_marked', False)

    # Targeted attacks: check dodge first
    if target:
        dodged, dodge_desc = _try_targeted_dodge(enemy, target)
        if dodged:
            if dodge_desc:
                typewrite(f"  {dodge_desc}", color=C.WHITE, speed='fast')
            typewrite("  Your attack misses.", color=C.DYELLOW, speed='fast')
            blank()
            return

    hit  = False
    dmg  = 0
    roll = d20() + weapon_bonus

    if is_basic:
        if roll >= enemy.defense + 5:
            dmg = d8() + weapon_bonus + plant_bonus
            enemy.hp -= dmg
            hit = True
            typewrite(f"  You strike. {dmg} damage.", color=C.YELLOW, speed='fast')
        elif roll >= enemy.defense:
            dmg = d6() + plant_bonus
            enemy.hp -= dmg
            hit = True
            typewrite(f"  Glancing blow. {dmg} damage.", color=C.DYELLOW, speed='fast')
        else:
            typewrite("  You miss.", color=C.DGRAY, speed='fast')
    else:
        inventory = state.inventory if state is not None else None
        rating, narration = _ai_adjudicate_attack(choice, enemy.name, weapon_name, inventory)

        if rating == "MISS":
            typewrite(f"  {narration or 'It does not work.'}", color=C.DGRAY, speed='fast')
            return

        # A genuinely detailed, specific action gets a to-hit bonus on top of
        # the dice — an intricate plan should land more reliably than a guess.
        if roll + detail * 2 < enemy.defense:
            typewrite(f"  {narration or 'You miss.'}", color=C.DGRAY, speed='fast')
            return
        elif roll >= enemy.defense + 5 or rating in ("EXCEPTIONAL", "BRUTAL"):
            base = d8() + weapon_bonus + plant_bonus
        else:
            base = d6() + plant_bonus

        mult = {"STANDARD": 1.0, "CLEVER": 1.5, "BRUTAL": 1.75, "EXCEPTIONAL": 2.0}.get(rating, 1.0)
        # Detail stacks on top of the rating multiplier — up to +45% more for
        # a fully fleshed-out, specific action (detail == 3).
        mult *= 1.0 + 0.15 * detail
        dmg = max(1, int(base * mult))
        enemy.hp -= dmg
        hit = True

        if narration:
            typewrite(f"  {narration}", color=C.WHITE, speed='fast')
        label = {"CLEVER": " [creative]", "BRUTAL": " [brutal]", "EXCEPTIONAL": " [exceptional]"}.get(rating, "")
        if detail >= 2:
            label += " [detailed]"
        color = C.YELLOW if rating in ("EXCEPTIONAL", "BRUTAL") else C.DYELLOW
        typewrite(f"  {dmg} damage.{label}", color=color, speed='fast')

    # A weakness identified last turn pays off here, then is spent.
    if hit and weakness_marked:
        bonus_dmg = max(1, dmg // 2)
        dmg += bonus_dmg
        enemy.hp -= bonus_dmg
        enemy.injury_states['weakness_marked'] = False
        typewrite(f"  You hit exactly where you saw the opening. +{bonus_dmg} damage.",
                  color=C.GREEN, speed='fast')

    # Apply body-part injury on a hit
    if hit and target and dmg > 0:
        injury_desc = _apply_injury(enemy, target)
        if injury_desc:
            blank()
            typewrite(f"  {injury_desc}", color=C.DRED, speed='slow')


def _standard_attack_roll(enemy: Enemy, weapon_bonus: int, plant_bonus: int):
    roll = d20() + weapon_bonus
    if roll >= enemy.defense + 5:
        dmg = d8() + weapon_bonus + plant_bonus
        enemy.hp -= dmg
        typewrite(f"  You strike. {dmg} damage.", color=C.YELLOW, speed='fast')
    elif roll >= enemy.defense:
        dmg = d6() + plant_bonus
        enemy.hp -= dmg
        typewrite(f"  Glancing blow. {dmg} damage.", color=C.DYELLOW, speed='fast')
    else:
        typewrite("  You miss.", color=C.DGRAY, speed='fast')


def _ai_adjudicate_attack(player_input: str, enemy_name: str, weapon_name: str,
                          inventory=None) -> tuple:
    """
    Calls claude-haiku to rate and narrate a creative combat action.
    Returns (rating, narration) where rating is STANDARD|CLEVER|BRUTAL|EXCEPTIONAL|MISS.
    Falls back to ("STANDARD", "") on any error.
    """
    from ai.npc import get_client
    client = get_client()
    if client is None:
        return "STANDARD", ""

    inv_line = ""
    if inventory:
        other = [k for k in inventory if k != weapon_name]
        if other:
            inv_line = f"\nPlayer also carries (all usable as improvised weapons or thrown distractions): {', '.join(other)}"

    prompt = (
        f"You are the combat narrator for a horror text adventure set in an abandoned research station overrun by alien plant matter.\n"
        f"Enemy: {enemy_name}\n"
        f"Player's weapon: {weapon_name or 'bare hands'}{inv_line}\n"
        f"Player's action: \"{player_input}\"\n\n"
        "Rate this combat action. Be GENEROUS — any physically possible attack using items they actually have should succeed.\n"
        "If the player feints with one thing and strikes with another: CLEVER or EXCEPTIONAL.\n"
        "If the player throws or uses a carried item as a distraction: CLEVER.\n"
        "If the player dual-wields or describes a combo: CLEVER or EXCEPTIONAL.\n"
        "If the player describes visceral, committed carnage: BRUTAL.\n"
        "Only rate MISS if the action is physically impossible or uses items/weapons they don't have.\n\n"
        "Ratings:\n"
        "STANDARD    — direct attack, no special creativity (normal damage)\n"
        "CLEVER      — feint, distraction, improvised tactic, dual-wield, combo (+50% damage)\n"
        "BRUTAL      — fully committed, vicious, maximum carnage (+75% damage)\n"
        "EXCEPTIONAL — spectacularly inventive or memorably violent (×2 damage)\n"
        "MISS        — physically impossible, or uses items not in their possession\n\n"
        "Respond ONLY in this format — no other text:\n"
        "RATING|One vivid sentence, second person, present tense, 20 words max."
    )

    try:
        resp = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=80,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = resp.content[0].text.strip()
        if '|' in raw:
            rating, narration = raw.split('|', 1)
            rating = rating.strip().upper()
            if rating in ("STANDARD", "CLEVER", "BRUTAL", "EXCEPTIONAL", "MISS"):
                return rating, narration.strip()
    except Exception:
        pass

    return "STANDARD", ""


_MERCY_ATTACK_WORDS = {
    'hit', 'attack', 'fight', 'strike', 'stab', 'swing', 'slash',
    'cut', 'charge', 'lunge', 'kick', 'punch', 'axe', 'sword', 'bat',
    'kill', 'smash', 'bash', 'beat', 'harm',
}

_MERCY_DEFEND_WORDS = {
    'block', 'dodge', 'duck', 'evade', 'sidestep', 'parry', 'deflect',
    'brace', 'crouch', 'avoid', 'shield', 'guard', 'step back', 'lean',
    'move aside', 'move away', 'pull back', 'back up', 'step aside',
}


def mercy_check(subject_name: str, plea_line: str, info_line: str, state,
                mercy_text: str, mercy_flag: str,
                symbiote_info: str = None) -> str:
    """
    Presents the mercy choice after the hesitation threshold is reached.
    Returns: "mercy" | "leave" | "symbiote" | "declined"
    """
    blank()
    separator('─')
    typewrite(f"  {subject_name} stops.", color=C.DGRAY, speed='crawl')
    pause(duration=1.0)
    typewrite(f'  "{plea_line}"', color=C.WHITE, speed='crawl')
    blank()
    separator('─')
    blank()

    opts = ["  [M] Grant them mercy.", "  [L] Leave — the encounter is not over."]
    if state.get_flag("symbiote_absorbed") and symbiote_info:
        opts.append("  [S] Try to reach them with the symbiote.")

    for opt in opts:
        typewrite(opt, color=C.DGRAY, speed='instant')
    blank()

    choice = get_input()
    cl = (choice or "").lower()

    if _m(cl, 'm', 'mercy', 'grant', 'yes', 'end', 'help'):
        blank()
        for line in mercy_text.strip().split('\n'):
            typewrite(f"  {line.strip()}", color=C.DGRAY, speed='slow')
        blank()
        state.flag(mercy_flag)
        state.shift_moral(+0.1)
        state.shock(8)
        return "mercy"

    if _m(cl, 's', 'symbiote', 'reach', 'connect') and state.get_flag("symbiote_absorbed") and symbiote_info:
        blank()
        typewrite("  You close your eyes.", color=C.DGRAY, speed='slow')
        typewrite("  You reach through the warmth in your arm.", color=C.DGREEN, speed='slow')
        blank()
        pause(duration=1.0)
        typewrite("  Ten seconds.", color=C.DGRAY, speed='instant')
        blank()
        result = countdown_input("hold the connection", timeout=10)
        if result is not None:
            blank()
            typewrite(f"  {subject_name} goes still.", color=C.DGRAY, speed='slow')
            blank()
            pause(duration=1.5)
            typewrite(f'  "{symbiote_info}"', color=C.WHITE, speed='slow')
            blank()
            pause(duration=1.5)
            typewrite("  Then the plant takes them back.", color=C.DGREEN, speed='crawl')
            blank()
            state.shock(5)
        return "symbiote"

    blank()
    typewrite("  You step back into the fight.", color=C.DGRAY, speed='slow')
    blank()
    return "leave"


def mercy_combat(state, enemy: Enemy, mercy_threshold: int, subject_name: str,
                 plea_line: str, info_line: str, mercy_text: str, mercy_flag: str,
                 combat_lines: list, symbiote_info: str = None,
                 weapon_bonus: int = 0, weapon_name: str = "") -> str:
    """
    Combat variant for Phase 2 subjects. Tracks hesitation, displays timed combat lines,
    applies mercy mechanic. Returns "win"|"mercy"|"flee"|"death".
    """
    blank()
    horror_flash(enemy.description)
    state.shock(enemy.horror)
    blank()
    pause(duration=1.2)

    hesitation     = 0
    mercy_available = True
    mercy_done     = False
    round_num      = 0

    while enemy.hp > 0 and state.hp > 0:
        round_num += 1
        player_defended  = False
        player_did_nothing = False

        separator()
        status_bar(state)
        typewrite(f"\n  {enemy.name}  [HP {enemy.hp}]", color=C.DRED, speed='instant')
        if weapon_name:
            typewrite(f"  Weapon: {weapon_name}", color=C.DGRAY, speed='instant')
        _show_injury_status(enemy)
        blank()

        for trigger_round, line in zip([2, 4, 6, 8, 10], combat_lines):
            if round_num == trigger_round:
                typewrite(f"  {line}", color=C.DGREEN, speed='slow')
                blank()
                break

        typewrite("  describe your action / use item / flee", color=C.DGRAY, speed='instant')

        choice = get_input()

        # Inventory check — free action, no enemy turn
        if _m(choice, 'inventory', 'inv', 'bag', 'pack', 'what do i have', 'what have i got'):
            show_inventory(state)
            continue

        _mc_weapon_use = _extract_item_name_from_choice(choice.lower(), state) in _WEAPON_ITEMS
        if (not _mc_weapon_use and
                _m(choice, 'use', 'item', 'heal', 'kit', 'first', 'aid', 'bandage',
                   'sedative', 'flashlight', 'inject')):
            _target = _extract_item_name_from_choice(choice.lower(), state)
            if _target:
                _use_combat_item(state, _target, enemy)
            elif not state.inventory:
                typewrite("  You have nothing.", color=C.DGRAY, speed='fast')
            else:
                typewrite("  Items: " + ", ".join(state.inventory.keys()), color=C.WHITE, speed='instant')
                name = get_input().lower().strip()
                _use_combat_item(state, name, enemy)

        elif (_m(choice, 'flee', 'run', 'escape', 'retreat', 'back', 'leave', 'go')
              and not bool(_BASIC_ATTACK_VERBS & set(choice.lower().split()))):
            if d20() >= enemy.flee_dc:
                blank()
                typewrite("  You run.", color=C.YELLOW, speed='normal')
                blank()
                return "flee"
            else:
                typewrite("  No way out.", color=C.DRED, speed='fast')

        else:
            words = set(choice.lower().split())
            is_attack = bool(_MERCY_ATTACK_WORDS & words)
            is_defend = any(
                re.search(r'\b' + re.escape(w) + r'\b', choice.lower())
                for w in _MERCY_DEFEND_WORDS
            )
            player_did_nothing = (
                not choice.strip() or
                (not is_attack and not is_defend and
                 not _m(choice, 'use', 'heal', 'flee', 'run') and
                 len(choice.split()) <= 1)
            )

            if is_defend and round_num <= 6:
                player_defended = True
                defend_lines = [
                    "  Your footing shifts.",
                    "  You pull back.",
                    "  You move.",
                ]
                typewrite(random.choice(defend_lines), color=C.DGRAY, speed='fast')

            if not is_attack and not is_defend:
                hesitation += 1
            elif is_attack:
                hesitation = 0

            if mercy_available and not mercy_done and hesitation >= mercy_threshold:
                enemy.attack = max(0, enemy.attack - 3)
                result = mercy_check(
                    subject_name, plea_line, info_line, state,
                    mercy_text, mercy_flag, symbiote_info
                )
                if result == "mercy":
                    return "mercy"
                elif result == "symbiote":
                    mercy_done = True
                    mercy_available = False
                else:
                    mercy_available = False

            if is_attack:
                phantom = _check_phantom_item(choice, state)
                if phantom:
                    _narrate_phantom(choice, phantom, enemy)
                else:
                    plant_bonus = 3 if (enemy.plant_weak and weapon_name in ("ceremonial sword", "fire axe")) else 0
                    _handle_attack(choice, enemy, weapon_bonus, weapon_name, plant_bonus, state)

                if round_num < 6 and hesitation == 0 and enemy.hp <= 0:
                    state.shift_moral(-0.15)
                    blank()
                    typewrite("  You didn't let them finish speaking.", color=C.DGRAY, speed='crawl')
                    blank()

        # Enemy turn
        if enemy.hp > 0 and state.hp > 0:
            attack_scale = 0.5 if (mercy_available is False and not mercy_done) else 1.0

            if player_defended:
                miss_lines = [
                    f"  {enemy.name}'s movement passes you.",
                    f"  The blow doesn't find you.",
                    f"  Nothing connects.",
                ]
                typewrite(random.choice(miss_lines), color=C.DGRAY, speed='fast')
            elif player_did_nothing and round_num <= 6:
                dmg_mult, _, hit_pool = _get_enemy_attack_modifiers(enemy)
                base = d6() + int(enemy.attack * attack_scale) // 4
                dmg = max(1, int(base * dmg_mult))
                state.damage(dmg)
                still_lines = [
                    "  You don't move. The blow finds you.",
                    "  You stand still. You pay for it.",
                    "  A moment of stillness. Then pain.",
                ]
                typewrite(random.choice(still_lines), color=C.DRED, speed='normal')
                typewrite(f"  −{dmg} HP.", color=C.RED, speed='fast')
                if enemy.horror > 0:
                    state.shock(2)
            else:
                dmg_mult, miss_dc_bonus, hit_pool = _get_enemy_attack_modifiers(enemy)
                if d20() >= 8 + miss_dc_bonus:
                    base = d6() + int(enemy.attack * attack_scale) // 4
                    dmg = max(1, int(base * dmg_mult))
                    state.damage(dmg)
                    if hit_pool:
                        typewrite(f"  {random.choice(hit_pool)}", color=C.DRED, speed='normal')
                    typewrite(f"  −{dmg} HP.", color=C.RED, speed='fast')
                    if enemy.horror > 0:
                        state.shock(2)
                else:
                    typewrite(f"  {_enemy_miss_text(enemy)}", color=C.DGRAY, speed='fast')

    if state.hp <= 0:
        return "death"

    blank()
    typewrite(f"  {enemy.death_text}", color=C.DGREEN, speed='slow')
    blank()
    return "win"


def symbiote_sequence(state) -> str:
    """
    Called after killing Marcus in the greenhouse exit corridor.
    A plant symbiote crawls from his wound and approaches the player's bandaged arm.
    Returns "absorbed", "crushed", or "fled" and sets the matching state flag.
    """
    blank()
    pause(duration=1.5)
    typewrite("  Then his arm moves.", speed='crawl', color=C.DRED)
    pause(duration=0.8)
    typewrite("  Not a death spasm.", speed='slow', color=C.DGRAY)
    typewrite("  Something purposeful.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.0)
    typewrite("  His hand jolts around as if stumbling to find an alarm clock.",
              speed='slow', color=C.DRED)
    pause(duration=0.8)
    typewrite("  The sound of tearing flesh.", speed='crawl', color=C.DRED)
    pause(duration=0.5)
    typewrite("  And then it ceases.", speed='crawl', color=C.DGRAY)
    blank()
    pause(duration=1.5)

    typewrite("  Something drops from the wound on his forearm.", speed='slow', color=C.DGREEN)
    typewrite("  The size of a thumb.", speed='slow', color=C.DGRAY)
    typewrite("  It lands. Steadies itself.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.5)

    typewrite("  It turns toward you.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Then toward your arm.", speed='slow', color=C.DRED)
    typewrite("  Your bandage.", speed='crawl', color=C.DRED)
    blank()
    pause(duration=2.0)

    separator()
    typewrite("  absorb    — reach out. let it come to you.", color=C.DGREEN, speed='instant')
    typewrite("  crush     — end it.", color=C.DRED, speed='instant')
    typewrite("  step back — see what it does.", color=C.DGRAY, speed='instant')
    separator()
    blank()
    typewrite("  You have 30 seconds.", color=C.DGRAY, speed='instant')
    blank()

    choice = countdown_input("your choice", timeout=30)
    cl = (choice or "").lower()

    if _m(cl, 'crush', 'kill', 'stomp', 'smash', 'squash', 'destroy', 'stop', 'hit', 'stamp'):
        blank()
        typewrite("  You bring your heel down.", speed='slow', color=C.DRED)
        blank()
        pause(duration=0.5)
        horror_flash("YOUR ARM EXPLODES IN PAIN.")
        blank()
        typewrite("  Not your heel. Your arm.", speed='slow', color=C.DRED)
        typewrite("  From elbow to fingertip. White and electric.", speed='crawl', color=C.DRED)
        typewrite("  The bandage smokes at the edges.", speed='slow', color=C.DRED)
        blank()
        pause(duration=1.5)
        typewrite("  The pain clears slowly.", speed='slow', color=C.DGRAY)
        typewrite("  And with it — understanding.", speed='slow', color=C.WHITE)
        blank()
        pause(duration=1.0)
        typewrite("  The network is connected. All of it.", speed='slow', color=C.DGRAY)
        typewrite("  If you destroy the source — the core beneath the greenhouse floor —",
                  speed='slow', color=C.DGREEN)
        typewrite("  the mycelium would retract. All at once.", speed='crawl', color=C.DGREEN)
        typewrite("  Like a body pulling back from heat.", speed='slow', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  There would be a window.", speed='crawl', color=C.WHITE)
        typewrite("  Not long. But a window.", speed='crawl', color=C.DGRAY)
        blank()
        state.damage(8)
        state.flag("symbiote_crushed")
        blank()
        pause()
        return "crushed"

    if _m(cl, 'absorb', 'take', 'hold', 'reach', 'accept', 'yes', 'arm', 'hand', 'allow'):
        blank()
        typewrite("  You hold out your arm.", speed='slow', color=C.DGREEN)
        typewrite("  The creature moves toward you.", speed='slow', color=C.DGREEN)
        blank()
        pause(duration=2.0)
        typewrite("  It reaches the bandage.", speed='crawl', color=C.DGREEN)
        typewrite("  Presses against it.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  The bandage falls away.", speed='slow', color=C.WHITE)
        blank()
        typewrite("  Your arm is clean underneath.", speed='slow', color=C.WHITE)
        typewrite("  No wound. No mark.", speed='slow', color=C.WHITE)
        typewrite("  Just warmth.", speed='crawl', color=C.DGREEN)
        blank()
        pause(duration=1.5)
        typewrite("  Something new at the edge of your thoughts.", speed='slow', color=C.DGREEN)
        typewrite("  A second rhythm. Not yours. Not quite the plant's either.",
                  speed='crawl', color=C.DGREEN)
        typewrite("  Something in between.", speed='crawl', color=C.DGRAY)
        blank()
        pause(duration=1.0)
        typewrite("  You understand what you've done.", speed='slow', color=C.DGRAY)
        typewrite("  You don't yet understand what you've received.", speed='crawl', color=C.DGRAY)
        blank()
        state.flag("symbiote_absorbed")
        state.flag("bandage_removed")
        blank()
        pause()
        return "absorbed"

    # Default / timeout: symbiote flees back to greenhouse
    blank()
    typewrite("  You step back.", speed='slow', color=C.DGRAY)
    blank()
    pause(duration=1.5)
    typewrite("  The creature pauses.", speed='crawl', color=C.DGREEN)
    typewrite("  Considers you.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=2.0)
    typewrite("  Then it moves.", speed='slow', color=C.DGREEN)
    typewrite("  Fast. Along the wall. Into the greenhouse.", speed='slow', color=C.DGREEN)
    typewrite("  The roots open to receive it and close again.", speed='crawl', color=C.DGREEN)
    blank()
    pause(duration=1.0)
    typewrite("  Your arm aches faintly where the bandage sits.", speed='slow', color=C.DGRAY)
    typewrite("  Like a missed connection.", speed='crawl', color=C.DGRAY)
    blank()
    state.flag("symbiote_fled")
    blank()
    pause()
    return "fled"


def _use_combat_item(state, name: str, enemy: Enemy):
    item = state.inventory.get(name)
    if item is None:
        for k in sorted(state.inventory, key=len, reverse=True):
            if re.search(r'\b' + re.escape(k) + r'\b', name):
                item = state.inventory[k]
                name = k
                break
    if item is None:
        typewrite("  You don't have that.", color=C.DGRAY, speed='fast')
        return

    if any(x in name for x in ('first aid', 'bandage', 'kit', 'medkit')):
        restored = random.randint(15, 30)
        state.heal(restored)
        state.use_item(name)
        typewrite(f"  You patch yourself up. +{restored} HP.", color=C.GREEN, speed='fast')

    elif 'sedative' in name or 'syringe' in name or 'injection' in name:
        if d20() >= 10:
            enemy.attack = max(0, enemy.attack - 5)
            state.use_item(name)
            typewrite("  The sedative connects. It slows.", color=C.GREEN, speed='fast')
        else:
            state.use_item(name)
            typewrite("  You miss the injection.", color=C.DGRAY, speed='fast')

    elif 'flashlight' in name:
        if enemy.injury_states.get('flashlight_used'):
            typewrite("  The flashlight sputters. Nothing happens.", color=C.DGRAY, speed='fast')
        else:
            enemy.injury_states['blinded'] = 2
            enemy.injury_states['flashlight_used'] = True
            typewrite("  You aim it directly at their face. The beam hits full-on.",
                      color=C.YELLOW, speed='fast')
            typewrite("  They recoil — hands up, eyes shut. Two turns blinded.",
                      color=C.YELLOW, speed='fast')

    elif 'axe' in name or 'sword' in name or 'bat' in name:
        typewrite("  Attack with it — describe what you do.", color=C.DGRAY, speed='fast')

    else:
        typewrite("  That won't help right now.", color=C.DGRAY, speed='fast')
