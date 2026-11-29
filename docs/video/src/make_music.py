"""Generate a quiet, original ambient bed (no samples, no third-party music).

Four warm 7th chords, 6 s each, slow attack and release, gentle detune and a
soft high arpeggio. Output: 48 kHz stereo WAV, then AAC via ffmpeg.
"""
import os, subprocess, wave
import numpy as np

SR, DUR = 48000, 186.0
t = np.arange(int(SR * DUR)) / SR
CHORDS = [  # Hz
    [130.81, 164.81, 196.00, 246.94],  # Cmaj7
    [110.00, 130.81, 164.81, 196.00],  # Am7
    [87.31, 110.00, 130.81, 164.81],   # Fmaj7
    [98.00, 123.47, 146.83, 164.81],   # G6
]
SEG = 6.0
left = np.zeros_like(t)
right = np.zeros_like(t)
n_seg = int(np.ceil(DUR / SEG))
for k in range(n_seg):
    chord = CHORDS[k % 4]
    a = k * SEG
    # envelope: 1.8 s attack, sustain, 2.4 s release overlapping the next chord
    env = np.clip((t - a) / 1.8, 0, 1) * np.clip((a + SEG + 1.6 - t) / 2.4, 0, 1)
    if not env.any():
        continue
    for i, f in enumerate(chord):
        det = 0.0015 * (i + 1)
        tone = (np.sin(2 * np.pi * f * (1 - det) * t) + np.sin(2 * np.pi * f * (1 + det) * t)) * 0.5
        tone += 0.18 * np.sin(2 * np.pi * 2 * f * t)
        pan = 0.35 + 0.3 * (i / 3)
        left += tone * env * (1 - pan) * 0.22
        right += tone * env * pan * 0.22
    # soft arpeggio, one note every 0.75 s, two octaves up
    for j in range(8):
        on = a + j * 0.75
        note = chord[j % 4] * 4
        e = np.where(t >= on, np.exp(-(t - on) * 3.2), 0) * (t < on + 1.6)
        bell = np.sin(2 * np.pi * note * t) * e * 0.05
        left += bell * (0.6 if j % 2 else 0.4)
        right += bell * (0.4 if j % 2 else 0.6)

# global fade in/out and a gentle low-pass
fade = np.clip(t / 2.5, 0, 1) * np.clip((DUR - t) / 4.0, 0, 1)
def lowpass(x, cutoff=2400.0):
    rc = 1.0 / (2 * np.pi * cutoff); alpha = (1 / SR) / (rc + 1 / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(0, len(x), SR):  # vectorised per-second blocks via cumulative filter
        block = x[i:i + SR]
        out = np.empty_like(block)
        for n in range(len(block)):
            acc += alpha * (block[n] - acc); out[n] = acc
        y[i:i + SR] = out
    return y
st = np.stack([lowpass(left * fade), lowpass(right * fade)], axis=1)
st /= np.max(np.abs(st)) + 1e-9
st *= 0.5
here = os.path.dirname(os.path.abspath(__file__))
wav = os.path.join(here, "..", "music", "naap_ambient_bed.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
m4a = wav.replace(".wav", ".m4a")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "aac", "-b:a", "160k", m4a], check=True)
os.remove(wav)
print("wrote", m4a)
