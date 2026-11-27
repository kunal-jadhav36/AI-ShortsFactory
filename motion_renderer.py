import os
import glob
import math
import random
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:\ShortsFactory"
SCRIPTS = os.path.join(ROOT, "Scripts")
AUDIO = os.path.join(ROOT, "Audio")
VIDEOS = os.path.join(ROOT, "Videos")

W, H = 720, 1280
FPS = 24

PALETTES = [
    ((5, 10, 30), (0, 190, 255)),
    ((28, 5, 35), (255, 65, 180)),
    ((5, 30, 24), (0, 255, 150)),
    ((35, 16, 5), (255, 165, 35)),
    ((15, 8, 42), (155, 100, 255)),
    ((5, 25, 40), (0, 220, 220)),
    ((35, 8, 12), (255, 75, 75)),
    ((10, 15, 35), (255, 210, 70)),
    ((8, 28, 38), (80, 180, 255)),
    ((25, 10, 30), (220, 100, 255)),
    ((8, 35, 20), (160, 255, 80)),
    ((30, 20, 5), (255, 120, 40))
]


def get_font(size):
    for path in [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf"
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def get_duration(audio):
    result = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio
    ], text=True)
    return float(result.strip())


def split_text(text, count):
    words = text.split()
    chunks = []

    for i in range(count):
        start = i * len(words) // count
        end = (i + 1) * len(words) // count
        chunks.append(" ".join(words[start:end]))

    return chunks


def make_background(index):
    bg, accent = PALETTES[index % len(PALETTES)]
    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img, "RGBA")

    # Gradient-style background
    for y in range(0, H, 4):
        factor = y / H
        shade = tuple(
            int(bg[i] * (1 - factor * 0.35) + accent[i] * factor * 0.08)
            for i in range(3)
        )
        draw.rectangle((0, y, W, y + 4), fill=shade)

    # Futuristic grid
    for y in range(0, H, 70):
        draw.line((0, y, W, y), fill=(*accent, 22), width=1)

    for x in range(0, W, 70):
        draw.line((x, 0, x, H), fill=(*accent, 22), width=1)

    # Decorative rings
    for radius in range(100, 420, 80):
        draw.ellipse(
            (W//2-radius, 500-radius,
             W//2+radius, 500+radius),
            outline=(*accent, 35),
            width=3
        )

    return img


def draw_centered(draw, text, y, font, fill):
    lines = textwrap.wrap(text, width=19)[:3]

    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        width = box[2] - box[0]

        draw.text(
            ((W-width)//2, y),
            line,
            font=font,
            fill=fill,
            stroke_width=2,
            stroke_fill=(0, 0, 0, 255)
        )

        y += 72


def main():
    os.makedirs(VIDEOS, exist_ok=True)

    scripts = glob.glob(os.path.join(SCRIPTS, "AI_Short_*.txt"))

    if not scripts:
        raise FileNotFoundError("No script found")

    script = max(scripts, key=os.path.getmtime)
    name = os.path.splitext(os.path.basename(script))[0]

    audio = os.path.join(AUDIO, name + ".wav")
    output = os.path.join(VIDEOS, name + "_animated.mp4")

    if not os.path.exists(audio):
        raise FileNotFoundError("Matching audio not found: " + audio)

    with open(script, "r", encoding="utf-8-sig") as f:
        content = f.read().strip()

    duration = get_duration(audio)
    total_frames = max(1, int(duration * FPS))

    scene_count = max(8, min(12, math.ceil(duration / 3)))
    scene_length = duration / scene_count

    captions = split_text(content, scene_count)

    random.seed(name)

    font = get_font(46)
    small_font = get_font(24)

    backgrounds = []
    particles = []

    for i in range(scene_count):
        backgrounds.append(make_background(i))

        particles.append([
            (
                random.randint(0, W),
                random.randint(0, H),
                random.uniform(0.5, 3.5),
                random.randint(2, 7)
            )
            for _ in range(45)
        ])

    command = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", audio,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        output
    ]

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    try:
        for frame_no in range(total_frames):
            time = frame_no / FPS
            scene = min(
                int(time / scene_length),
                scene_count - 1
            )

            local_time = time - scene * scene_length

            bg = backgrounds[scene].copy()
            draw = ImageDraw.Draw(bg, "RGBA")

            accent = PALETTES[scene % len(PALETTES)][1]

            # Animated particles
            for x, y, speed, radius in particles[scene]:
                px = int(x + math.sin(time * speed) * 35) % W
                py = int(y - time * speed * 35) % H

                draw.ellipse(
                    (px-radius, py-radius,
                     px+radius, py+radius),
                    fill=(*accent, 190)
                )

            # Rotating neon rings
            cx, cy = W // 2, 500
            angle = time * 1.5
            radius = 190 + 25 * math.sin(time * 2)

            draw.arc(
                (cx-radius, cy-radius,
                 cx+radius, cy+radius),
                start=int(angle * 57),
                end=int(angle * 57) + 250,
                fill=(*accent, 230),
                width=6
            )

            draw.arc(
                (cx-125, cy-125,
                 cx+125, cy+125),
                start=int(-angle * 75),
                end=int(-angle * 75) + 220,
                fill=(255, 255, 255, 180),
                width=4
            )

            # Moving light beam
            beam_x = int((time * 180) % (W + 200)) - 100

            draw.line(
                (beam_x, 100, beam_x-180, 1150),
                fill=(*accent, 110),
                width=7
            )

            # Animated scene text
            fade = min(1.0, local_time / 0.35)

            draw_centered(
                draw,
                captions[scene],
                820,
                font,
                (255, 255, 255, int(255 * fade))
            )

            # Scene counter
            draw.text(
                (35, 40),
                f"SCENE {scene+1:02d}/{scene_count:02d}",
                font=small_font,
                fill=(*accent, 255)
            )

            # Animated progress bar
            progress = local_time / scene_length

            draw.rounded_rectangle(
                (35, 1210, W-35, 1224),
                radius=7,
                fill=(80, 80, 80, 180)
            )

            draw.rounded_rectangle(
                (35, 1210,
                 35 + int((W-70) * progress), 1224),
                radius=7,
                fill=(*accent, 255)
            )

            # Short transition fade at scene boundaries
            transition = min(
                1.0,
                local_time / 0.20,
                (scene_length-local_time) / 0.20
            )

            if transition < 1:
                overlay = Image.new("RGB", (W, H), (0, 0, 0))
                bg = Image.blend(overlay, bg, max(0, transition))

            process.stdin.write(bg.tobytes())

        process.stdin.close()
        
        return_code = process.wait()

        if return_code != 0:
            raise RuntimeError(
                f"FFmpeg failed with exit code: {return_code}"
            )

    except Exception:
        if process.poll() is None:
            process.kill()
        raise

    if not os.path.exists(output) or os.path.getsize(output) == 0:
        raise RuntimeError("Video output was not created")

    print("SUCCESS:", output)
    print("Scenes:", scene_count)
    print("Duration:", round(duration, 2), "seconds")


if __name__ == "__main__":
    main()