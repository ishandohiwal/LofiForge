
import streamlit as st
import numpy as np
import soundfile as sf
import tempfile
import os
import random
import math

st.set_page_config(
    page_title="LOFI.FORGE",
    page_icon="🎧",
    layout="centered"
)

SR = 11025
BPM = 72
BEAT = 60 / BPM
BARS = 36
DURATION = BARS * 4 * BEAT
TOTAL_SECONDS = 3600

# Musical scale: C major / A minor
SCALE = [0, 2, 3, 5, 7, 10, 12, 14, 15, 17, 19]

CHORDS = [
    [0, 3, 7],
    [5, 8, 12],
    [7, 10, 14],
    [3, 7, 10]
]

def note(freq, length, volume=0.1, kind="piano"):
    n = int(length * SR)
    t = np.arange(n) / SR

    if kind == "piano":
        wave = (
            np.sin(2 * np.pi * freq * t)
            + 0.35 * np.sin(2 * np.pi * freq * 2 * t)
            + 0.12 * np.sin(2 * np.pi * freq * 3 * t)
        )
        env = np.exp(-3.5 * t)
    else:
        wave = (
            np.sin(2 * np.pi * freq * t)
            + 0.15 * np.sin(2 * np.pi * freq * 2 * t)
        )
        env = np.minimum(t / 0.4, 1) * np.exp(-0.8 * t)

    return (wave * env * volume).astype(np.float32)


def generate_loop(mood, seed):
    rng = np.random.default_rng(seed)
    random.seed(seed)

    audio = np.zeros(int(DURATION * SR), dtype=np.float32)

    # Chord progression
    for bar in range(BARS):
        chord = CHORDS[(bar // 4) % 4]
        start = int(bar * 4 * BEAT * SR)

        for semitone in chord:
            freq = 220 * (2 ** ((semitone - 9) / 12))
            length = 4 * BEAT * 0.95
            sound = note(freq, length, 0.035, "pad")
            end = min(start + len(sound), len(audio))
            audio[start:end] += sound[:end-start]

    # Piano melody
    for bar in range(BARS):
        for beat in range(4):
            if rng.random() < 0.23:
                continue

            degree = int(rng.choice(SCALE))
            freq = 440 * (2 ** ((degree - 12) / 12))

            start_time = bar * 4 * BEAT + beat * BEAT
            start = int(start_time * SR)

            sound = note(freq, 1.3 * BEAT, 0.13)
            end = min(start + len(sound), len(audio))
            audio[start:end] += sound[:end-start]

    # Soft bass
    for beat in range(BARS * 4):
        if beat % 2 == 0:
            freq = 55 if (beat // 16) % 4 in [0, 2] else 49
            start = int(beat * BEAT * SR)
            sound = note(freq, BEAT * 1.8, 0.12, "pad")
            end = min(start + len(sound), len(audio))
            audio[start:end] += sound[:end-start]

    # Kick and snare
    for beat in range(BARS * 4):
        start = int(beat * BEAT * SR)

        if beat % 4 in [0, 2]:
            t = np.arange(int(0.18 * SR)) / SR
            kick = np.sin(2 * np.pi * (75 - 30*t) * t)
            kick *= np.exp(-22*t) * 0.22
            audio[start:start+len(kick)] += kick.astype(np.float32)

        if beat % 4 in [1, 3]:
            size = int(0.12 * SR)
            snare = rng.normal(0, 0.06, size)
            snare *= np.exp(-25 * np.arange(size) / SR)
            audio[start:start+size] += snare.astype(np.float32)

        # Hi-hats on every beat
        size = int(0.035 * SR)
        hat = rng.normal(0, 0.025, size)
        hat *= np.exp(-100 * np.arange(size) / SR)
        audio[start:start+size] += hat.astype(np.float32)

    # Rain and vinyl ambience
    rain = rng.normal(0, 0.012, len(audio))
    crackle = rng.normal(0, 0.003, len(audio))

    # Mood variations
    if mood == "Rainy Night":
        audio += rain * 2.5
    elif mood == "Dreamy":
        audio += rain * 0.7
    elif mood == "Melancholy":
        audio += rain * 1.3

    audio += crackle

    # Gentle fade at the beginning and end
    fade = int(SR * 1.5)
    audio[:fade] *= np.linspace(0, 1, fade)
    audio[-fade:] *= np.linspace(1, 0, fade)

    # Prevent clipping
    peak = np.max(np.abs(audio))
    if peak > 0.95:
        audio *= 0.95 / peak

    return audio


st.markdown(
    "<h1 style='text-align:center;'>🎧 LOFI.FORGE</h1>",
    unsafe_allow_html=True
)
st.caption("Your personal procedural music studio")

st.markdown("### Configure your soundtrack")

mood = st.selectbox(
    "Choose your atmosphere",
    ["Rainy Night", "Dreamy", "Melancholy"]
)

seed = st.slider("Musical variation", 1, 100, 42)

st.info(
    "72 BPM • Original melodies • Piano • Bass • Drums • Ambient noise"
)

if st.button("✨ Generate 1-Hour Lofi", use_container_width=True):

    with st.spinner("Composing your soundtrack..."):

        loop = generate_loop(mood, seed)

        fd, output_path = tempfile.mkstemp(suffix=".ogg")
        os.close(fd)

        with sf.SoundFile(
            output_path,
            mode="w",
            samplerate=SR,
            channels=1,
            format="OGG",
            subtype="VORBIS"
        ) as output:

            repetitions = math.ceil(
                TOTAL_SECONDS / DURATION
            )

            for _ in range(repetitions):
                output.write(loop)

        st.session_state["music_path"] = output_path
        st.session_state["music_mood"] = mood

    st.success("Your soundtrack is ready! 🎉")

if "music_path" in st.session_state:

    path = st.session_state["music_path"]

    if os.path.exists(path):
        st.markdown("### 🎼 Your soundtrack")

        st.audio(path, format="audio/ogg")

        with open(path, "rb") as file:
            st.download_button(
                "⬇️ Download 1-Hour Music",
                data=file.read(),
                file_name="lofi_forge_1_hour.ogg",
                mime="audio/ogg",
                use_container_width=True
            )

st.divider()

st.markdown(
    "<p style='text-align:center;color:gray;'>"
    "Made with Python • No paid APIs • LOFI.FORGE"
    "</p>",
    unsafe_allow_html=True
)
