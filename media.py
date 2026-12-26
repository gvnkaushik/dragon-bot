import subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

W, H, SECONDS, RATE = 1080, 1920, 9, 44100

def draw_frame(quote, style, handle, out):
    img = Image.open("assets/dragon.png").convert("RGB").resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    colour = {"white": (255, 244, 230), "gold": (255, 204, 102)}[style]
    size = 88
    while True:
        font = ImageFont.truetype("assets/font.ttf", size)
        lines, line = [], ""
        for word in quote.split():
            trial = (line + " " + word).strip()
            if d.textlength(trial, font=font) <= W - 180:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
        if len(lines) * size * 1.4 <= 640 or size <= 44:
            break
        size -= 4
    y = 620 - len(lines) * size * 1.4 / 2  # stays above the dragon
    for text in lines:
        d.text((W / 2, y), text, font=font, fill=colour, anchor="ma",
               stroke_width=2, stroke_fill=(50, 5, 12))
        y += size * 1.4
    small = ImageFont.truetype("assets/font.ttf", 34)
    d.text((W / 2, 1000), handle, font=small, fill=(215, 150, 140), anchor="ma")
    img.save(out)

def music(mood, seed, out):
    """Original synthesized music, so there is no licensed track involved."""
    rng = np.random.default_rng(seed)
    bpm, root, scale, decay, wave_mix = {
        "lofi":   (72, 220.0, [0, 3, 5, 7, 10], 2.2, 0.25),
        "beach":  (96, 261.6, [0, 2, 4, 7, 9], 4.0, 0.15),
        "dreamy": (60, 196.0, [0, 2, 4, 7, 11], 1.0, 0.05),
        "bouncy": (112, 246.9, [0, 2, 4, 7, 9], 7.0, 0.35),
    }[mood]
    total = RATE * SECONDS
    audio = np.zeros(total)
    beat = 60 / bpm

    def note(freq, start, length, gain, dec):
        i = int(start * RATE)
        n = min(int(length * RATE), total - i)
        if n <= 0:
            return
        t = np.arange(n) / RATE
        tone = np.sin(2 * np.pi * freq * t) + wave_mix * np.sin(4 * np.pi * freq * t)
        env = np.minimum(t / 0.01, 1) * np.exp(-dec * t)
        audio[i:i + n] += gain * tone * env

    step, degree = 0, 0
    while step * beat / 2 < SECONDS:
        t = step * beat / 2
        if step % 8 == 0:  # chord and bass
            base = [0, 3, 1, 4][(step // 8) % 4]
            for k in (0, 2, 4):
                semi = scale[(base + k) % 5] + 12 * ((base + k) // 5)
                note(root / 2 * 2 ** (semi / 12), t, beat * 4, 0.12, 0.6)
            note(root / 4 * 2 ** (scale[base] / 12), t, beat * 2, 0.22, 1.5)
        if step % 2 == 0 or rng.random() < 0.45:  # melody
            degree = int(np.clip(degree + rng.integers(-2, 3), 0, 9))
            semi = scale[degree % 5] + 12 * (degree // 5)
            note(root * 2 ** (semi / 12), t, beat * 1.5, 0.18, decay)
        step += 1
    fade = np.minimum(1, np.minimum(np.arange(total), total - np.arange(total)) / (RATE * 0.6))
    audio = audio * fade / max(np.abs(audio).max(), 1e-9) * 0.7
    with wave.open(out, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes((audio * 32767).astype(np.int16).tobytes())

def video(frame, sound, out):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", "30", "-i", frame, "-stream_loop", "-1", "-i", sound,
        "-map", "0:v", "-map", "1:a", "-af", f"afade=t=out:st={SECONDS - 1}:d=1",
        "-t", str(SECONDS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", out], check=True)
