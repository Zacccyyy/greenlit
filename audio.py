"""
GREENLIT Audio System
Handles ambient loops, one-shot SFX, ending music, heartbeat layer.
All methods fail silently if pygame is unavailable.
"""

import os
import time
import threading

BASE_DIR     = os.path.dirname(__file__)
AMBIENT_DIR  = os.path.join(BASE_DIR, "ambient")
SFX_DIR      = os.path.join(BASE_DIR, "sfx")
ENDINGS_DIR  = os.path.join(BASE_DIR, "endings")

# Volume constants
VOL_AMBIENT      = 0.30   # Scene loops — sits behind text, never dominant
VOL_SFX          = 0.80   # One-shot effects
VOL_ENDING       = 0.55   # Ending music — present but not overwhelming
VOL_HEARTBEAT_LO = 0.15   # Heartbeat at sanity 30
VOL_HEARTBEAT_HI = 0.55   # Heartbeat at sanity 10 or below
VOL_TRANSMISSION = 0.60   # Radio static under phone fragments

# Channel assignments (pygame.mixer channels)
CH_AMBIENT      = 0   # Not used directly — music stream handles ambient
CH_SFX          = 1   # One-shot impacts, stings
CH_HEARTBEAT    = 2   # Looping heartbeat layer
CH_TRANSMISSION = 3   # Radio static during phone fragments


class AudioManager:
    def __init__(self):
        self.enabled        = False
        self.current_scene  = None
        self._heartbeat_vol = 0.0

        try:
            import pygame
            self._pygame = pygame
            pygame.mixer.pre_init(44100, -16, 2, 1024)
            pygame.mixer.init()
            pygame.mixer.set_num_channels(8)
            self.enabled = True
        except Exception:
            self._pygame = None

    # ─── INTERNAL HELPERS ────────────────────────────────────────────────

    def _path(self, folder: str, filename: str):
        stem = filename.rsplit(".", 1)[0] if "." in filename else filename
        for candidate in [filename,
                          stem + ".wav", stem + ".mp3", stem + ".flac",
                          stem + ".ogg"]:
            p = os.path.join(folder, candidate)
            if os.path.exists(p):
                return p
        return None

    def _load_sound(self, folder: str, filename: str):
        p = self._path(folder, filename)
        if p is None:
            return None
        try:
            return self._pygame.mixer.Sound(p)
        except Exception:
            return None

    # ─── AMBIENT (scene loops) ────────────────────────────────────────────

    def play_ambient(self, scene_name: str, fade_ms: int = 2500):
        if not self.enabled:
            return
        if self.current_scene == scene_name:
            return

        path = self._path(AMBIENT_DIR, f"{scene_name}.mp3") or \
               self._path(AMBIENT_DIR, f"{scene_name}.wav")
        if path is None:
            return

        try:
            self._pygame.mixer.music.fadeout(fade_ms)
            time.sleep(min(fade_ms / 1000, 1.0))
            self._pygame.mixer.music.load(path)
            self._pygame.mixer.music.set_volume(VOL_AMBIENT)
            self._pygame.mixer.music.play(loops=-1, fade_ms=fade_ms)
            self.current_scene = scene_name
        except Exception:
            pass

    def stop_sfx(self):
        """Stop the main SFX channel immediately — cuts any lingering one-shot audio."""
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(CH_SFX).stop()
        except Exception:
            pass

    def stop_ambient(self, fade_ms: int = 1500):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.music.fadeout(fade_ms)
            self.current_scene = None
        except Exception:
            pass

    # ─── SFX (one-shot) ──────────────────────────────────────────────────

    def play_sfx(self, filename: str, volume: float = VOL_SFX,
                 channel: int = CH_SFX, blocking: bool = False):
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, filename)
        if sound is None:
            return
        try:
            sound.set_volume(volume)
            ch = self._pygame.mixer.Channel(channel)
            ch.play(sound)
            if blocking:
                while ch.get_busy():
                    time.sleep(0.05)
        except Exception:
            pass

    def play_jumpscare(self):
        self.play_sfx("jumpscare_marcus.wav", volume=1.0,
                      channel=CH_SFX, blocking=False)
        time.sleep(0.5)

    def play_impact(self, volume: float = VOL_SFX):
        self.play_sfx("impact.wav", volume=volume, channel=CH_SFX)

    def play_plant_speaks(self):
        self.play_sfx("plant_speaks.mp3", volume=0.65, channel=CH_SFX)

    def play_memory_flash(self):
        self.play_sfx("memory_flash.mp3", volume=0.55, channel=CH_SFX)

    def play_desktop_chime(self):
        self.play_sfx("desktop_chime.wav", volume=0.70, channel=CH_SFX)
        if self.enabled:
            def _cut():
                time.sleep(15)
                try:
                    self._pygame.mixer.Channel(CH_SFX).stop()
                except Exception:
                    pass
            threading.Thread(target=_cut, daemon=True).start()

    def play_root_movement(self, volume: float = 0.50):
        self.play_sfx("root_movement.wav", volume=volume, channel=CH_SFX)

    def play_scream(self, volume: float = 0.85):
        self.play_sfx("scream.mp3", volume=volume, channel=CH_SFX)

    def play_scream_group(self, volume: float = 0.90):
        self.play_sfx("scream_group.aiff", volume=volume, channel=CH_SFX)

    def play_terminal_startup(self):
        """Fires when TITLE art appears. Plays once, non-blocking."""
        self.play_sfx("terminal_startup.wav", volume=0.60, channel=5)

    def play_terminal_blip(self):
        """One short blip per normal BOOT_LINE. Very quiet."""
        self.play_sfx("terminal_blip.wav", volume=0.25, channel=5)

    def play_system_alert(self):
        """Single alert pulse for BREACHED and WARNING lines."""
        self.play_sfx("system_alert.wav", volume=0.55, channel=5)

    def play_iteration_sound(self):
        """Reload meta line — organic sound underneath the digital."""
        self.play_sfx("plant_speaks.mp3", volume=0.18, channel=5)

    def play_lights_flicker_start(self):
        """Start ambient light flicker loop — plays quietly under awakening scene."""
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, "lights_flicker_loop.wav")
        if sound:
            try:
                sound.set_volume(0.25)
                self._pygame.mixer.Channel(4).play(sound, loops=-1)
            except Exception:
                pass

    def play_lights_power_down(self):
        """Dramatic lights-cut event — stops flicker loop, plays power-down once."""
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(4).stop()
        except Exception:
            pass
        self.play_sfx("lights_power_down.wav", volume=0.80, channel=5, blocking=False)
        time.sleep(0.5)

    def stop_lights_flicker(self):
        """Stop the ambient flicker loop — call when leaving awakening room."""
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(4).stop()
        except Exception:
            pass

    def play_phone_vibrate(self):
        """Cracked phone receiving a transmission — fires before text appears."""
        self.play_sfx("phone_vibrate.wav", volume=0.75, channel=5)

    def play_footsteps_approach(self, volume: float = 0.55):
        """Marcus approaching — slow, concrete. Loops until stopped."""
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, "footsteps_approach.wav")
        if sound:
            try:
                sound.set_volume(volume)
                self._pygame.mixer.Channel(6).play(sound, loops=-1)
            except Exception:
                pass

    def play_footsteps_corridor(self, volume: float = 0.20):
        """Distant movement in corridor — very low volume, one-shot."""
        self.play_sfx("footsteps_corridor.wav", volume=volume, channel=6)

    def play_distant_movement(self, volume: float = 0.45):
        """Ambiguous movement sound — someone or something nearby, unseen."""
        self.play_sfx("distant_movement.wav", volume=volume, channel=5)

    def play_footsteps_run(self):
        """Chase sequence running — loops during the three countdown prompts."""
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, "footsteps_run.wav")
        if sound:
            try:
                sound.set_volume(0.65)
                self._pygame.mixer.Channel(6).play(sound, loops=-1)
            except Exception:
                pass

    def stop_footsteps(self):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(6).stop()
        except Exception:
            pass

    def play_distant_bang(self):
        """Single muffled distant bang — awakening room T+40s."""
        self.play_sfx("distant_bang.wav", volume=0.70, channel=5)

    def play_door_creak(self):
        """Door opening slowly — Jin's door, awakening exit."""
        self.play_sfx("door_creak.wav", volume=0.65, channel=5)

    def play_door_slam(self):
        """Heavy door slamming shut — greenhouse chase end, break room flee."""
        self.play_sfx("door_slam.wav", volume=0.90, channel=5, blocking=False)

    def play_door_knock(self):
        """Soft knock — player knocking on Jin's door."""
        self.play_sfx("door_knock.wav", volume=0.50, channel=5)

    def start_organic_breathing(self, volume: float = 0.18):
        """Plant stalk / Moran breathing — very quiet loop under greenhouse scenes."""
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, "organic_breathing.wav")
        if sound:
            try:
                sound.set_volume(volume)
                self._pygame.mixer.Channel(7).play(sound, loops=-1)
            except Exception:
                pass

    def stop_organic_breathing(self):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(7).stop()
        except Exception:
            pass

    # ─── TRANSMISSION (phone fragments) ──────────────────────────────────

    def start_transmission_static(self):
        if not self.enabled:
            return
        sound = self._load_sound(SFX_DIR, "transmission_static.wav")
        if sound is None:
            return
        try:
            sound.set_volume(VOL_TRANSMISSION)
            self._pygame.mixer.Channel(CH_TRANSMISSION).play(sound, loops=-1)
        except Exception:
            pass

    def play_transmission_cutoff(self):
        self.play_sfx("transmission_cutoff.wav", volume=0.75,
                      channel=CH_TRANSMISSION)

    def play_fragment_5(self):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(CH_TRANSMISSION).stop()
        except Exception:
            pass
        self.play_sfx("fragment_5.wav", volume=0.80,
                      channel=CH_TRANSMISSION, blocking=True)

    def stop_transmission(self):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(CH_TRANSMISSION).stop()
        except Exception:
            pass

    # ─── HEARTBEAT (low sanity layer) ────────────────────────────────────

    def update_heartbeat(self, sanity: int):
        if not self.enabled:
            return
        if sanity >= 30:
            self.stop_heartbeat()
            return

        ratio = 1.0 - (sanity / 30.0)
        vol = VOL_HEARTBEAT_LO + ratio * (VOL_HEARTBEAT_HI - VOL_HEARTBEAT_LO)
        self._heartbeat_vol = vol

        ch = self._pygame.mixer.Channel(CH_HEARTBEAT)
        if not ch.get_busy():
            sound = self._load_sound(SFX_DIR, "heartbeat.wav")
            if sound:
                try:
                    sound.set_volume(vol)
                    ch.play(sound, loops=-1)
                except Exception:
                    pass
        else:
            try:
                ch.set_volume(vol)
            except Exception:
                pass

    def stop_heartbeat(self):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.Channel(CH_HEARTBEAT).stop()
            self._heartbeat_vol = 0.0
        except Exception:
            pass

    # ─── ENDINGS ─────────────────────────────────────────────────────────

    def play_ending(self, ending_name: str, fade_in_ms: int = 3000):
        if not self.enabled:
            return
        filename = f"ending_{ending_name}.mp3"
        path = self._path(ENDINGS_DIR, filename)
        if path is None:
            return
        try:
            self.stop_heartbeat()
            self._pygame.mixer.music.fadeout(1500)
            time.sleep(1.0)
            self._pygame.mixer.music.load(path)
            self._pygame.mixer.music.set_volume(VOL_ENDING)
            self._pygame.mixer.music.play(loops=0, fade_ms=fade_in_ms)
        except Exception:
            pass

    # ─── GLOBAL ──────────────────────────────────────────────────────────

    def stop_all(self, fade_ms: int = 1000):
        if not self.enabled:
            return
        try:
            self._pygame.mixer.music.fadeout(fade_ms)
            self._pygame.mixer.stop()
            self.current_scene = None
            self._heartbeat_vol = 0.0
        except Exception:
            pass

    def quit(self):
        self.stop_all(fade_ms=500)
        try:
            self._pygame.mixer.quit()
        except Exception:
            pass


# Global singleton — imported by all scene files
audio = AudioManager()
