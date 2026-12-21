import json, os, subprocess, sys, wave, asyncio, shutil
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FF, SR, FPS = imageio_ffmpeg.get_ffmpeg_exe(), 48000, 24
TEST = os.getenv("TEST") == "1"

def ff(*a): subprocess.run([FF, "-y", "-loglevel", "error", *map(str, a)], check=True)

def voix(texte, nom, mp3):
    """Voix neuronale (edge-tts). Renvoie un tableau audio mono."""
    if not texte or TEST:
        return np.zeros(0)
    import edge_tts
    for essai in range(3):
        try:
            asyncio.run(edge_tts.Communicate(texte, nom, rate="-4%").save(str(mp3)))
            break
        except Exception:
            if essai == 2: raise
    raw = subprocess.run([FF, "-loglevel", "error", "-i", str(mp3), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16) / 32768

def bruit(n, coupe, rng):
    """Bruit filtré (passe-bas) par FFT."""
    s = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(s / (1 + (f / coupe) ** 4), n)
    return x / (np.abs(x).max() + 1e-9)

def ambiance(genre, n):
    rng = np.random.default_rng(7)
    t = np.arange(n) / SR
    if genre == "vagues":
        houle = (0.5 + 0.5 * np.sin(2 * np.pi * t / 6.5 - 1.5)) ** 3
        return 0.25 * bruit(n, 600, rng) + 0.4 * houle * bruit(n, 2500, rng)
    if genre == "vent":
        return 0.45 * bruit(n, 450, rng) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 4.3))
    if genre == "pluie":
        return 0.3 * (bruit(n, 7000, rng) - bruit(n, 500, rng))
    return np.zeros(n)

def ecrire_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

def police(taille):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", taille)
    except OSError: return ImageFont.load_default(taille)

def sous_titre(img, texte, k):
    """Affiche le groupe de 4 mots en cours, avec le mot prononcé en jaune."""
    mots = texte.split()
    if not mots: return img
    i = min(int(k * len(mots)), len(mots) - 1)
    groupe = mots[i // 4 * 4:i // 4 * 4 + 4]
    taille = img.width // 17
    d, f = ImageDraw.Draw(img), police(taille)
    while d.textlength(" ".join(groupe), font=f) > img.width * 0.92:
        taille -= 2; f = police(taille)
    x = (img.width - d.textlength(" ".join(groupe), font=f)) / 2
    for j, m in enumerate(groupe):
        d.text((x, img.height * 0.76), m, font=f, fill="#ffd83d" if j == i % 4 else "white",
               stroke_width=taille // 9, stroke_fill="black")
        x += d.textlength(m + " ", font=f)
    return img

def ken_burns(img, W, H, k):
    z = 1.04 + 0.12 * k
    s = max(W / img.width, H / img.height) * z
    im = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x, y = int((im.width - W) * (0.3 + 0.4 * k)), (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))

def scene(sc, cfg, i):
    W, H = (1080, 1920) if cfg.get("format", "short") == "short" else (1920, 1080)
    if TEST: W, H = W // 4, H // 4
    tmp = Path("build") / f"s{i}"; tmp.mkdir(parents=True, exist_ok=True)
    texte = sc.get("texte", "")
    v = voix(texte, cfg.get("voix", "fr-FR-VivienneMultilingualNeural"), tmp / "v.mp3")
    duree = max(sc.get("duree", 5), len(v) / SR + 0.8)
    if TEST: duree = 0.25
    nb = round(duree * FPS); n = nb * SR // FPS
    son = ambiance(sc.get("ambiance"), n)
    a = v[:n - SR // 4] if not TEST else v
    if len(a):
        son *= 0.45
        son[SR // 4:SR // 4 + len(a)] += a
    ecrire_wav(tmp / "a.wav", son)
    if sc["type"] == "image":
        fond = Image.open(sc["image"]).convert("RGB")
        images = (ken_burns(fond, W, H, k / nb) for k in range(nb))
    else:
        script = sc.get("script", "scripts_3d/paysage.py")
        subprocess.run([sys.executable, script, json.dumps({**sc, "W": W // 2, "H": H // 2, "frames": nb,
                        "samples": 4 if TEST else sc.get("samples", 24), "out": str((tmp / "f").resolve())})], check=True)
        images = (Image.open(tmp / "f" / f"{k:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS) for k in range(nb))
    p = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", str(tmp / "a.wav"), "-c:v", "libx264", "-crf", "18",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", str(SR), "-shortest", f"build/scene_{i:02d}.mp4"],
                         stdin=subprocess.PIPE)
    for k, img in enumerate(images):
        parle = max(len(v) / SR, 0.1)
        t = k / FPS - 0.25
        if 0 <= t <= parle: img = sous_titre(img, texte, t / parle)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("Erreur ffmpeg")

def assembler(nom):
    liste = Path("build/liste.txt")
    liste.write_text("".join(f"file '{p.name}'\n" for p in sorted(Path("build").glob("scene_*.mp4"))))
    Path("out").mkdir(exist_ok=True)
    ff("-f", "concat", "-safe", "0", "-i", liste, "-c:v", "copy",
       "-af", "loudnorm=I=-15:TP=-1.5", "-c:a", "aac", "-ar", SR, f"out/{nom}.mp4")

if __name__ == "__main__":
    action, chemin = sys.argv[1], Path(sys.argv[2])
    cfg = json.loads(chemin.read_text(encoding="utf-8"))
    Path("build").mkdir(exist_ok=True)
    if action == "plan":
        print(json.dumps(list(range(len(cfg["scenes"])))))
    elif action == "scene":
        i = int(sys.argv[3]); scene(cfg["scenes"][i], cfg, i)
    elif action == "assembler":
        assembler(chemin.stem)
    else:
        for i, sc in enumerate(cfg["scenes"]): scene(sc, cfg, i)
        assembler(chemin.stem)
