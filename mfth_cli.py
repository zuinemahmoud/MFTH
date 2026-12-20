"""Interface CLI légère MFTH, indépendante du traitement audio."""
from __future__ import annotations
import os, shutil, sys

class MFTHConsole:
    def __init__(self, disabled=False):
        self.color = bool(not disabled and sys.stdout.isatty() and "NO_COLOR" not in os.environ)
        self.width = max(40, min(shutil.get_terminal_size((80, 24)).columns, 100))

    def paint(self, code, value):
        return f"\\033[{code}m{value}\\033[0m" if self.color else value

    def banner(self):
        line = "═" * self.width
        print(self.paint("36;1", line), flush=True)
        print(self.paint("1;37", "                 MFTH STUDIO"), flush=True)
        print(self.paint("36;1", "       MUSIC FROM THE HEART | Made in Morocco"), flush=True)
        print(self.paint("36;1", line), flush=True)
        print("MFTH Audio Engine — FLAC 24-bit / 48 kHz / stereo", flush=True)

    def track(self, index, total, name):
        print(self.paint("1;36", f"\\n[{index}/{total}] {name}"), flush=True)

    def failure(self, name, reason):
        print(self.paint("1;31", f"ÉCHEC — {name} : {reason}"), flush=True)
