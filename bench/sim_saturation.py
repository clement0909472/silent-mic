# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Reverberation ou saturation ? Deux controles sur les prises du 21 dec. 2026.

    python bench/sim_saturation.py <dossier des WAV 16 kHz mono>
    python bench/sim_saturation.py --selfcheck

1. Extinction : vitesse a laquelle les sons s'eteignent entre 1 et 4 kHz, dans l'appareil et a l'air libre.
   Une reverberation genante allongerait l'extinction (60 dB en plus de 100 ms).
2. Panne rejouee sans aucun echo : la prise a l'air libre, a laquelle on ajoute seulement la surpression des
   graves d'une petite cavite fermee (pente de 12 dB par octave sous F0) puis le plafond du micro. Meme chaine
   avec un attenuateur devant le micro (plat, ou passe-haut du premier ordre).

shortcut: plafond modelise par un ecretage dur symetrique et gain du micro suppose fixe, a recaler sur une
prise faite avec la capsule d'essai.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from analyze import MODEL, WHISPER

F0, FH, QH, FLAT_DB, CEIL = 480.0, 55.0, 1.5, 4.5, 0.75  # cavite : recale sur les bandes 200-1600 Hz mesurees
BANDS = [(50, 100), (100, 200), (200, 400), (400, 800), (800, 1600), (1600, 3200), (3200, 6400)]


def decay_ms(x, sr, band=(1000, 4000), win=0.012):
    """Temps equivalent pour perdre 60 dB, lu sur les extinctions les plus rapides (5e centile des pentes).
    Juste de 30 a 100 ms environ (lissage de 4 ms, fenetre de 12 ms) ; au-dela, il plafonne vers 120 ms :
    lire alors « plus de 100 ms »."""
    y = signal.sosfiltfilt(signal.butter(4, band, "band", fs=sr, output="sos"), x)
    env = np.abs(signal.hilbert(y)) ** 2
    k = int(0.004 * sr)
    db = 10 * np.log10(np.convolve(env, np.ones(k) / k, "same") + 1e-12)
    n = int(win * sr)
    t = np.arange(n) / sr
    t = t - t.mean()
    idx = np.arange(0, len(db) - n, n // 4)
    seg = db[idx[:, None] + np.arange(n)]
    slope = (seg * t).sum(1) / (t ** 2).sum()  # dB/s
    loud = seg[:, 0] > np.percentile(db, 95) - 15  # extinctions parties d'un son fort
    return 60000.0 / -np.percentile(slope[loud], 5)


def cavity(x, sr, f0=F0):
    """Pression dans une petite cavite fermee, rapportee a la meme bouche a l'air libre : +12 dB/octave sous f0,
    borne sous la resonance de l'event (FH)."""
    w0, wh = 2 * np.pi * f0, 2 * np.pi * FH
    b, a = signal.bilinear([1, w0 / 0.7, w0 ** 2], [1, wh / QH, wh ** 2], sr)
    return signal.lfilter(b, a, x) * 10 ** (FLAT_DB / 20)


def highpass1(x, sr, fc):
    return signal.lfilter(*signal.butter(1, fc, "high", fs=sr), x)


def simple_filter(x, sr):
    """Correction logicielle d'essai du 21 dec. : coupe-bas 300 Hz d'ordre 4."""
    return signal.sosfilt(signal.butter(4, 300, "high", fs=sr, output="sos"), x)


def mic(x):
    return np.clip(x, -CEIL, CEIL)


def msbc(x, sr, tmp):
    """Aller-retour par le codec de la liaison mains libres (mSBC, 16 kHz)."""
    a, b, c = tmp / "a.wav", tmp / "b.sbc", tmp / "c.wav"
    sf.write(a, x, sr, subtype="PCM_16")
    for cmd in (["-i", a, "-c:a", "sbc", "-msbc", "true", "-f", "sbc", b], ["-f", "sbc", "-i", b, c]):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, cmd)], capture_output=True, text=True)
        if r.returncode:
            return x, False
    return sf.read(c)[0][: len(x)], True


def transcribe(x, sr, tmp):
    y = x / (np.percentile(np.abs(x), 99.9) + 1e-12) * 0.5
    sf.write(tmp / "t.wav", np.clip(y, -1, 1), sr, subtype="PCM_16")
    r = subprocess.run([WHISPER, "-m", str(MODEL), "-l", "fr", "-nt", "-np", "-f", str(tmp / "t.wav")], capture_output=True, text=True)
    return " ".join(r.stdout.split())


def band_db(x, sr):
    fq, p = signal.welch(x, sr, nperseg=1024)
    return [10 * np.log10(p[(fq >= a) & (fq < b)].sum() * (fq[1] - fq[0]) + 1e-20) for a, b in BANDS]


def selfcheck():
    sr, rng = 16000, np.random.default_rng(0)
    for rt in (0.05, 0.1, 0.4):
        t = np.arange(int(sr * 0.5)) / sr
        burst = rng.standard_normal(len(t)) * 10 ** (-3 * t / rt)
        x = np.tile(np.concatenate([rng.standard_normal(sr // 10), burst]), 6)
        got = decay_ms(x, sr) / 1000
        assert (0.5 * rt < got < 1.6 * rt) if rt <= 0.1 else got > 0.1, (rt, got)
    tone = np.sin(2 * np.pi * 90 * np.arange(sr) / sr)
    g = 20 * np.log10(np.std(cavity(tone, sr)[sr // 2:]) / np.std(tone))
    assert 30 < g < 42, g  # surpression a 90 Hz : une trentaine de dB
    print("selfcheck ok")


def main(folder: Path):
    load = lambda n: sf.read(folder / n)
    out, sr = load("Voix_normal_hors_silent_mic.wav")
    print("1. Extinction entre 1 et 4 kHz (temps equivalent pour perdre 60 dB) :")
    for n in ("Voix_normal_hors_silent_mic", "chuchotement", "Voix_normal", "Voix_forte"):
        print("   %-30s %4.0f ms" % (n, decay_ms(load(n + ".wav")[0], sr)))
    real = load("Voix_normal.wav")[0]
    cav = cavity(out, sr)
    print("2. Niveau par bande (dBFS) : " + " | ".join("%d-%d" % b for b in BANDS))
    for name, x in (("air libre", out), ("dans l'appareil, mesure", real), ("air libre + cavite + plafond", mic(cav)), ("air libre + cavite, sans plafond", cav)):
        print("   %-34s " % name + " ".join("%6.1f" % v for v in band_db(x, sr)))
    print("   cretes sans plafond : %.1f fois le plafond du micro (%.0f dB de trop)" % (np.percentile(np.abs(cav), 99.9) / CEIL, 20 * np.log10(np.percentile(np.abs(cav), 99.9) / CEIL)))
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        cases = [("air libre, telle quelle", out),
                 ("cavite + plafond (panne rejouee, sans echo)", mic(cav)),
                 ("cavite, attenuateur plat -20 dB, plafond", mic(cav * 0.1)),
                 ("cavite, attenuateur plat -30 dB, plafond", mic(cav * 10 ** -1.5)),
                 ("cavite, passe-haut 500 Hz devant le micro, plafond", mic(highpass1(cav, sr, 500))),
                 ("cavite, passe-haut 1 kHz devant le micro, plafond", mic(highpass1(cav, sr, 1000)))]
        print("3. Dictee (Whisper), apres le codec mains libres :")
        for name, x in cases:
            y, ok = msbc(x, sr, tmp)
            print("   %s%s\n      brut   : %s\n      filtre : %s" % (name, "" if ok else " (codec indisponible)", transcribe(y, sr, tmp), transcribe(simple_filter(y, sr), sr, tmp)))


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main(Path(sys.argv[1]))
