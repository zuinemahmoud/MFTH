"""Interface CLI MFTH Studio — affichage indépendant du moteur audio."""
from __future__ import annotations
import os
import shutil
import sys

class MFTHConsole:
    ORANGE = "38;5;208"
    CYAN = "38;5;45"
    GREEN = "38;5;82"
    RED = "38;5;196"
    MUTED = "38;5;245"
    WHITE = "1;37"

    def __init__(self, disabled=False):
        self.color = bool(
            not disabled
            and sys.stdout.isatty()
            and "NO_COLOR" not in os.environ
        )
        self.width = max(
            44, min(shutil.get_terminal_size((80, 24)).columns, 100)
        )

    def paint(self, code, value):
        return f"\033[{code}m{value}\033[0m" if self.color else str(value)

    def line(self, char="─", color=None):
        print(self.paint(color or self.CYAN, char * self.width), flush=True)

    def banner(self):
        self.line("═", self.ORANGE)
        print(self.paint(self.ORANGE, "                    MFTH STUDIO"), flush=True)
        print(self.paint(self.WHITE, "       MUSIC FROM THE HEART | Made in Morocco"), flush=True)
        print(self.paint(self.CYAN, "       AUDIO ENGINE • VERIFIED MASTER WORKFLOW"), flush=True)
        self.line("═", self.ORANGE)
        print("Sortie : FLAC 24-bit / 48 kHz / stéréo", flush=True)
        print("Mode : traitement local • originaux préservés", flush=True)
        self.line()

    def track(self, index, total, name):
        print()
        self.line("═", self.ORANGE)
        print(
            self.paint(self.CYAN, f"  MORCEAU {index}/{total}  ")
            + self.paint(self.ORANGE, name),
            flush=True
        )
        self.line("═", self.ORANGE)

    def stage(self, number, total, title, explanation=""):
        print(self.paint(self.CYAN, f"\n  [{number}/{total}] {title}"), flush=True)
        if explanation:
            print(self.paint(self.MUTED, f"      {explanation}"), flush=True)

    def info(self, title, values):
        print(self.paint(self.WHITE, f"\n  {title}"), flush=True)
        for key, value in values.items():
            print(f"      {key:<20} {value}", flush=True)

    def compare(self, source, master, loud):
        print(self.paint(self.WHITE, "\n  COMPARAISON SOURCE → MASTER"), flush=True)
        self.line()
        rows = (
            ("Codec", source.get("codec"), master.get("codec")),
            ("Fréquence", f'{source.get("sample_rate", 0)} Hz', f'{master.get("sample_rate", 0)} Hz'),
            ("Profondeur", f'{source.get("bits", 0)} bits', f'{master.get("bits", 0)} bits'),
            ("Canaux", source.get("channels"), master.get("channels")),
            ("Durée", f'{source.get("duration", 0):.2f} s', f'{master.get("duration", 0):.2f} s'),
        )
        print(f"      {'MESURE':<19} {'SOURCE':>16} {'MASTER':>16}", flush=True)
        self.line()
        for label, before, after in rows:
            print(f"      {label:<19} {str(before):>16} {str(after):>16}", flush=True)
        self.line()
        print(self.paint(self.WHITE, "  CONTRÔLE LOUDNESS FINAL"), flush=True)
        print(f"      Integrated LUFS      {loud['integrated_lufs']:.2f} LUFS  (cible { -13.0:.1f})", flush=True)
        print(f"      True Peak            {loud['true_peak_dbtp']:.2f} dBTP  (maximum -0.70)", flush=True)
        print(f"      Loudness Range       {loud['lra']:.2f} LU", flush=True)
        self.line()

    def success(self, path):
        print(self.paint(self.GREEN, "\n  ✓ MASTER VALIDÉ"), flush=True)
        print("      Fichier : " + self.paint(self.ORANGE, path.name), flush=True)
        print("      Chemin  : " + str(path), flush=True)

    def failure(self, name, reason):
        print(self.paint(self.RED, f"\n  ✗ ÉCHEC — {name}"), flush=True)
        print("      Motif : " + self.paint(self.RED, str(reason)), flush=True)

    def summary(self, total, success, failures):
        print()
        self.line("═", self.ORANGE)
        print(self.paint(self.ORANGE, "                 BILAN MFTH STUDIO"), flush=True)
        self.line("═", self.ORANGE)
        print(f"      Morceaux examinés : {total}", flush=True)
        print(self.paint(self.GREEN, f"      Masters validés  : {success}"), flush=True)
        color = self.GREEN if failures == 0 else self.RED
        print(self.paint(color, f"      Échecs QC        : {failures}"), flush=True)
        if failures:
            print(self.paint(self.RED, "      Lot incomplet : consulter le registre FAILED."), flush=True)
        else:
            print(self.paint(self.GREEN, "      Lot terminé et vérifié."), flush=True)
        self.line("═", self.ORANGE)
