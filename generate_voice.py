import os
import glob
import subprocess
import pyttsx3
import math
from pathlib import Path

SCRIPTS_DIR = Path(r"D:\ShortsFactory\Scripts")
AUDIO_DIR = Path(r"D:\ShortsFactory\Audio")

BASE_RATE = 165
MAX_DURATION = 179


def get_duration(audio_path):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path)
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())


def generate_audio(text, output_path, rate):
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    engine.setProperty("volume", 1.0)
    engine.save_to_file(text, str(output_path))
    engine.runAndWait()
    engine.stop()


def main():
    files = list(SCRIPTS_DIR.glob("AI_Short_*.txt"))

    if not files:
        raise FileNotFoundError("No script found")

    input_path = max(files, key=lambda p: p.stat().st_mtime)

    output_path = AUDIO_DIR / (input_path.stem + ".wav")
    temp_path = AUDIO_DIR / (input_path.stem + "_temp.wav")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    text = input_path.read_text(
        encoding="utf-8-sig"
    ).strip()

    if not text:
        raise ValueError("Narration file is empty")

    print("Generating voice...", flush=True)

    generate_audio(text, temp_path, BASE_RATE)

    duration = get_duration(temp_path)

    print(f"Original duration: {duration:.1f} seconds", flush=True)

    if duration > MAX_DURATION:
        speed = duration / MAX_DURATION

        print(
            f"Adjusting playback speed by {speed:.2f}x...",
            flush=True
        )

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(temp_path),
                "-filter:a", f"atempo={speed:.6f}",
                "-c:a", "pcm_s16le",
                str(output_path)
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )

        temp_path.unlink(missing_ok=True)

    else:
        os.replace(temp_path, output_path)

    final_duration = get_duration(output_path)

    if final_duration > 180:
        raise RuntimeError(
            f"Final audio is {final_duration:.1f} seconds. "
            "It exceeds the 3-minute limit."
        )

    print("SUCCESS: VOICE GENERATED", flush=True)
    print(f"Audio: {output_path}", flush=True)
    print(f"Duration: {final_duration:.1f} seconds", flush=True)


if __name__ == "__main__":
    main()