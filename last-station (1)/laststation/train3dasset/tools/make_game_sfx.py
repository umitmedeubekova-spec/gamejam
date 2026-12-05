"""Render the original Last Station sound cues to 16-bit mono WAV."""
from array import array
import math
from pathlib import Path
import random
import sys
import wave

RATE = 22050
OUT = Path(__file__).resolve().parents[1] / "audio" / "sfx"
RNG = random.Random(170152)


def layer(buffer, samples, start=0.0, gain=1.0):
    offset = round(start * RATE)
    for index, sample in enumerate(samples[:len(buffer) - offset]):
        buffer[offset + index] += sample * gain


def sweep(duration, start, end=None, *, attack=0.015, decay=4.0, color=0.12):
    end = start if end is None else end
    samples = []
    for index in range(round(duration * RATE)):
        t = index / RATE
        phase = math.tau * (start * t + (end - start) * t * t / (2.0 * duration))
        envelope = min(1.0, t / attack, (duration - t) / 0.025) * math.exp(-decay * t / duration)
        samples.append(envelope * (math.sin(phase) + color * math.sin(phase * 2.01)))
    return samples


def noise(duration, *, low=45.0, high=2200.0, attack=0.025, decay=2.0):
    upper = 1.0 - math.exp(-math.tau * high / RATE)
    lower = 1.0 - math.exp(-math.tau * low / RATE)
    hi = lo = 0.0
    samples = []
    for index in range(round(duration * RATE)):
        t = index / RATE
        raw = RNG.uniform(-1.0, 1.0)
        hi += upper * (raw - hi)
        lo += lower * (raw - lo)
        envelope = min(1.0, t / attack, (duration - t) / 0.04) * math.exp(-decay * t / duration)
        samples.append((hi - lo) * envelope)
    return samples


def cue(notes, *, tail=0.32, interval=0.09):
    buffer = [0.0] * round(((len(notes) - 1) * interval + tail) * RATE)
    for index, frequency in enumerate(notes):
        layer(buffer, sweep(tail, frequency, decay=3.7, color=0.26), index * interval, 0.55)
    return buffer


def mechanical(kind):
    duration = {"door_open": 1.02, "door_close": 1.28, "door_blocked": 0.37,
                "train_start": 1.42, "train_brake": 1.72, "rail_hit": 0.71,
                "station_door_hit": 0.45, "random_clatter": 0.71}[kind]
    buffer = [0.0] * round(duration * RATE)
    if kind.startswith("door_") and kind != "door_blocked":
        closing = kind == "door_close"
        layer(buffer, noise(duration - 0.08, low=420, high=5200, decay=1.5), 0.025, 0.85)
        layer(buffer, sweep(duration * 0.77, 155, 75 if closing else 230, color=0.42), 0.04, 0.36)
        lock = duration - (0.19 if closing else 0.125)
        layer(buffer, sweep(0.12, 130, 53), lock, 0.85 if closing else 0.45)
        layer(buffer, noise(0.11, low=200, high=4500, attack=0.004), lock, 0.70)
    elif kind.startswith("train_"):
        braking = kind == "train_brake"
        layer(buffer, noise(duration, low=110, high=1750, attack=0.13, decay=1.2), gain=0.68)
        layer(buffer, sweep(duration, 115 if braking else 38, 29 if braking else 126,
                            attack=0.13, decay=1.1, color=0.45), gain=0.64)
        layer(buffer, sweep(duration * 0.83, 1040 if braking else 245, 530 if braking else 730,
                            attack=0.10, decay=2.2), 0.08, 0.26)
    else:
        hits = (0.0, 0.08, 0.22, 0.38) if kind == "random_clatter" else (0.0, 0.11)
        for index, hit in enumerate(hits):
            layer(buffer, sweep(0.21, 127 - index * 13, 42, attack=0.004), hit, 0.75)
            layer(buffer, noise(0.16, low=240, high=4000, attack=0.004), hit, 0.59)
    return buffer


def loop(kind):
    length = {"train_rolling": 6.0, "quake_rumble": 5.0, "electrical_hum": 4.0,
              "critical_heartbeat": 2.4, "crowd_air": 8.0}[kind]
    buffer = [0.0] * round(length * RATE)
    if kind == "critical_heartbeat":
        for when in (0.14, 1.34):
            layer(buffer, sweep(0.18, 69, 37, attack=0.008), when, 0.93)
            layer(buffer, sweep(0.13, 88, 43, attack=0.008), when + 0.19, 0.56)
        return buffer
    frequencies = {"train_rolling": (41, 73, 109), "quake_rumble": (27, 43, 59),
                   "electrical_hum": (100, 150, 246), "crowd_air": (130, 189, 239)}[kind]
    f = [round(freq * length) / length for freq in frequencies]
    texture = noise(length, low=25 if kind == "quake_rumble" else 180,
                    high=430 if kind == "quake_rumble" else 2150, attack=0.14, decay=0.25)
    for index in range(len(buffer)):
        t = index / RATE
        pulse = 0.72 + 0.28 * math.sin(math.tau * round(length * 2.5) * t / length)
        hum = sum(gain * math.sin(math.tau * freq * t) for gain, freq in zip((.26, .13, .07), f))
        if kind == "crowd_air":
            hum *= 0.18
        buffer[index] = pulse * (hum + texture[index] * (0.95 if kind == "crowd_air" else 0.42))
    if kind in ("train_rolling", "quake_rumble"):
        for when in (0.35, 1.30, 2.45, 3.80):
            layer(buffer, sweep(0.28, 95, 38, attack=0.009, decay=2.7), when, 0.38)
            layer(buffer, noise(0.23, low=100, high=1600, attack=0.006), when, 0.63)
    return buffer


def vocal(kind):
    # Nonverbal, stylised performer noises for the pixel-art speech bubbles.
    duration, base, bends, breath = {
        "elder_grumble": (0.68, 168, 2.8, 0.16),
        "elder_sigh": (0.50, 180, 1.4, 0.42),
        "elder_thanks": (0.52, 202, 2.4, 0.13),
        "child_soft": (0.85, 470, 2.8, 0.09),
        "child_loud": (1.12, 530, 2.1, 0.13),
        "child_sniff": (0.35, 390, 5.5, 0.49),
        "child_laugh": (0.64, 510, 5.0, 0.12),
        "teen_voice": (0.56, 227, 4.4, 0.15),
        "crowd_voice": (0.44, 155, 4.2, 0.24),
        "whisper": (0.77, 110, 3.5, 0.84),
        "algorithm_laugh": (0.86, 162, 5.4, 0.18),
    }[kind]
    texture = noise(duration, low=480, high=3700, decay=0.6)
    samples = []
    phase = 0.0
    for index, air in enumerate(texture):
        t = index / RATE
        envelope = min(1.0, t / 0.034, (duration - t) / 0.075)
        syllable = (0.35 + 0.65 * max(0.0, math.sin(math.tau * bends * t))) ** 1.6
        pitch = base * (1.03 + 0.12 * math.sin(math.tau * bends * t) - 0.25 * t / duration)
        phase += math.tau * pitch / RATE
        voiced = math.sin(phase) + 0.31 * math.sin(phase * 2) + 0.19 * math.sin(phase * 3)
        samples.append(envelope * syllable * ((1.0 - breath) * 0.54 * voiced + breath * 1.4 * air))
    return samples


def write(name, samples, looped=False):
    if looped:
        # Match the amplitude and slope across the short seam.
        edge = round(RATE * 0.009)
        for index in range(edge):
            weight = 0.5 - 0.5 * math.cos(math.pi * index / edge)
            samples[index] *= weight
            samples[-index - 1] *= weight
    peak = max(0.001, max(abs(value) for value in samples))
    data = array("h", (round(value * min(0.8 / peak, 1.5) * 32767) for value in samples))
    if sys.byteorder != "little":
        data.byteswap()
    with wave.open(str(OUT / (name + ".wav")), "wb") as handle:
        handle.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        handle.writeframes(data.tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for kind in ("door_open", "door_close", "door_blocked", "train_start", "train_brake",
                 "rail_hit", "station_door_hit", "random_clatter"):
        write(kind, mechanical(kind))
    for kind in ("train_rolling", "quake_rumble", "electrical_hum", "critical_heartbeat", "crowd_air"):
        write(kind, loop(kind), looped=True)
    for kind in ("elder_grumble", "elder_sigh", "elder_thanks", "child_soft", "child_loud",
                 "child_sniff", "child_laugh", "teen_voice", "crowd_voice", "whisper", "algorithm_laugh"):
        write(kind, vocal(kind))
    tones = {
        "station_chime": (622, 784, 932),
        "algorithm_radio": (760, 842, 574),
        "algorithm_final": (510, 459, 303, 229),
        "witness": (294, 440, 330),
        "achievement": (523, 659, 784, 1047),
        "scenario_warning": (415, 365, 310),
        "scenario_pass": (392, 523, 659, 784),
        "scenario_fail": (366, 277, 184),
        "charge": (466, 622, 880),
        "empty_charge": (530, 352),
        "talisman": (247, 370, 554),
        "victory": (329, 440, 523, 659, 880),
        "ui_click": (470,),
    }
    for kind, notes in tones.items():
        write(kind, cue(notes, tail=0.13 if kind == "ui_click" else 0.34))
    write("damage", sweep(0.28, 136, 47, attack=0.005, color=0.35))
    write("speaker_bass", sweep(0.52, 92, 48, attack=0.008, decay=4.0))
    write("collapse", sweep(1.25, 114, 26, attack=0.045, decay=2.2, color=0.42))
    write("switch", noise(0.19, low=880, high=5800, attack=0.003, decay=4.0))
    write("wrapper", noise(0.38, low=1350, high=7400, attack=0.009, decay=1.8))


if __name__ == "__main__":
    main()
