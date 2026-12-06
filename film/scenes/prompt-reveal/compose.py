"""Native 60 fps typed prompt and matched-camera architectural light wipe.

uv run --no-project --with pillow --with numpy python film/scenes/prompt-reveal/compose.py --help
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEXT = "improve seattle, make no mistakes"
FPS = 60
FONT = "/System/Library/Fonts/Menlo.ttc"


def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def frame_at(old, new, t, duration):
    w, h = old.size
    scale = w / 1920
    # Both durations keep a completed prompt and a distinct reading pause.
    start, typed, pause = (0.15, 1.65, 0.55) if duration == 6 else (0.08, 1.25, 0.35)
    reveal_start = start + typed + pause
    reveal_len = 1.65 if duration == 6 else 1.15
    q = smooth((t - reveal_start) / reveal_len)
    if q == 0:
        frame = old.copy()
    elif q == 1:
        frame = new.copy()
    else:
        # A diagonal soft light front exposes the actual second city image.
        yy, xx = np.mgrid[:h, :w]
        edge = q * (w + 0.18 * h + 0.16 * w) - 0.08 * w
        distance = edge - xx - 0.18 * (h - yy)
        mask = np.clip(distance / (0.055 * w) + 0.5, 0, 1)
        a, b = np.asarray(old, dtype=np.float32), np.asarray(new, dtype=np.float32)
        picture = a * (1 - mask[..., None]) + b * mask[..., None]
        glow = np.exp(-((distance / (0.018 * w)) ** 2)) * 35
        picture += glow[..., None] * np.array([1, 0.86, 0.61])
        frame = Image.fromarray(np.uint8(np.clip(picture, 0, 255)))
    # A shared restrained push preserves alignment through the transformation.
    zoom = 1 + 0.02 * (t / duration)
    cw, ch = int(w / zoom), int(h / zoom)
    frame = frame.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize(
        (w, h), Image.Resampling.LANCZOS
    )
    opacity = 1 - smooth((t - reveal_start + 0.04) / 0.5)
    if opacity > 0:
        overlay = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(overlay)
        x, y, right, bottom = [round(v * scale) for v in (150, 745, 1770, 920)]
        d.rounded_rectangle(
            (x, y, right, bottom),
            radius=round(18 * scale),
            fill=(5, 12, 19, int(218 * opacity)),
            outline=(135, 170, 177, int(95 * opacity)),
            width=max(1, round(scale)),
        )
        font = ImageFont.truetype(FONT, round(49 * scale))
        label = ImageFont.truetype(FONT, round(17 * scale))
        d.text((x + 35 * scale, y + 22 * scale), "PROMPT", font=label, fill=(147, 176, 184, int(220 * opacity)))
        n = int(np.clip((t - start) / typed, 0, 1) * len(TEXT))
        visible = TEXT[:n]
        tx, ty = x + 35 * scale, y + 66 * scale
        d.text((tx, ty), visible, font=font, fill=(241, 245, 240, int(255 * opacity)))
        if n < len(TEXT) or int(t * 3) % 2 == 0:
            cx = tx + d.textlength(visible, font=font) + 6 * scale
            d.rectangle((cx, ty + 7 * scale, cx + 3 * scale, ty + 54 * scale), fill=(180, 235, 210, int(255 * opacity)))
        frame = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
    return frame


def encode(stills, output, duration, width):
    size = (width, width * 9 // 16)
    old, new = [
        Image.open(stills / f"{name}.png").convert("RGB").resize(size, Image.Resampling.LANCZOS)
        for name in ("today", "plan")
    ]
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-threads",
        "2",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{size[0]}x{size[1]}",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for f in range(duration * FPS):
            process.stdin.write(frame_at(old, new, f / FPS, duration).tobytes())
        process.stdin.close()
        assert process.wait() == 0
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(output)]
        )
    )
    video = probe["streams"][0]
    assert len(probe["streams"]) == 1
    assert (video["width"], video["height"]) == size
    assert video["avg_frame_rate"] == "60/1"
    assert int(video["nb_read_frames"]) == duration * FPS
    subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-i", str(output), "-f", "null", "-"], check=True)
    return {"file": str(output), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(), "probe": probe}


def contact(output, duration):
    times = [0.2, 0.9, 1.7, 2.25, 3.0, 3.7, 4.5, 5.8] if duration == 6 else [0.1, 0.65, 1.1, 1.6, 2, 2.5, 3, 3.8]
    sheet = Image.new("RGB", (960, 4 * 290), "#091016")
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 16)
    for i, t in enumerate(times):
        png = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "2",
                "-ss",
                str(t),
                "-i",
                str(output),
                "-frames:v",
                "1",
                "-vf",
                "scale=480:270",
                "-f",
                "image2pipe",
                "-c:v",
                "png",
                "-",
            ]
        )
        import io

        still = Image.open(io.BytesIO(png))
        x, y = (i % 2) * 480, (i // 2) * 290
        sheet.paste(still, (x, y))
        d.text((x + 8, y + 271), f"{t:.2f}s", font=font, fill="white")
    sheet.save(output.with_name(output.stem + "-contact.jpg"), quality=92)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stills", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--name", default="prompt-reveal")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    receipts = []
    for duration in (6, 4):
        output = args.out / f"{args.name}-{duration}s.mp4"
        receipts.append(encode(args.stills, output, duration, args.width))
        contact(output, duration)
    provenance = args.out / "model-provenance.json"
    (args.out / f"{args.name}-receipt.json").write_text(
        json.dumps(
            {
                "prompt": TEXT,
                "fps": FPS,
                "technique": "Two actual-city stills; native 60fps typewriter, shared push, diagonal light wipe; no 3D morph or generated buildings",
                "stills": json.loads((args.stills / "stills-receipt.json").read_text()),
                "model": json.loads(provenance.read_text()) if provenance.exists() else None,
                "deliverables": receipts,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
