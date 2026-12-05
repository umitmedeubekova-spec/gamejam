"""Synthesise the sound bed for the Last Station scene.

The project ships no audio, so the ambience, the music loop and the small
interaction sounds are generated here. Pure Python, no dependencies: output is
16 bit mono WAV, which the shell script next to this file encodes to Ogg.

Run:  python3 tools/make_audio.py && tools/make_audio.sh   (see README)
"""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audio")
random.seed(20261121)


def write(name, samples):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    peak = max(1e-9, max(abs(v) for v in samples))
    scale = min(1.0, 0.92 / peak)
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, v * scale)) * 32767)) for v in samples))
    print("wrote", path, len(samples) / RATE, "s")


def one_pole(samples, alpha):
    """Cheap low pass; alpha near 0 is heavy smoothing."""
    out = [0.0] * len(samples)
    state = 0.0
    for i, value in enumerate(samples):
        state += alpha * (value - state)
        out[i] = state
    return out


# --- ambience: rolling rumble, ventilation, rail joints -------------------

def ambience(seconds=24.0):
    count = int(seconds * RATE)
    loop_hz = 1.0 / seconds
    # Frequencies that are whole multiples of the loop rate keep their phase at
    # the seam, so the bed itself loops without a click.
    hum = [round(f / loop_hz) * loop_hz for f in (41.0, 62.0, 96.0, 128.0)]
    gains = [0.16, 0.07, 0.035, 0.015]
    bed = [0.0] * count
    for i in range(count):
        t = i / RATE
        slow = 0.85 + 0.15 * math.sin(2.0 * math.pi * t / seconds * 2.0)
        value = 0.0
        for f, g in zip(hum, gains):
            value += g * math.sin(2.0 * math.pi * f * t)
        bed[i] = value * slow

    air = [random.uniform(-1.0, 1.0) for _ in range(count)]
    air = one_pole(air, 0.16)
    air = one_pole(air, 0.16)
    for i in range(count):
        t = i / RATE
        wobble = 0.6 + 0.4 * math.sin(2.0 * math.pi * t / seconds * 3.0 + 1.1)
        bed[i] += air[i] * 0.5 * wobble

    # Rail joints: a dull thump roughly every 1.8 s, never near the seam.
    t = 1.2
    while t < seconds - 1.0:
        start = int(t * RATE)
        length = int(0.16 * RATE)
        for n in range(length):
            env = math.exp(-n / (0.05 * RATE))
            click = math.sin(2.0 * math.pi * 108.0 * n / RATE)
            thump = math.sin(2.0 * math.pi * 54.0 * n / RATE)
            index = start + n
            if index < count:
                bed[index] += (click * 0.5 + thump * 0.7) * env * 0.10
        t += 1.8 + random.uniform(-0.08, 0.08)

    # Crossfade a copy of the tail over the head so the loop point is soft.
    fade = int(1.2 * RATE)
    tail = bed[-fade:]
    for i in range(fade):
        w = i / fade
        bed[i] = bed[i] * w + tail[i] * (1.0 - w)
    return bed


# --- music: slow minor pad with a few distant bells -----------------------

CHORDS = [
    (110.00, 164.81, 220.00, 261.63),   # Am
    (87.31, 130.81, 174.61, 220.00),    # F
    (73.42, 146.83, 220.00, 293.66),    # Dm
    (82.41, 123.47, 164.81, 196.00),    # Em
]
BELLS = [(2.0, 440.00), (9.6, 329.63), (17.4, 523.25), (25.2, 392.00)]


def music(seconds=32.0):
    count = int(seconds * RATE)
    out = [0.0] * count
    chord_len = seconds / len(CHORDS)
    for index, chord in enumerate(CHORDS):
        start = index * chord_len
        for voice, freq in enumerate(chord):
            # Slight detune per voice keeps the pad from sounding like a test tone.
            detune = 1.0 + 0.0016 * (voice - 1.5)
            phase = random.uniform(0.0, math.tau)
            for i in range(int(start * RATE), min(count, int((start + chord_len) * RATE))):
                t = (i / RATE) - start
                # Long swell, long tail, nothing that clicks at the edges.
                env = min(1.0, t / 2.6) * min(1.0, (chord_len - t) / 3.2)
                env = max(0.0, env)
                vibrato = 1.0 + 0.0015 * math.sin(math.tau * 0.23 * (i / RATE + phase))
                f = freq * detune * vibrato
                sample = math.sin(math.tau * f * (i / RATE) + phase)
                sample += 0.28 * math.sin(math.tau * f * 2.0 * (i / RATE) + phase * 0.7)
                sample += 0.10 * math.sin(math.tau * f * 3.0 * (i / RATE) + phase * 1.3)
                out[i] += sample * env * 0.055

    # Air under the pad: very quiet filtered noise so the silence has a floor.
    air = one_pole([random.uniform(-1.0, 1.0) for _ in range(count)], 0.05)
    for i in range(count):
        out[i] += air[i] * 0.06

    for when, freq in BELLS:
        start = int(when * RATE)
        for n in range(int(4.5 * RATE)):
            index = start + n
            if index >= count:
                break
            env = math.exp(-n / (1.5 * RATE))
            t = n / RATE
            out[index] += (math.sin(math.tau * freq * t)
                           + 0.35 * math.sin(math.tau * freq * 2.01 * t)) * env * 0.05
    return out


# --- interaction sounds ---------------------------------------------------

def step():
    length = int(0.17 * RATE)
    noise = [random.uniform(-1.0, 1.0) for _ in range(length)]
    noise = one_pole(noise, 0.12)
    out = []
    for n in range(length):
        env = math.exp(-n / (0.035 * RATE))
        out.append((noise[n] * 0.8 + math.sin(math.tau * 88.0 * n / RATE) * 0.9) * env)
    return out


def cloth():
    length = int(0.55 * RATE)
    noise = [random.uniform(-1.0, 1.0) for _ in range(length)]
    smooth = one_pole(noise, 0.35)
    out = []
    for n in range(length):
        t = n / RATE
        grain = smooth[n] * (0.5 + 0.5 * math.sin(math.tau * 24.0 * t))
        env = min(1.0, t / 0.12) * math.exp(-max(0.0, t - 0.12) / 0.16)
        creak = math.sin(math.tau * (150.0 - 40.0 * t) * t) * 0.25 * math.exp(-t / 0.18)
        out.append((grain * 0.9 + creak) * env)
    return out


write("ambience", ambience())
write("music", music())
write("step", step())
write("cloth", cloth())
