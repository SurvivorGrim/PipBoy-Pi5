#!/usr/bin/python3
"""Pip-Boy 3000 Mk IV - start here: python3 main.py"""

import os
import time

# Centre the window on a desktop (must be set before pygame starts)
os.environ["SDL_VIDEO_WINDOW_POS"] = "center"
os.environ["SDL_VIDEO_CENTERED"] = "1"

import pygame
import settings


def setup_pi_controls():
    """On the Pi, the rotary encoder and the five knob positions are read with gpiozero and turned into the
    same key presses the keyboard gives (posted straight into pygame, so no virtual keyboard, uinput or sudo
    is needed). The game itself only ever sees keys.
    Pins (BCM): encoder A=12, B=16, click=20 (hold 3 s = shut down); knob F1-F5 = 5, 6, 13, 19, 26."""
    from gpiozero import RotaryEncoder, Button

    def press(key):
        try:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
        except pygame.error:
            pass                    # pygame not started yet: ignore controls touched during start-up

    last = {"rotary": 0.0, "button": 0.0, "knob": 0.0}

    def debounced(name, seconds):
        """True if enough time has passed since this control last fired."""
        now = time.time()
        if now - last[name] < seconds:
            return False
        last[name] = now
        return True

    # Rotary encoder: turning it scrolls the list / zooms the map (up/down arrow keys)
    encoder = RotaryEncoder(a=12, b=16)

    def on_rotate():
        if debounced("rotary", 0.1):
            if encoder.steps > 0:
                press(pygame.K_UP)
            elif encoder.steps < 0:
                press(pygame.K_DOWN)
        encoder.steps = 0
    encoder.when_rotated = on_rotate

    # Encoder button: a click steps to the next sub-menu (keys 1, 2, 3...) and wraps around; holding it for
    # 3 seconds starts the safe-shutdown countdown (F10). The click acts on release, so a hold isn't also a click.
    encoder_button = Button(20, hold_time=3)
    held = {"now": False}

    def on_hold():
        held["now"] = True
        press(pygame.K_F10)

    def on_release():
        if held["now"]:
            held["now"] = False
            return
        if debounced("button", 0.5):
            settings.currentmenu += 1
            if settings.currentmenu > settings.submenucount:
                settings.currentmenu = 1
            press(pygame.K_1 + settings.currentmenu - 1)
    encoder_button.when_held = on_hold
    encoder_button.when_released = on_release

    # Knob positions: one per top tab (F1 STAT ... F5 RADIO)
    knob_keys = {5: pygame.K_F1, 6: pygame.K_F2, 13: pygame.K_F3, 19: pygame.K_F4, 26: pygame.K_F5}
    knob_buttons = []
    for pin, key in knob_keys.items():
        button = Button(pin)
        button.when_pressed = lambda key=key: debounced("knob", 0.1) and press(key)
        knob_buttons.append(button)

    # Keep references alive: gpiozero stops calling back once these objects are garbage-collected
    return encoder, encoder_button, knob_buttons


# Hardware controls only exist on the Pi; a desktop uses the keyboard directly
pi_controls = None
if settings.PI:
    try:
        pi_controls = setup_pi_controls()
    except Exception as err:
        print("Pi controls unavailable (%s) - using the keyboard only" % err)

# Sound: ask for low-latency audio before pygame starts the mixer
pygame.mixer.pre_init(44100, -16, 2, 512)
settings.SOUND_ENABLED = True

from pypboy.core import Pypboy

if __name__ == "__main__":
    boy = Pypboy('Pip-Boy 3000 MK IV', settings.WIDTH, settings.HEIGHT)
    boy.run()
    # run() returns when the window is closed or the process is told to stop (e.g. SIGTERM at shutdown)
    pygame.quit()
