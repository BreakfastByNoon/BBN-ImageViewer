"""
ZoomController: tracks the user's manual zoom multiplier on top of
whatever 'fit to window' base scale is currently in effect. Knows
nothing about GTK widgets - pure bookkeeping, easy to unit test on its own.
"""

from .constants import ZOOM_STEP, ZOOM_MIN, ZOOM_MAX


class ZoomController:

    def __init__(self):
        self.manual_level = 1.0
        self.fit_mode = True  # True until the user manually zooms

    def zoom_in(self):
        self.fit_mode = False
        self.manual_level = min(self.manual_level * ZOOM_STEP, ZOOM_MAX)

    def zoom_out(self):
        self.fit_mode = False
        self.manual_level = max(self.manual_level / ZOOM_STEP, ZOOM_MIN)

    def set_level(self, level):
        self.fit_mode = False
        self.manual_level = max(ZOOM_MIN, min(level, ZOOM_MAX))

    def reset_to_fit(self):
        self.fit_mode = True
        self.manual_level = 1.0
