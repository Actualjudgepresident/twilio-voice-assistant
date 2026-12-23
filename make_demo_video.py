"""Render a silent demo video from SIMULATED_CALLS.md.

Output: demo/demo_simulated_calls.mp4 (1280x720, 2 fps, H.264).
Requires: pip install pillow imageio-ffmpeg
"""
import os
import re
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 2
BG = (17, 24, 39)
PANEL = (31, 41, 55)
ASSIST = (37, 99, 235)
CALLER = (22, 163, 74)
TEXT = (243, 244, 246)
MUTED = (156, 163, 175)

FONT = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def parse_transcript(path):
    """Return a list of scenes: (title, [(speaker, text), ...])."""
    scenes, title, msgs = [], None, []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("## "):
            if title:
                scenes.append((title, msgs))
            title, msgs = line[3:], []
        elif line.startswith("- **"):
            m = re.match(r"- \*\*(\w+):\*\* (.*)", line)
            if m:
                msgs.append((m.group(1), m.group(2)))
    if title:
        scenes.append((title, msgs))
    return scenes


def base_frame(header):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 90], fill=PANEL)
    d.text((40, 26), header, font=font(FONT_BOLD, 30), fill=TEXT)
    return img, d


def title_card(lines):
    img, d = base_frame("Voice AI Assistant on Twilio")
    y = 230
    for text, size, color in lines:
        fnt = font(FONT_BOLD if size >= 40 else FONT, size)
        d.text((W // 2, y), text, font=fnt, fill=color, anchor="mt")
        y += size + 24
    return img


def chat_frame(header, scene_title, visible, pending=None):
    img, d = base_frame(header)
    d.text((40, 110), scene_title, font=font(FONT_BOLD, 34), fill=TEXT)
    y = 180
    body = font(FONT, 26)
    for speaker, text in visible:
        is_caller = speaker == "Caller"
        label = "Caller" if is_caller else "Assistant"
        color = CALLER if is_caller else ASSIST
        lines = wrap(d, text, body, 560)
        box_h = 50 + 34 * len(lines)
        x0 = 620 if is_caller else 60
        x1 = x0 + 600
        d.rounded_rectangle([x0, y, x1, y + box_h], radius=18, fill=color)
        d.text((x0 + 20, y + 10), label, font=font(FONT_BOLD, 18), fill=(255, 255, 255))
        ty = y + 40
        for ln in lines:
            d.text((x0 + 20, ty), ln, font=body, fill=(255, 255, 255))
            ty += 34
        y += box_h + 26
    if pending:
        d.text((60, y), pending, font=font(FONT, 22), fill=MUTED)
    return img


def code_frame(header, title, path, start_marker, n_lines=22):
    img, d = base_frame(header)
    d.text((40, 110), title, font=font(FONT_BOLD, 34), fill=TEXT)
    src = open(path, encoding="utf-8").read().splitlines()
    idx = next(i for i, l in enumerate(src) if start_marker in l)
    snippet = src[idx: idx + n_lines]
    mono = font(MONO, 22)
    y = 180
    d.rounded_rectangle([40, 160, W - 40, H - 60], radius=12, fill=(15, 23, 42))
    for ln in snippet:
        d.text((70, y), ln[:95], font=mono, fill=(203, 213, 225))
        y += 28
    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    header = "Slender Touch Ventures Ltd - Voice AI Assistant"
    scenes = parse_transcript(os.path.join(here, "SIMULATED_CALLS.md"))
    frames = []  # PIL images, each held for 1 frame at FPS

    def hold(img, seconds):
        frames.extend([img] * int(seconds * FPS))

    hold(title_card([
        ("Voice AI Assistant on Twilio", 56, TEXT),
        ("Answers calls with AI, hands off to a human", 30, MUTED),
        ("Demo: simulated calls (no live phone line yet)", 26, MUTED),
    ]), 4)

    hold(code_frame(header, "How it works: the /voice webhook",
                    os.path.join(here, "app.py"), '@app.route("/voice"'), 4)
    hold(code_frame(header, "How it works: the /respond webhook",
                    os.path.join(here, "app.py"), '@app.route("/respond"'), 4)

    for scene_title, msgs in scenes:
        visible = []
        for speaker, text in msgs:
            visible.append((speaker, text))
            hold(chat_frame(header, scene_title, visible), 3.5)
        hold(chat_frame(header, scene_title, visible), 2)

    hold(title_card([
        ("Next steps", 48, TEXT),
        ("Connect a live Twilio number and test on real calls", 28, MUTED),
        ("Swahili (sw-KE) and English both supported", 28, MUTED),
    ]), 5)

    out_dir = os.path.join(here, "demo")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "demo_simulated_calls.mp4")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
           "-crf", "23", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for img in frames:
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"Wrote {out} ({len(frames) / FPS:.0f} seconds)")


if __name__ == "__main__":
    main()
