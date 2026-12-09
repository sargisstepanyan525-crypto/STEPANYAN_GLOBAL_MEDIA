import json, math, os, random, shutil, subprocess, urllib.request
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = "https://sargisstepanyan525-crypto.github.io/STEPANYAN_GLOBAL_MEDIA/"

CITIES = [
    ("Ахалцихе", 41.64, 42.98), ("Тбилиси", 41.72, 44.79),
    ("Батуми", 41.64, 41.64), ("Кутаиси", 42.27, 42.70),
    ("Рустави", 41.55, 44.99), ("Гори", 41.98, 44.11),
    ("Боржоми", 41.84, 43.38), ("Телави", 41.92, 45.47),
    ("Зугдиди", 42.51, 41.87), ("Местиа", 43.05, 42.73),
]


def sky(code):
    if code == 0: return "Ясно"
    if code in (1, 2): return "Переменная облачность"
    if code == 3: return "Пасмурно"
    if code in (45, 48): return "Туман"
    if code in (71, 73, 75, 77, 85, 86): return "Снег"
    if code >= 95: return "Гроза"
    return "Дождь"


def code(symbol):
    """Значок MET Norway -> наш код погоды."""
    if "thunder" in symbol: return 95
    if "snow" in symbol or "sleet" in symbol: return 71
    if "rain" in symbol: return 61
    if "fog" in symbol: return 45
    if symbol.startswith("clearsky"): return 0
    if symbol.startswith(("fair", "partlycloudy")): return 2
    return 3


def fetch():
    # MET Norway (CC BY 4.0), коммерческое использование разрешено при указании источника
    agent = {"User-Agent": "SGM-TV/1.0 github.com/sargisstepanyan525-crypto/STEPANYAN_GLOBAL_MEDIA"}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for _, lat, lon in CITIES:
        url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat}&lon={lon}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=agent), timeout=30) as r:
            series = json.load(r)["properties"]["timeseries"]
        data = ([x for x in series if x["time"] <= now] or series[:1])[-1]["data"]
        out.append({
            "temperature_2m": data["instant"]["details"]["air_temperature"],
            "wind_speed_10m": data["instant"]["details"]["wind_speed"] * 3.6,
            "weather_code": code(data.get("next_1_hours", {}).get("summary", {}).get("symbol_code", "cloudy")),
        })
    return out


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)


FPS, SECONDS, W, H = 25, 20, 1280, 720


MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля",
          "августа", "сентября", "октября", "ноября", "декабря"]
GOLD = (255, 215, 90)


def gradient():
    corners = Image.new("RGB", (2, 2))
    for xy, c in (((0, 0), (10, 20, 62)), ((1, 0), (58, 22, 96)),
                  ((0, 1), (6, 66, 104)), ((1, 1), (22, 28, 84))):
        corners.putpixel(xy, c)
    img = corners.resize((W, H), Image.BICUBIC)
    sil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sil)
    d.polygon([(0, 560), (180, 470), (330, 540), (540, 430), (760, 540), (980, 450),
               (1150, 530), (1280, 480), (1280, H), (0, H)], fill=(8, 18, 50, 150))
    d.polygon([(0, 640), (260, 580), (520, 650), (820, 570), (1060, 640), (1280, 590),
               (1280, H), (0, H)], fill=(4, 10, 32, 190))
    return Image.alpha_composite(img.convert("RGBA"), sil).convert("RGB")


def backgrounds():
    # свои фото: photo1.jpg, photo2.jpg ... в репозитории
    names = sorted(n for n in os.listdir(".")
                   if n.lower().startswith("photo") and n.lower().endswith((".jpg", ".jpeg", ".png")))
    photos = [ImageOps.fit(ImageOps.exif_transpose(Image.open(n)).convert("RGB"), (W, H))
              for n in names[:5]]
    return photos or [gradient()]


def cloud_shape(d, cx, cy, s, color):
    for dx, dy, r in ((-0.45, 0.1, 0.4), (0.05, -0.15, 0.55), (0.55, 0.12, 0.38)):
        d.ellipse((cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s), fill=color)
    d.rounded_rectangle((cx - 0.85 * s, cy + 0.1 * s, cx + 0.93 * s, cy + 0.5 * s), int(0.2 * s), fill=color)


def sun_shape(d, cx, cy, s):
    for k in range(8):
        a = k * math.pi / 4
        d.line((cx + math.cos(a) * s * 0.72, cy + math.sin(a) * s * 0.72,
                cx + math.cos(a) * s * 0.98, cy + math.sin(a) * s * 0.98),
               fill=GOLD + (255,), width=max(3, int(s * 0.1)))
    d.ellipse((cx - s * 0.5, cy - s * 0.5, cx + s * 0.5, cy + s * 0.5), fill=GOLD + (255,))


def icon(d, code, cx, cy, s):
    white, grey = (245, 248, 255, 255), (190, 200, 220, 255)
    if code == 0:
        sun_shape(d, cx, cy, s)
    elif code == 2:
        sun_shape(d, cx - s * 0.35, cy - s * 0.3, s * 0.7)
        cloud_shape(d, cx + s * 0.1, cy + s * 0.15, s * 0.85, white)
    elif code == 45:
        for k in range(4):
            y = cy - s * 0.4 + k * s * 0.3
            d.rounded_rectangle((cx - s * (0.8 - 0.1 * (k % 2)), y, cx + s * (0.8 - 0.1 * (k % 2)), y + s * 0.13),
                                int(s * 0.06), fill=grey)
    else:
        cloud_shape(d, cx, cy - s * 0.2, s, grey if code in (3, 95) else white)
        if code == 61:
            for k in (-0.5, 0, 0.5):
                d.line((cx + k * s + s * 0.1, cy + s * 0.45, cx + k * s - s * 0.05, cy + s * 0.8),
                       fill=(90, 175, 255, 255), width=max(3, int(s * 0.1)))
        elif code == 71:
            for k in (-0.5, 0, 0.5):
                r = max(3, int(s * 0.09))
                d.ellipse((cx + k * s - r, cy + s * 0.62 - r, cx + k * s + r, cy + s * 0.62 + r), fill=white)
        elif code == 95:
            d.polygon([(cx + 0.1 * s, cy + 0.3 * s), (cx - 0.2 * s, cy + 0.75 * s), (cx, cy + 0.72 * s),
                       (cx - 0.1 * s, cy + 1.05 * s), (cx + 0.3 * s, cy + 0.6 * s), (cx + 0.1 * s, cy + 0.62 * s)],
                      fill=GOLD + (255,))


def fit(d, text, size, width, bold=False):
    while size > 12 and d.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def card(d, box, radius=24, alpha=40):
    d.rounded_rectangle(box, radius, fill=(255, 255, 255, alpha), outline=(255, 255, 255, 80), width=2)


CARDS = []


def table(data):
    """Прозрачный слой: шапка, большая карточка Ахалцихе и сетка городов."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    now = datetime.now(timezone(timedelta(hours=4)))
    d.rectangle((0, 0, W, H), fill=(0, 0, 20, 70))
    d.rounded_rectangle((30, 24, 215, 94), 16, fill=(200, 30, 50, 255), outline=GOLD + (255,), width=3)
    d.text((122, 60), "SGM", font=font(34, True), fill="white", anchor="rm")
    d.text((128, 60), "TV", font=font(34, True), fill=GOLD, anchor="lm")
    d.text((240, 46), "ПОГОДА В ГРУЗИИ", font=font(38, True), fill="white", anchor="lm")
    d.text((240, 80), f"{now.day} {MONTHS[now.month - 1]} {now.year}  ·  обновлено {now:%H:%M}",
           font=font(22), fill=(185, 210, 255), anchor="lm")
    d.text((1250, 60), "Данные: MET Norway (CC BY 4.0)", font=font(17), fill=(165, 190, 235), anchor="rm")
    # главная карточка: Ахалцихе
    (city, _, _), w = CITIES[0], data[0]
    card(d, (30, 120, 455, 650), 30, 46)
    d.text((60, 160), "НАШ ГОРОД", font=font(20, True), fill=GOLD, anchor="lm")
    d.text((60, 205), city, font=font(50, True), fill="white", anchor="lm")
    d.text((55, 330), f"{round(w['temperature_2m']):+d}°", font=font(130, True), fill=GOLD, anchor="lm")
    icon(d, w["weather_code"], 335, 450, 95)
    d.text((60, 500), sky(w["weather_code"]), font=fit(d, sky(w["weather_code"]), 36, 360, True), fill="white", anchor="lm")
    d.line((60, 540, 425, 540), fill=(255, 255, 255, 70), width=2)
    d.text((60, 585), f"Ветер {round(w['wind_speed_10m'])} км/ч", font=font(28), fill=(200, 220, 255), anchor="lm")
    # остальные города
    CARDS.clear()
    cw, ch = 248, 166
    for i in range(1, len(CITIES)):
        col, row = (i - 1) % 3, (i - 1) // 3
        x0, y0 = 475 + col * (cw + 15), 120 + row * (ch + 16)
        CARDS.append((x0, y0, x0 + cw, y0 + ch))
        (city, _, _), w = CITIES[i], data[i]
        card(d, (x0, y0, x0 + cw, y0 + ch))
        d.text((x0 + 20, y0 + 30), city, font=fit(d, city, 28, cw - 40, True), fill="white", anchor="lm")
        d.text((x0 + 18, y0 + 88), f"{round(w['temperature_2m']):+d}°", font=font(56, True), fill=GOLD, anchor="lm")
        icon(d, w["weather_code"], x0 + cw - 58, y0 + 82, 34)
        text = sky(w["weather_code"])
        d.text((x0 + 20, y0 + 138), text, font=fit(d, text, 20, cw - 40), fill=(215, 228, 255), anchor="lm")
    return img


def ticker(data):
    sep = "   ◆   "
    text = "SGM TV" + sep + sep.join(
        f"{c[0]} {round(w['temperature_2m']):+d}°C, {sky(w['weather_code']).lower()}"
        for c, w in zip(CITIES, data)) + sep
    f = font(26, True)
    img = Image.new("RGB", (int(f.getlength(text)), 52), (12, 18, 48))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.width, 3), fill=GOLD)
    d.text((0, 28), text, font=f, fill="white", anchor="lm")
    return img


def animate(data, out):
    bgs, top, line = backgrounds(), table(data), ticker(data)
    rnd = random.Random(1)
    flakes = [(rnd.randrange(W), rnd.randrange(H), rnd.choice((1, 2)), rnd.uniform(0, 6.28))
              for _ in range(110)]
    glow = Image.new("RGBA", (3 * W, H), (0, 0, 0, 0))  # без шва: рисуем три копии и берём среднюю
    gd = ImageDraw.Draw(glow)
    for x, y, r, c in ((180, 140, 150, (255, 190, 80, 60)), (620, 560, 190, (255, 60, 150, 50)),
                       (1000, 180, 170, (60, 200, 255, 60)), (1250, 520, 140, (255, 190, 80, 50))):
        for k in range(3):
            gd.ellipse((x + k * W - r, y - r, x + k * W + r, y + r), fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(60)).crop((W, 0, 2 * W, H))
    total = FPS * SECONDS
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-crf", "26", "-pix_fmt", "yuv420p", out],
        stdin=subprocess.PIPE)
    for f in range(total):
        t = f / total
        i, part = divmod(t * len(bgs), 1)
        i = int(i)
        frame = bgs[i].copy()
        if len(bgs) > 1 and part > 0.8:  # плавная смена фото
            frame = Image.blend(frame, bgs[(i + 1) % len(bgs)], (part - 0.8) * 5)
        frame = frame.convert("RGBA")
        shift = int(t * W)  # плывущее свечение
        frame.alpha_composite(glow, (shift, 0), (0, 0, W - shift, H))
        frame.alpha_composite(glow, (0, 0), (W - shift, 0, W, H))
        frame.alpha_composite(top)
        d = ImageDraw.Draw(frame, "RGBA")
        x0, y0, x1, y1 = CARDS[int(t * SECONDS / 2) % len(CARDS)]  # подсветка города
        pulse = 150 + int(90 * math.sin(t * SECONDS * 3))
        d.rounded_rectangle((x0, y0, x1, y1), 24, outline=GOLD + (pulse,), width=4)
        frame = frame.convert("RGB")
        d = ImageDraw.Draw(frame, "RGBA")
        for x, y, speed, phase in flakes:  # снег
            fx = (x + 18 * math.sin(6.283 * t * 3 + phase)) % W
            fy = (y + t * H * speed) % H
            d.ellipse((fx, fy, fx + speed + 2, fy + speed + 2), fill=(255, 255, 255, 190))
        x = -int(t * line.width)  # бегущая строка
        while x < W:
            frame.paste(line, (x, 668))
            x += line.width
        if f == 100:
            frame.save("weather.png")
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg error")


def add_intro(promo, video):
    """Ставит заставку канала перед погодой."""
    fix = ("scale=1280:720:force_original_aspect_ratio=decrease,"
           "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25,format=yuv420p")
    sound = "aformat=sample_rates=44100:channel_layouts=stereo"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", promo, "-i", video,
        "-filter_complex",
        f"[0:v]{fix}[v0];[1:v]{fix}[v1];[0:a]{sound}[a0];[1:a]{sound}[a1];"
        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "28",
        "-c:a", "aac", "-movflags", "+faststart", "intro.mp4"], check=True)
    shutil.move("intro.mp4", video)


# Эфир с 09:00 до 00:00 по Грузии (время Тбилиси, UTC+4)
START, END = 9, 24

# ==========================================================================
#  РАСПИСАНИЕ ПО ЧАСАМ (время Грузии)
#  (с какого часа, до какого часа, что показывать)
#    "music"   - музыкальные клипы
#    "weather" - погода
#    "film"    - фильмы (короткие, до 20 минут)
#  Часы должны идти подряд без дыр, от START до END.
#  Если фильмов нет, вместо них идёт музыка, а если нет музыки - погода.
#  После клипа или фильма показывается реклама (если она есть).
# ==========================================================================
SCHEDULE = [
    (9, 12, "music"),
    (12, 13, "weather"),
    (13, 15, "film"),
    (15, 18, "music"),
    (18, 19, "weather"),
    (19, 22, "film"),
    (22, 24, "music"),
]


def read_list():
    found = {"music": [], "ads": [], "films": []}
    if os.path.exists("list.txt"):
        for row in open("list.txt", encoding="utf-8-sig"):
            parts = [p.strip() for p in row.split("|")]
            if len(parts) == 3 and not row.startswith("#") and parts[2].startswith("http") and not parts[2].endswith("..."):
                group = parts[0].lower()
                kind = "ads" if group == "реклама" else "films" if group.startswith("фильм") else "music"
                found[kind].append(parts)
    return found["music"], found["ads"], found["films"]


def minutes(source):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", source], capture_output=True, text=True)
    try:
        return float(r.stdout) / 60
    except ValueError:
        return None


def logo():
    """Маленький значок SGM TV для угла экрана."""
    img = Image.new("RGBA", (150, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, 147, 49), 12, fill=(200, 30, 50, 215), outline=GOLD + (230,), width=2)
    d.text((72, 26), "SGM", font=font(24, True), fill="white", anchor="rm")
    d.text((77, 26), "TV", font=font(24, True), fill=GOLD, anchor="lm")
    img.save("logo.png")


def cut(source, name, badge=True):
    """Режет видео на кусочки для эфира. Возвращает строки расписания."""
    fix = ("scale=1280:720:force_original_aspect_ratio=decrease,"
           "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25,format=yuv420p")
    if badge:
        logo()
        fix = "[0:v]" + fix + "[b];[b][2:v]overlay=W-w-24:20,format=yuv420p[v]"
    index = f"site/ch/{name}.m3u8"
    done = subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", source,
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"] + (["-i", "logo.png"] if badge else []) + [
        "-map", "[v]" if badge else "0:v:0", "-map", "0:a:0?" if has_sound(source) else "1:a",
        "-shortest", "-t", "1200"] + (["-filter_complex", fix] if badge else ["-vf", fix]) + [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
        "-force_key_frames", "expr:gte(t,n_forced*6)",
        "-c:a", "aac", "-ar", "44100", "-ac", "2",
        "-f", "hls", "-hls_time", "6", "-hls_playlist_type", "vod",
        "-hls_segment_filename", f"site/ch/{name}_%03d.ts", index])
    if done.returncode != 0:
        print("Не удалось открыть видео, пропускаю:", source)
        return []
    rows = open(index).read().splitlines()
    out = []
    for i, row in enumerate(rows):
        if row.startswith("#EXTINF"):
            out += [row, "ch/" + rows[i + 1]]
    return out


def has_sound(source):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a",
                        "-show_entries", "stream=index", "-of", "csv=p=0", source],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def testcard():
    """Ночная таблица: цветные полосы и сигнал."""
    img = Image.new("RGB", (1280, 720))
    d = ImageDraw.Draw(img)
    colors = [(192, 192, 192), (192, 192, 0), (0, 192, 192), (0, 192, 0),
              (192, 0, 192), (192, 0, 0), (0, 0, 192)]
    for i, color in enumerate(colors):
        d.rectangle((i * 1280 // 7, 0, (i + 1) * 1280 // 7, 720), fill=color)
    d.rectangle((240, 260, 1040, 470), fill="black")
    for text, size, y in (("SGM TV", 80, 320), ("Эфир с 09:00 до 00:00", 40, 420)):
        d.text((640, y), text, font=font(size, True), fill="white", anchor="mm")
    img.save("testcard.png")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", "25", "-i", "testcard.png",
        "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=44100",
        "-t", "60", "-af", "volume=0.5", "-pix_fmt", "yuv420p",
        "-c:v", "libx264", "-c:a", "aac", "-ac", "2", "testcard.mp4"], check=True)
    return cut("testcard.mp4", "test", badge=False)


def pieces(block):
    """Кусочки блока: (длина, строки)."""
    out = []
    for i, row in enumerate(block):
        if row.startswith("#EXTINF"):
            out.append((float(row[8:].rstrip(",")), [row, block[i + 1]]))
    return out


def day(blocks, card):
    """Сутки, начиная с START: программа по SCHEDULE, потом ночные полосы."""
    plan, clock = [], 0.0

    def add(block, until):
        nonlocal clock
        for j, (length, rows) in enumerate(pieces(block)):
            if clock >= until:
                break
            plan.append((clock, length, rows, j == 0))
            clock += length

    for start, end, kind in SCHEDULE:
        until = (end - START) * 3600
        items = blocks.get(kind) or blocks.get("music") or blocks["weather"]
        ads = blocks.get("ads") or []
        n = 0
        while clock < until:
            add(items[n % len(items)], until)
            if kind != "weather" and ads and clock < until:
                add(ads[n % len(ads)], until)
            n += 1
    while clock < 24 * 3600:  # ночь: цветные полосы
        add(card, 24 * 3600)
    return plan


def own_files(start, kinds):
    return sorted(n for n in os.listdir(".")
                  if n.lower().startswith(start) and n.lower().endswith(kinds))


def still(picture_file, sound, out, extra):
    """Делает видео из картинки и звука."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-loop", "1", "-framerate", "25", "-i", picture_file] + sound + extra +
                   ["-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "2", out])


def local_music():
    """music1.mp3, music2.mp3 ... -> клип с названием канала."""
    out = []
    for i, name in enumerate(own_files("music", (".mp3", ".m4a"))[:10]):
        img = backgrounds()[i % len(backgrounds())].copy()
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((0, 540, 1280, 660), fill=(5, 20, 50, 200))
        d.text((640, 600), "SGM TV • Музыка", font=font(52, True), fill="white", anchor="mm")
        img.save("music.png")
        long = minutes(name)
        if long:
            still("music.png", ["-i", name], f"music{i}.mp4", ["-t", str(min(long, 10) * 60)])
            out.append(["Музыка", name, f"music{i}.mp4"])
    return out


def local_ads():
    """reklama1.jpg (10 секунд) или reklama1.mp4."""
    out = []
    for i, name in enumerate(own_files("reklama", (".jpg", ".jpeg", ".png", ".mp4"))[:5]):
        if name.lower().endswith(".mp4"):
            out.append(["Реклама", name, name])
            continue
        photo = ImageOps.exif_transpose(Image.open(name)).convert("RGB")
        ImageOps.pad(photo, (1280, 720), color="black").save("ad.png")
        still("ad.png", ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"], f"ad{i}.mp4", ["-t", "10"])
        out.append(["Реклама", name, f"ad{i}.mp4"])
    return out


def channel(now=None):
    """Эфир по расписанию SCHEDULE: погода, музыка, фильмы, реклама."""
    os.makedirs("site/ch", exist_ok=True)
    music, ads, films = read_list()
    music = local_music() + music
    ads = local_ads() + ads
    weather = cut("site/meteo.mp4", "meteo", badge=False)  # внутри уже есть заставка канала
    clips = [x for x in (cut(v[2], f"music{i}") for i, v in enumerate(music[:10])) if x]
    adverts = [x for x in (cut(v[2], f"ad{i}") for i, v in enumerate(ads[:5])) if x]
    short = [v for v in films if (minutes(v[2]) or 999) <= 20]
    movies = [x for x in (cut(v[2], f"film{i}") for i, v in enumerate(short[:3])) if x]

    if not weather:
        raise SystemExit("не удалось собрать погоду")
    blocks = {"weather": [weather], "music": clips, "film": movies, "ads": adverts}

    # эфир начинается с того места, которое идёт по расписанию сейчас
    plan = day(blocks, testcard())
    now = now or datetime.now(timezone(timedelta(hours=4)))
    passed = (now.hour * 3600 + now.minute * 60 + now.second - START * 3600) % 86400
    first = next((i for i, p in enumerate(plan) if p[0] + p[1] > passed), 0)
    lines = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:7",
             "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:VOD"]
    for n, (_, _, rows, new) in enumerate((plan[first:] + plan[:first]) * 2):
        if n and new:
            lines.append("#EXT-X-DISCONTINUITY")
        lines += rows
    lines.append("#EXT-X-ENDLIST")
    with open("site/live.m3u8", "w") as f:
        f.write("\n".join(lines) + "\n")


def playlist():
    stamp = datetime.now().strftime("%Y%m%d%H%M")
    lines = ["#EXTM3U",
             '#EXTINF:-1 group-title="SGM TV",SGM TV',
             BASE + "live.m3u8?v=" + stamp]
    for group, name, url in read_list()[2]:  # фильмы можно включить и отдельно
        lines += [f'#EXTINF:-1 group-title="{group}",{name}', url]
    with open("site/sgm.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    os.makedirs("site", exist_ok=True)
    animate(fetch(), "loop.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-stream_loop", "-1", "-i", "loop.mp4",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", "120", "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart",
        "site/meteo.mp4"], check=True)
    if os.path.exists("promo.mp4"):
        try:
            add_intro("promo.mp4", "site/meteo.mp4")
        except subprocess.CalledProcessError:
            print("promo.mp4 не читается, эфир идёт без заставки")
    shutil.copy("weather.png", "site/weather.png")
    channel()
    playlist()


if __name__ == "__main__":
    main()
