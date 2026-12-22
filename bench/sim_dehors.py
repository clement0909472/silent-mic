# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Micro place dehors, contre la sortie de l'event : niveau recu et dictee simulee.

    python bench/sim_dehors.py <prise a l'air libre, WAV 16 kHz mono>
    python bench/sim_dehors.py --selfcheck

La sortie rayonne le debit que laisse passer l'event (acoustics/tmm.py), en demi-espace contre la coque :
p(r) = p(1 m, bouche nue) x 2 x |H| / r. Le bureau fait 40 dB(A), la liaison est le codec mains libres.

shortcut: ni souffle sur la grille, ni son des parois, ni voix voisines ; a recaler sur la premiere prise reelle.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "acoustics"))
import tmm  # noqa: E402
from analyze import laeq  # noqa: E402
from sim_saturation import msbc, transcribe  # noqa: E402


def total(bands):
    return 10 * np.log10(np.sum(10 ** (bands / 10)))


def near_field(il, distance_m):
    """Niveaux par bande a distance_m de la sortie, pour une perte par insertion il (dB)."""
    return tmm.SPEECH_1M + 20 * np.log10(2 / distance_m) - il


def selfcheck():
    assert np.allclose(near_field(0.0, 2.0), tmm.SPEECH_1M)  # sans perte, demi-espace : 2 m valent 1 m d'air libre
    assert np.allclose(near_field(0.0, 0.01) - near_field(0.0, 0.02), 20 * np.log10(2))
    print("selfcheck ok")


def main(take):
    x, sr = sf.read(take)
    f, fine = np.linspace(0, sr / 2, 513), np.geomspace(89, 8980, 4000)
    pink = signal.lfilter([0.05, -0.0476, -0.0088, 0.0022], [1, -2.4949, 2.0172, -0.5222], np.random.default_rng(0).standard_normal(len(x)))
    designs = [d for d in json.loads((ROOT / "acoustics/params.json").read_text())["designs"] if d["name"].startswith("v3-galet")]
    with tempfile.TemporaryDirectory() as tmp:
        for d in designs:
            res = tmm.solve(d, fine)
            il = -10 * np.log10(tmm.band_average(fine, res["parts"]["event"]))
            inside = total(tmm.SPEECH_1M + 10 * np.log10(tmm.band_average(fine, res["mic_gain"] ** 2)))
            print("%s, voix normale : dedans %.0f dB SPL ; dehors %s" % (d["name"], inside, ", ".join(
                "%.0f a %d cm" % (total(near_field(il, cm / 100)), cm) for cm in (1, 2, 5))))
            h = np.sqrt(tmm.solve(d, np.maximum(f, 60))["parts"]["event"])
            y = signal.fftconvolve(x, signal.firwin2(513, f / (sr / 2), h), "same")
            level = total(near_field(il, 0.02) + tmm.A_WEIGHT)
            for name, drop in (("normale", 0), ("-12 dB", 12), ("-20 dB", 20)):
                noisy = y + pink * 10 ** ((laeq(y, sr) - (level - drop - 40) - laeq(pink, sr)) / 20)
                z, _ = msbc(noisy / np.abs(noisy).max() * 0.5, sr, Path(tmp))
                print("   a 2 cm, voix %-8s %s" % (name, transcribe(z, sr, Path(tmp))))


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main(sys.argv[1])
