
import subprocess
import math
from pathlib import Path
from datetime import datetime

import whisper
from PIL import Image, ImageOps, ImageDraw, ImageFont


# ================= PATHS =================

BASE = Path(r"D:\ShortsFactory")

VISUALS_DIR = BASE / "Visuals"
AUDIO_DIR = BASE / "Audio"
OUTPUT_DIR = BASE / "Videos"

WHISPER_MODEL = BASE / "AI_Models" / "Whisper" / "base.pt"


# ================= VIDEO SETTINGS =================

WIDTH = 1080
HEIGHT = 1920
FPS = 30

TRANSITION = 0.45

# Subtitle appearance
SUBTITLE_MAX_WORDS = 5
SUBTITLE_Y = 1510
SUBTITLE_FONT_SIZE = 66


# ================= FILE SELECTION =================

def latest_file(folder, pattern):
    files = list(folder.glob(pattern))

    if not files:
        raise FileNotFoundError(
            f"No matching file found in {folder}"
        )

    return max(files, key=lambda p: p.stat().st_mtime)


def latest_visual_folder():
    folders = [
        p for p in VISUALS_DIR.glob("AI_Visuals_*")
        if p.is_dir()
    ]

    if not folders:
        raise FileNotFoundError(
            "No generated visual folder found"
        )

    return max(folders, key=lambda p: p.stat().st_mtime)


def duration_of_audio(audio):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


# ================= WHISPER SUBTITLES =================

def generate_subtitles(audio):

    if not WHISPER_MODEL.exists():
        raise FileNotFoundError(
            f"Whisper model not found: {WHISPER_MODEL}"
        )

    print("Loading Whisper base model...", flush=True)

    model = whisper.load_model(
        str(WHISPER_MODEL),
        device="cpu"
    )

    print("Transcribing audio with word timestamps...", flush=True)

    result = model.transcribe(
        str(audio),
        word_timestamps=True,
        verbose=False
    )

    words = []

    for segment in result.get("segments", []):
        for word in segment.get("words", []):
            text = word.get("word", "").strip()

            if not text:
                continue

            words.append({
                "text": text,
                "start": float(word["start"]),
                "end": float(word["end"])
            })

    if not words:
        raise RuntimeError(
            "Whisper could not generate word timestamps"
        )

    captions = []
    current = []

    for word in words:
        current.append(word)

        text = word["text"]

        sentence_end = text.endswith(
            (".", "?", "!", ",", ";", ":")
        )

        if (
            len(current) >= SUBTITLE_MAX_WORDS
            or sentence_end
        ):
            captions.append({
                "start": current[0]["start"],
                "end": current[-1]["end"],
                "text": " ".join(
                    item["text"] for item in current
                )
            })

            current = []

    if current:
        captions.append({
            "start": current[0]["start"],
            "end": current[-1]["end"],
            "text": " ".join(
                item["text"] for item in current
            )
        })

    print(
        f"SUCCESS: {len(captions)} subtitle captions generated",
        flush=True
    )

    return captions


# ================= FONT =================

def load_font():
    font_path = Path(r"C:\Windows\Fonts\arialbd.ttf")

    if font_path.exists():
        return ImageFont.truetype(
            str(font_path),
            SUBTITLE_FONT_SIZE
        )

    return ImageFont.load_default()


# ================= SUBTITLE RENDERING =================

def wrap_text(draw, text, font, max_width):

    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = (current + " " + word).strip()

        bbox = draw.textbbox(
            (0, 0),
            test,
            font=font,
            stroke_width=2
        )

        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)

            current = word

    if current:
        lines.append(current)

    return lines


def draw_subtitle(frame, caption, font):

    if caption is None:
        return frame

    overlay = Image.new(
        "RGBA",
        (WIDTH, HEIGHT),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(overlay)

    lines = wrap_text(
        draw,
        caption,
        font,
        WIDTH - 140
    )

    line_height = SUBTITLE_FONT_SIZE + 18
    box_height = len(lines) * line_height + 46

    box_width = WIDTH - 90

    left = (WIDTH - box_width) // 2
    top = SUBTITLE_Y

    draw.rounded_rectangle(
        (
            left,
            top,
            left + box_width,
            top + box_height
        ),
        radius=22,
        fill=(0, 0, 0, 190)
    )

    y = top + 20

    for line in lines:

        bbox = draw.textbbox(
            (0, 0),
            line,
            font=font,
            stroke_width=2
        )

        text_width = bbox[2] - bbox[0]

        x = (WIDTH - text_width) // 2

        draw.text(
            (x, y),
            line,
            font=font,
            fill=(255, 255, 255, 255),
            stroke_width=3,
            stroke_fill=(0, 0, 0, 255)
        )

        y += line_height

    combined = Image.alpha_composite(
        frame.convert("RGBA"),
        overlay
    )

    return combined.convert("RGB")


def active_caption(captions, current_time):

    for caption in captions:

        if (
            caption["start"] <= current_time
            <= caption["end"]
        ):
            return caption["text"]

    return None


# ================= IMAGE ANIMATION =================

def render_image(image, progress, scene_no):

    zoom = 1.0 + 0.13 * progress

    w = int(WIDTH * zoom)
    h = int(HEIGHT * zoom)

    image = ImageOps.fit(
        image,
        (w, h),
        method=Image.Resampling.LANCZOS
    )

    max_x = w - WIDTH
    max_y = h - HEIGHT

    direction = 1 if scene_no % 2 == 0 else -1

    x = int(
        max_x * (
            0.5 + 0.35 * direction
            * math.sin(progress * math.pi)
        )
    )

    y = int(
        max_y * (
            0.5 + 0.30
            * math.cos(progress * math.pi)
        )
    )

    return image.crop(
        (x, y, x + WIDTH, y + HEIGHT)
    )


# ================= MAIN RENDERER =================

def main():

    visual_dir = latest_visual_folder()

    audio = latest_file(
        AUDIO_DIR,
        "AI_Short_*.wav"
    )

    images = sorted(
        visual_dir.glob("*.png")
    )

    if len(images) != 10:
        raise RuntimeError(
            f"Expected 10 images, found {len(images)}"
        )

    duration = duration_of_audio(audio)

    print(f"Audio: {audio.name}", flush=True)
    print(f"Visuals: {visual_dir.name}", flush=True)

    print(
        f"Audio duration: {duration:.1f} seconds",
        flush=True
    )

    # Generate subtitle timestamps.
    captions = generate_subtitles(audio)

    font = load_font()

    print("Loading images...", flush=True)

    loaded_images = [
        Image.open(path).convert("RGB")
        for path in images
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Unique output filename.
    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output = OUTPUT_DIR / f"BrokenAI_{timestamp}.mp4"

    stderr_log = output.with_suffix(".ffmpeg.log")

    print(
        f"Output filename: {output.name}",
        flush=True
    )

    # Ten scenes with overlapping transitions.
    scene_duration = (
        duration + 9 * TRANSITION
    ) / 10

    step = scene_duration - TRANSITION

    total_frames = math.ceil(duration * FPS)

    command = [
        "ffmpeg",
        "-y",
        "-loglevel", "error",

        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "-",

        "-i", str(audio),

        "-map", "0:v:0",
        "-map", "1:a:0",

        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "21",
        "-pix_fmt", "yuv420p",

        "-c:a", "aac",
        "-b:a", "128k",

        "-t", str(duration),
        "-movflags", "+faststart",

        str(output)
    ]

    print("Starting video rendering...", flush=True)

    process = None

    try:

        # Save FFmpeg errors to a file instead of PIPE.
        # This prevents stderr pipe deadlock.
        with open(stderr_log, "wb") as ffmpeg_stderr:

            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=ffmpeg_stderr
            )

            last_progress = -1

            for frame_no in range(total_frames):

                current_time = frame_no / FPS

                scene_no = min(
                    int(current_time / step),
                    9
                )

                scene_start = scene_no * step

                local_time = current_time - scene_start

                progress = min(
                    max(local_time / scene_duration, 0),
                    1
                )

                current_image = render_image(
                    loaded_images[scene_no],
                    progress,
                    scene_no
                )

                # Crossfade to next image.
                if scene_no < 9:

                    transition_start = (
                        scene_start + scene_duration - TRANSITION
                    )

                    if current_time >= transition_start:

                        next_progress = min(
                            max(
                                (current_time - scene_start - step)
                                / scene_duration,
                                0
                            ),
                            1
                        )

                        next_image = render_image(
                            loaded_images[scene_no + 1],
                            next_progress,
                            scene_no + 1
                        )

                        alpha = min(
                            max(
                                (current_time - transition_start)
                                / TRANSITION,
                                0
                            ),
                            1
                        )

                        frame = Image.blend(
                            current_image,
                            next_image,
                            alpha
                        )

                    else:
                        frame = current_image

                else:
                    frame = current_image

                # Display subtitle at actual audio timestamp.
                subtitle = active_caption(
                    captions,
                    current_time
                )

                frame = draw_subtitle(
                    frame,
                    subtitle,
                    font
                )

                process.stdin.write(
                    frame.tobytes()
                )

                # Rendering progress.
                percentage = int(
                    (frame_no + 1) / total_frames * 100
                )

                if percentage >= last_progress + 5:

                    print(
                        f"Rendering: {percentage}%",
                        flush=True
                    )

                    last_progress = percentage

            # Finish sending frames.
            process.stdin.close()

            return_code = process.wait()

        # Check FFmpeg result after closing its log file.
        if return_code != 0:

            error_text = stderr_log.read_text(
                encoding="utf-8",
                errors="replace"
            )

            raise RuntimeError(
                "FFmpeg rendering failed:\n"
                + error_text[-4000:]
            )

    except Exception:

        if process is not None and process.poll() is None:
            process.kill()
            process.wait()

        # Remove incomplete output after failure.
        if output.exists() and output.stat().st_size == 0:
            output.unlink()

        raise

    finally:

        for image in loaded_images:
            image.close()

    print("SUCCESS: VIDEO GENERATED", flush=True)
    print(f"Output: {output}", flush=True)

    if stderr_log.exists():
        stderr_log.unlink()


if __name__ == "__main__":
    main()
