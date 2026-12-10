import time
import email.utils, html, itertools, json, math, os, random, re, shutil, struct, subprocess, urllib.request, wave
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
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
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=agent), timeout=30) as r:
                    series = json.load(r)["properties"]["timeseries"]
                break
            except Exception as error:
                if attempt == 2:
                    raise
                print("Погода: повтор", error)
                time.sleep(3)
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


def season(now=None):
    """Праздник или время года по дате (Грузия): что поздравить, нужен ли снег и гирлянда."""
    now = now or datetime.now(timezone(timedelta(hours=4)))
    m, dd = now.month, now.day
    out = {"greet": "", "say": "", "snow": m in (12, 1, 2), "garland": False}
    holidays = {
        (1, 7): ("С РОЖДЕСТВОМ ХРИСТОВЫМ!", "Редакция SGM TV поздравляет вас с Рождеством Христовым!"),
        (1, 8): ("С РОЖДЕСТВОМ ХРИСТОВЫМ!", "Редакция SGM TV поздравляет вас с Рождеством Христовым!"),
        (1, 19): ("С КРЕЩЕНИЕМ ГОСПОДНИМ!", "Редакция SGM TV поздравляет вас с Крещением Господним!"),
        (3, 3): ("С ДНЁМ МАТЕРИ!", "Редакция SGM TV поздравляет всех мам с Днём матери!"),
        (3, 8): ("С 8 МАРТА!", "Редакция SGM TV поздравляет всех женщин с восьмым марта!"),
        (4, 9): ("С ДНЁМ ЕДИНСТВА ГРУЗИИ!", "Редакция SGM TV поздравляет с Днём национального единства Грузии!"),
        (5, 9): ("С ДНЁМ ПОБЕДЫ!", "Редакция SGM TV поздравляет вас с Днём Победы!"),
        (5, 26): ("С ДНЁМ НЕЗАВИСИМОСТИ!", "Редакция SGM TV поздравляет вас с Днём независимости Грузии!"),
        (8, 28): ("С МАРИАМОБА!", "Редакция SGM TV поздравляет вас с праздником Мариамоба!"),
        (10, 14): ("С ДНЁМ СВЕТИЦХОВЕЛОБА!", "Редакция SGM TV поздравляет вас с праздником Светицховелоба!"),
        (11, 23): ("С ДНЁМ СВЯТОГО ГЕОРГИЯ!", "Редакция SGM TV поздравляет вас с Днём Святого Георгия!"),
    }
    # православная Пасха (юлианский расчёт + 13 дней)
    y = now.year
    a, b, c = y % 4, y % 7, y % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    easter = datetime(y, (d + e + 114) // 31, (d + e + 114) % 31 + 1) + timedelta(days=13)
    if (now.replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0) - easter).days in (-1, 0, 1):
        out["greet"], out["say"] = "ХРИСТОС ВОСКРЕС!", "Редакция SGM TV поздравляет вас со Светлой Пасхой! Христос воскрес!"
    elif m == 12 and dd >= 15:
        out.update(greet="С НАСТУПАЮЩИМ НОВЫМ ГОДОМ!", garland=True,
                   say="Редакция SGM TV поздравляет вас с наступающим Новым годом!")
    elif m == 1 and dd <= 6:
        out.update(greet="С НОВЫМ ГОДОМ!", garland=True,
                   say="Редакция SGM TV поздравляет вас с Новым годом! Счастья, здоровья и мира!")
    elif (m, dd) in holidays:
        out["greet"], out["say"] = holidays[(m, dd)]
        out["garland"] = m == 1
    return out


def festive(img, seed, garland, snow):
    """Снежинки и гирлянда поверх кадра (для праздников и зимы)."""
    d = ImageDraw.Draw(img, "RGBA")
    if snow:
        rnd = random.Random(seed)
        for _ in range(70):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice((2, 3, 4))
            d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, 200))
    if garland:
        colors = ((230, 40, 60), (255, 200, 60), (50, 200, 90), (70, 150, 255))
        for k, x in enumerate(range(10, W, 46)):
            y = 124 + int(9 * math.sin(k * 0.9))
            d.line((x, 117, x, y), fill=(40, 40, 40, 255), width=2)
            d.ellipse((x - 7, y, x + 7, y + 18), fill=colors[k % 4] + (255,))
    return img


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
    d.text((1250, 74), "Данные: MET Norway (CC BY 4.0)", font=font(17), fill=(165, 190, 235), anchor="rm")
    fest = season(now)
    if fest["greet"]:
        d.text((1250, 40), fest["greet"], font=font(26, True), fill=GOLD, anchor="rm")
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


# Эфир круглосуточно по Грузии (время Тбилиси, UTC+4)
START, END = 9, 33  # круглосуточно: 09:00 -> 09:00 следующего дня

# ==========================================================================
#  РАСПИСАНИЕ ПО ЧАСАМ (время Грузии)
#  (с какого часа, до какого часа, что показывать)
#    "music"   - музыкальные клипы
#    "weather" - погода
#  Новости SGM NEWS идут сами каждые NEWS_EVERY минут между роликами.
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
    (24, 27, "film"),      # ночь: 00:00-09:00
    (27, 28, "weather"),
    (28, 31, "music"),
    (31, 32, "weather"),
    (32, 33, "music"),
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
        "-force_key_frames", "expr:gte(t,n_forced*10)",
        "-c:a", "aac", "-ar", "44100", "-ac", "2",
        "-f", "hls", "-hls_time", "10", "-hls_playlist_type", "vod",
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

    state = {"bulletin": 0, "last": -10 ** 9}

    def news():
        """Выпуск новостей, если с прошлого прошло NEWS_EVERY минут."""
        if blocks.get("news") and clock - state["last"] >= NEWS_EVERY * 60:
            state["last"] = clock
            add(blocks["news"][state["bulletin"] % len(blocks["news"])], float("inf"))
            state["bulletin"] += 1

    for start, end, kind in SCHEDULE:
        until = (end - START) * 3600
        items = blocks.get(kind) or blocks.get("music") or blocks.get("weather") or [card]
        ads = blocks.get("ads") or []
        n = 0
        while clock < until:
            news()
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


# ==========================================================================
#  НОВОСТИ SGM NEWS: открытые источники, голос ИИ, заставка перед выпуском
#  Источники берутся из файла news.txt (строка: Название | ссылка на RSS)
# ==========================================================================
NEWS_PER = 2  # новостей в одном выпуске
NEWS_EVERY = 10  # выпуск новостей каждые столько минут эфира
NEWS_BULLETINS = 12  # сколько разных выпусков готовить
DEFAULT_FEEDS = [
    ("Служба новостей ООН", "https://news.un.org/feed/subscribe/ru/news/all/rss.xml"),
    ("Global Voices", "https://ru.globalvoices.org/feed/"),
]
AGENT = {"User-Agent": "SGM-TV/1.0 (news reader)"}


def read_feeds():
    feeds = []
    if os.path.exists("news.txt"):
        for row in open("news.txt", encoding="utf-8-sig"):
            parts = [p.strip() for p in row.split("|")]
            if len(parts) >= 2 and not row.startswith("#") and parts[1].startswith("http") \
                    and not parts[1].endswith("..."):
                feeds.append((parts[0], parts[1]))
    return feeds or DEFAULT_FEEDS


def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"(?i)(The post .*? appeared first on .*|Читать далее.*|Read more.*)$", "", text)
    return re.sub(r"\s+", " ", text).strip()


def short_text(text, limit=380):
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if out and len(out) + len(sentence) > limit:
            break
        out += (" " if out else "") + sentence
    return out[:limit + 80]


def russian(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("а" <= c.lower() <= "я" or c.lower() == "ё" for c in letters) / len(letters) > 0.6


def child(el, names):
    for c in el:
        if c.tag.split("}")[-1] in names and (c.text or "").strip():
            return c.text
    return ""


def when(text):
    try:
        return email.utils.parsedate_to_datetime(text).timestamp()
    except Exception:
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0


def fetch_news():
    """Свежие новости из всех источников: список словарей, источники вперемешку."""
    per_source = []
    for name, url in read_feeds():
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=25) as r:
                root = ET.fromstring(r.read())
        except Exception as error:
            print("Новости: лента не открылась:", name, error)
            continue
        items = []
        for el in root.iter():
            if el.tag.split("}")[-1] not in ("item", "entry"):
                continue
            title = clean(child(el, ("title",)))
            body = short_text(clean(child(el, ("description", "summary", "content", "encoded"))))
            if title and russian(title) and (not body or russian(body)):
                items.append({"source": name, "site": urlparse(url).netloc.replace("www.", ""),
                              "title": title, "text": "" if body.startswith(title) else body,
                              "time": when(child(el, ("pubDate", "published", "updated", "date")))})
        items.sort(key=lambda x: x["time"], reverse=True)
        per_source.append(items[:12])
    pool, seen = [], set()
    for group in itertools.zip_longest(*per_source):
        for item in group:
            if item and item["title"] not in seen:
                seen.add(item["title"])
                pool.append(item)
    return pool


def ensure_voice():
    """Нужен хотя бы один голос: нейросетевой (edge-tts) или запасной espeak-ng."""
    if shutil.which("espeak-ng") or shutil.which("edge-tts"):
        return True
    for cmd in (["sudo", "apt-get", "update", "-qq"], ["sudo", "apt-get", "install", "-y", "-qq", "espeak-ng"]):
        subprocess.run(cmd, capture_output=True)
    return bool(shutil.which("espeak-ng"))


VOICE = os.environ.get("SGM_VOICE", "ru-RU-DmitryNeural")  # или ru-RU-SvetlanaNeural (женский)


def say_text(text):
    """Подготовка текста для диктора: числа, знаки, пауза между заголовком и текстом."""
    text = text.replace("%", " процентов").replace("&", " и ").replace("№", "номер ")
    text = re.sub(r"\s+", " ", text)
    return text.replace(". ", ". ... ")


def speak(text, out):
    """Голос диктора. Сначала нейросеть (живой голос), если не вышло — espeak-ng.
    Пишет wav 44.1 кГц, возвращает длину в секундах."""
    text = say_text(text)
    open("say.txt", "w", encoding="utf-8").write(text)
    done = False
    if shutil.which("edge-tts"):
        for attempt in range(3):
            r = subprocess.run(["edge-tts", "--voice", VOICE, "--rate=-4%", "--file", "say.txt",
                                "--write-media", "say.mp3"], capture_output=True)
            if r.returncode == 0 and os.path.exists("say.mp3") and os.path.getsize("say.mp3") > 2000:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "say.mp3", "say.wav"], check=True)
                done = True
                break
            time.sleep(2)
        if not done:
            print("Голос: нейросеть недоступна, использую запасной")
    if not done:
        subprocess.run(["espeak-ng", "-v", "ru", "-s", "150", "-p", "45", "-f", "say.txt", "-w", "say.wav"],
                       check=True)
    if os.path.exists("say.mp3"):
        os.remove("say.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "say.wav",
                    "-af", "highpass=f=70,acompressor=threshold=0.1:ratio=3,loudnorm=I=-16:TP=-1.5",
                    "-ar", "44100", "-ac", "2", out], check=True)
    return (minutes(out) or 0) * 60


def wrap(d, text, f, width, lines):
    words, rows, row = text.split(), [], ""
    for w in words:
        if d.textlength((row + " " + w).strip(), font=f) <= width:
            row = (row + " " + w).strip()
        else:
            rows.append(row)
            row = w
    rows.append(row)
    if len(rows) > lines:
        rows = rows[:lines]
        rows[-1] = rows[-1].rstrip(" ,.;:") + "…"
    return rows


def slide(item, number, total, out):
    """Кадр новости в стиле телеканала: фон, плашка SGM NEWS, заголовок, нижняя треть с источником."""
    base = gradient().convert("RGBA")
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    d.rectangle((0, 0, W, H), fill=(20, 0, 8, 120))
    d.rectangle((0, 0, W, 112), fill=(8, 12, 36, 235))                 # верхняя панель
    d.rectangle((0, 112, W, 117), fill=GOLD + (255,))
    d.rectangle((40, 150, 50, 560), fill=(200, 30, 50, 255))          # красная полоса слева
    d.rounded_rectangle((40, 24, 300, 88), 12, fill=(200, 30, 50, 255))
    d.rectangle((0, 604, W, H), fill=(8, 12, 36, 245))                # нижняя треть
    d.rectangle((0, 604, W, 609), fill=GOLD + (255,))
    d.rounded_rectangle((40, 628, 250, 690), 10, fill=(200, 30, 50, 255))
    img = Image.alpha_composite(base, over).convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((170, 56), "SGM NEWS", font=font(34, True), fill="white", anchor="mm")
    now = datetime.now(timezone(timedelta(hours=4)))
    d.text((1240, 40), f"{now.day} {MONTHS[now.month - 1]}  ·  {now:%H:%M}", font=font(30, True),
           fill="white", anchor="rm")
    d.text((1240, 84), f"сюжет {number} из {total}", font=font(24), fill=(190, 208, 245), anchor="rm")
    fest = season()
    d.text((640, 56), fest["greet"] or "ГЛАВНОЕ", font=font(26 if len(fest["greet"]) < 24 else 22, True),
           fill=GOLD, anchor="mm")
    head = font(54, True)
    rows = wrap(d, item["title"], head, 1120, 4)
    y = 150
    for row in rows:
        d.text((76, y + 2), row, font=head, fill=(0, 0, 0))
        d.text((74, y), row, font=head, fill="white")
        y += 66
    if item["text"]:
        body = font(30)
        y += 14
        for row in wrap(d, item["text"], body, 1120, max(1, (590 - y) // 42)):
            d.text((76, y), row, font=body, fill=(215, 228, 252))
            y += 42
    d.text((145, 659), "ИСТОЧНИК", font=font(24, True), fill="white", anchor="mm")
    d.text((275, 659), f"{item['source']}  ·  {item['site']}", font=font(30, True), fill="white", anchor="lm")
    d.text((1240, 659), "SGM TV", font=font(30, True), fill=GOLD, anchor="rm")
    if fest["snow"] or fest["garland"]:
        festive(img, number * 7 + total, fest["garland"], fest["snow"])
    img.save(out)


def jingle(path):
    """Короткая мелодия заставки SGM NEWS (рисуется кодом, без чужих записей)."""
    rate, total = 44100, 6.0
    data = [0.0] * int(rate * total)
    for start, freq, length, amp in ((0.0, 523.25, 1.2, 0.30), (0.25, 659.25, 1.2, 0.30),
                                     (0.5, 783.99, 1.2, 0.30), (0.75, 1046.5, 1.6, 0.30),
                                     (2.4, 523.25, 3.2, 0.22), (2.4, 659.25, 3.2, 0.22),
                                     (2.4, 783.99, 3.2, 0.22), (2.4, 1046.5, 3.2, 0.2)):
        for i in range(int(rate * length)):
            t = i / rate
            env = min(1, t * 80) * math.exp(-t * (1.8 if length < 2 else 0.9))
            k = int(rate * start) + i
            if k < len(data):
                data[k] += amp * env * (math.sin(6.2832 * freq * t) + 0.3 * math.sin(12.5664 * freq * t))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in data))


def news_intro(out):
    """Заставка SGM NEWS, 6 секунд, со звуком."""
    jingle("jingle.wav")
    base = gradient()
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", "25", "-i", "-", "-i", "jingle.wav", "-t", "6", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "2", out],
        stdin=subprocess.PIPE)
    big, mid = font(170, True), font(44, True)
    for f in range(150):
        t = f / 25
        frame = base.copy()
        d = ImageDraw.Draw(frame, "RGBA")
        d.rectangle((0, 0, W, H), fill=(60, 0, 15, 120))
        for k in range(7):  # световые полосы
            x = ((t * 420 + k * 260) % (W + 600)) - 300
            d.polygon([(x, 0), (x + 90, 0), (x - 160, H), (x - 250, H)], fill=(255, 215, 90, 22))
        ease = lambda a: 1 - (1 - min(1, max(0, a))) ** 3
        sx = -500 + 500 * ease((t - 0.3) / 0.8)
        nx = 500 - 500 * ease((t - 0.6) / 0.8)
        d.text((W / 2 - 40 + sx, 300), "SGM", font=big, fill="white", anchor="rm")
        d.text((W / 2 + 40 + nx, 300), "NEWS", font=big, fill=GOLD, anchor="lm")
        width = int(620 * ease((t - 1.6) / 0.7))
        d.rectangle((W / 2 - width, 410, W / 2 + width, 418), fill=(200, 30, 50, 255))
        d.text((W / 2, 480), "НОВОСТИ ДНЯ", font=mid, fill=(255, 255, 255, int(255 * ease((t - 2.2) / 0.6))),
               anchor="mm")
        d.text((W / 2, 650), "Источники указываем в каждом сюжете", font=font(26),
               fill=(205, 220, 250, int(200 * ease((t - 2.6) / 0.6))), anchor="mm")
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg error (заставка новостей)")


def concat(files, out):
    open("parts.txt", "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "parts.txt",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-r", "25",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", out], check=True)


def build_news(count):
    """Выпуски новостей: список блоков эфира. Пустой список, если нет новостей или голоса."""
    try:
        pool = fetch_news()
        if not pool or not ensure_voice():
            print("Новости: пропускаю (нет новостей или голоса)")
            return []
        bulletins = min(count, max(1, math.ceil(len(pool) / NEWS_PER)))
        news_intro("news_intro.mp4")
        blocks = []
        for b in range(bulletins):
            parts = ["news_intro.mp4"]
            chosen = [pool[(b * NEWS_PER + j) % len(pool)] for j in range(min(NEWS_PER, len(pool)))]
            for j, item in enumerate(chosen):
                tag = f"n{b}_{j}"
                said = "Источник: " + item["source"] + ". " + item["title"] + ". " + item["text"]
                greet = season()["say"]
                if j == 0 and greet and b % 3 == 0:
                    said = greet + " " + said
                seconds = speak(said, tag + ".wav")
                slide(item, j + 1, len(chosen), tag + ".png")
                still(tag + ".png", ["-i", tag + ".wav"], tag + ".mp4", ["-t", f"{seconds + 1.0:.2f}"])
                parts.append(tag + ".mp4")
            concat(parts, f"bulletin{b}.mp4")
            block = cut(f"bulletin{b}.mp4", f"news{b}", badge=False)
            if block:
                blocks.append(block)
        return blocks
    except Exception as error:  # новости не должны ломать эфир
        print("Новости: ошибка, эфир идёт без них:", error)
        return []


HORIZON_HOURS = 4  # длина плейлиста; свежий собирается каждые 15 минут


def channel(now=None):
    """Эфир по расписанию SCHEDULE: погода, музыка, фильмы, реклама."""
    os.makedirs("site/ch", exist_ok=True)
    music, ads, films = read_list()
    music = local_music() + music
    ads = local_ads() + ads
    weather = cut("site/meteo.mp4", "meteo", badge=False) if os.path.exists("site/meteo.mp4") else []  # внутри уже есть заставка канала
    clips = [x for x in (cut(v[2], f"music{i}") for i, v in enumerate(music[:10])) if x]
    adverts = [x for x in (cut(v[2], f"ad{i}") for i, v in enumerate(ads[:5])) if x]
    short = [v for v in films if (minutes(v[2]) or 999) <= 20]
    movies = [x for x in (cut(v[2], f"film{i}") for i, v in enumerate(short[:3])) if x]

    news = build_news(NEWS_BULLETINS)
    blocks = {"weather": [weather] if weather else [], "music": clips, "film": movies, "ads": adverts, "news": news}

    # эфир начинается с того места, которое идёт по расписанию сейчас
    plan = day(blocks, testcard())
    now = now or datetime.now(timezone(timedelta(hours=4)))
    passed = (now.hour * 3600 + now.minute * 60 + now.second - START * 3600) % 86400
    first = next((i for i, p in enumerate(plan) if p[0] + p[1] > passed), 0)
    lines = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:11",
             "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:VOD"]
    total = 0.0
    for n, (_, length, rows, new) in enumerate((plan[first:] + plan[:first]) * 2):
        if total >= HORIZON_HOURS * 3600:
            break
        total += length
        if n and new:
            lines.append("#EXT-X-DISCONTINUITY")
        lines += rows
    lines.append("#EXT-X-ENDLIST")
    with open("site/live.m3u8", "w") as f:
        f.write("\n".join(lines) + "\n")


def make_logo(path):
    """Логотип SGM TV (прозрачный PNG) для наложения на эфир на сервере."""
    w, h = 300, 88
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(h):  # красный градиент плашки
        t = y / h
        d.line((0, y, w, y), fill=(int(216 - 70 * t), int(33 - 15 * t), int(58 - 25 * t), 255))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 18, fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1, 1, w - 2, h - 2), 18, outline=GOLD + (255,), width=4)
    f = font(50, True)
    a = d.textlength("SGM", font=f)
    b = d.textlength("TV", font=f)
    x = (w - (a + 16 + b)) / 2
    d.text((x + 2, h / 2 + 3), "SGM", font=f, fill=(0, 0, 0, 140), anchor="lm")
    d.text((x, h / 2 + 1), "SGM", font=f, fill="white", anchor="lm")
    d.text((x + a + 16, h / 2 + 1), "TV", font=f, fill=GOLD, anchor="lm")
    img.save(path)


OVERLAY = r'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>SGM TV overlay</title>
<style>
html,body{margin:0;width:1280px;height:720px;overflow:hidden;background:transparent;font-family:"Segoe UI","DejaVu Sans",Arial,sans-serif}
#logo{position:absolute;left:34px;top:26px;display:flex;align-items:center;height:70px;padding:0 26px;border-radius:16px;
 background:linear-gradient(135deg,#d8213a,#8f1226);border:3px solid #ffd75a;box-shadow:0 6px 24px rgba(0,0,0,.55);overflow:hidden}
#logo b{font-size:42px;letter-spacing:2px;color:#fff;text-shadow:0 2px 4px rgba(0,0,0,.5)}
#logo i{font-style:normal;font-size:42px;font-weight:800;letter-spacing:2px;color:#ffd75a;margin-left:12px;text-shadow:0 2px 4px rgba(0,0,0,.5)}
#logo:after{content:"";position:absolute;top:0;left:-80px;width:50px;height:100%;background:rgba(255,255,255,.35);transform:skewX(-20deg);animation:shine 6s infinite}
@keyframes shine{0%,70%{left:-80px}100%{left:340px}}
#clock{position:absolute;right:34px;top:26px;min-width:190px;padding:8px 22px;border-radius:16px;text-align:center;color:#fff;
 background:rgba(8,12,36,.82);border:2px solid #ffd75a;box-shadow:0 6px 24px rgba(0,0,0,.55)}
#time{font-size:44px;font-weight:700;line-height:1.05;letter-spacing:1px}
#time span{animation:blink 1s steps(2,start) infinite}
@keyframes blink{50%{opacity:.25}}
#date{font-size:17px;color:#cfe0ff}
#live{position:absolute;left:34px;bottom:70px;display:flex;align-items:center;padding:6px 16px;border-radius:10px;background:rgba(8,12,36,.82);color:#fff;font-weight:700;font-size:20px}
#live:before{content:"";width:12px;height:12px;border-radius:50%;background:#ff2a3d;margin-right:10px;animation:pulse 1.4s infinite}
@keyframes pulse{50%{opacity:.2}}
#bar{position:absolute;left:0;right:0;bottom:0;height:52px;background:rgba(8,12,36,.9);border-top:4px solid #ffd75a;overflow:hidden}
#bar .tag{position:absolute;left:0;top:0;height:100%;padding:0 22px;display:flex;align-items:center;background:#d8213a;color:#fff;font-weight:800;font-size:22px;z-index:2}
#bar .tag em{font-style:normal;color:#ffd75a;margin-left:8px}
#run{position:absolute;left:150px;top:0;line-height:52px;white-space:nowrap;color:#fff;font-size:23px;font-weight:600;animation:run 60s linear infinite}
@keyframes run{from{transform:translateX(1150px)}to{transform:translateX(-100%)}}
#greet{position:absolute;left:50%;top:30px;transform:translateX(-50%);padding:8px 26px;border-radius:14px;background:rgba(216,33,58,.9);color:#ffd75a;font-weight:800;font-size:24px;border:2px solid #ffd75a;display:none}
canvas{position:absolute;left:0;top:0}

/* ===== компактный режим (по умолчанию): логотип справа вверху + тонкая полоса внизу ===== */
#logo2,#strip{display:none}
html.compact #logo,html.compact #clock,html.compact #live,html.compact #bar,html.compact #greet,html.compact canvas{display:none!important}
html.compact #logo2{display:flex}
html.compact #strip{display:flex}
html{--a:#1e5aa8;--b:#0b2a57;--bd:#cfeeff;--tv:#bfe9ff}
html.t-ny{--a:#d4122f;--b:#7a0a1b;--bd:#ffd75a;--tv:#ffd75a}
html.t-spring{--a:#35a85f;--b:#176a3c;--bd:#ffd0e6;--tv:#ffe27a}
html.t-summer{--a:#ff9a1a;--b:#e04e17;--bd:#fff3a6;--tv:#fff3a6}
html.t-autumn{--a:#c0611f;--b:#7b300c;--bd:#ffd27a;--tv:#ffd27a}
#logo2{position:absolute;right:18px;top:12px;height:40px;align-items:center;padding:0 14px 0 10px;border-radius:12px;
 background:linear-gradient(135deg,var(--a),var(--b));border:2px solid var(--bd);box-shadow:0 3px 12px rgba(0,0,0,.5);overflow:visible}
#logo2 svg.ic{width:22px;height:22px;margin-right:7px;flex:none}
#logo2 b{font-size:25px;letter-spacing:1px;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.5);line-height:1}
#logo2 i{font-style:normal;font-size:25px;font-weight:800;letter-spacing:1px;color:var(--tv);margin-left:7px;text-shadow:0 1px 3px rgba(0,0,0,.5);line-height:1}
#hat{position:absolute;left:-12px;top:-17px;width:34px;display:none;transform:rotate(-14deg)}
html.t-ny #hat{display:block}
#lights{position:absolute;left:8px;right:8px;bottom:-7px;height:8px;display:none;justify-content:space-between}
html.t-ny #lights{display:flex}
#lights span{width:6px;height:6px;border-radius:50%;animation:tw 1.6s infinite}
#lights span:nth-child(4n+1){background:#ff3b4e}#lights span:nth-child(4n+2){background:#ffd75a;animation-delay:.4s}
#lights span:nth-child(4n+3){background:#46d36b;animation-delay:.8s}#lights span:nth-child(4n){background:#5aa9ff;animation-delay:1.2s}
@keyframes tw{50%{opacity:.25}}
#strip{position:absolute;left:0;right:0;bottom:0;height:34px;align-items:center;background:rgba(8,12,36,.72);border-top:2px solid var(--bd);color:#fff}
#sclock{flex:none;display:flex;align-items:baseline;gap:8px;padding:0 14px;height:100%;align-items:center;background:linear-gradient(135deg,var(--a),var(--b));font-weight:800;font-size:20px}
#sclock small{font-weight:600;font-size:13px;color:#e8f2ff}
#sclock span.c{animation:blink 1s steps(2,start) infinite}
#smsg{flex:1;text-align:center;font-size:17px;font-weight:600;letter-spacing:.3px;transition:opacity .6s;padding:0 12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
</style></head><body>
<canvas id="snow" width="1280" height="720"></canvas>
<div id="logo"><b>SGM</b><i>TV</i></div>
<div id="greet"></div>
<div id="clock"><div id="time">--<span>:</span>--</div><div id="date"></div></div>
<div id="live">ПРЯМОЙ ЭФИР</div>
<div id="bar"><div class="tag">SGM<em>TV</em></div>
<div id="run">СМОТРИТЕ SGM TV КРУГЛОСУТОЧНО &nbsp;&nbsp;★&nbsp;&nbsp; MINI MARKET · Ахалцихе, ул. Иадзе 2и · тел. +995 500 22 48 22 &nbsp;&nbsp;★&nbsp;&nbsp; НОВОСТИ, ПОГОДА, МУЗЫКА, ФИЛЬМЫ И ПРЯМЫЕ ЭФИРЫ &nbsp;&nbsp;★&nbsp;&nbsp; SGM TV · STEPANYAN GLOBAL MEDIA</div></div>
<div id="logo2"><svg id="hat" viewBox="0 0 40 34"><path d="M5 27C8 11 20 4 31 6 27 13 31 21 36 27Z" fill="#e0182d"/><rect x="2" y="24" width="36" height="8" rx="4" fill="#fff"/><circle cx="31" cy="6" r="4.5" fill="#fff"/></svg><span id="ic"></span><b>SGM</b><i>TV</i><div id="lights"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div></div>
<div id="strip"><div id="sclock"><span id="st">--<span class="c">:</span>--</span><small id="sd"></small></div><div id="smsg"></div></div>
<script>
var ICONS={
 winter:'<svg class="ic" viewBox="0 0 24 24"><g stroke="#fff" stroke-width="2" stroke-linecap="round" fill="none"><path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7"/><path d="M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5"/></g></svg>',
 spring:'<svg class="ic" viewBox="0 0 24 24"><g fill="#fff"><circle cx="12" cy="5" r="4"/><circle cx="19" cy="10" r="4"/><circle cx="16.5" cy="18.5" r="4"/><circle cx="7.5" cy="18.5" r="4"/><circle cx="5" cy="10" r="4"/></g><circle cx="12" cy="12" r="3.5" fill="#ffd75a"/></svg>',
 summer:'<svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5" fill="#fff"/><g stroke="#fff" stroke-width="2.2" stroke-linecap="round"><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/></g></svg>',
 autumn:'<svg class="ic" viewBox="0 0 24 24"><path d="M3 21C3 9 11 3 21 3c0 10-5 18-15 18" fill="#fff"/><path d="M3 21L14 10" stroke="#7b300c" stroke-width="1.6" fill="none"/></svg>'};
function qp(n){var m=location.search.match(new RegExp('[?&]'+n+'=([^&]*)'));return m?decodeURIComponent(m[1]):null}
function tb(){
  var d=new Date(new Date().toLocaleString('en-US',{timeZone:'Asia/Tbilisi'})),o=qp('date');
  if(o){var a=o.split('-');d.setFullYear(+a[0],+a[1]-1,+a[2])}
  return d;
}
function days(n){var a=n%100,b=n%10;return (a>10&&a<15)?'дней':b==1?'день':(b>1&&b<5)?'дня':'дней'}
function greeting(m,dd){
  if(m==12&&dd>=15)return 'С НАСТУПАЮЩИМ НОВЫМ ГОДОМ!';
  if(m==1&&dd<=6)return 'С НОВЫМ ГОДОМ!';
  if(m==1&&(dd==7||dd==8))return 'С РОЖДЕСТВОМ ХРИСТОВЫМ!';
  if(m==1&&dd==19)return 'С КРЕЩЕНИЕМ ГОСПОДНИМ!';
  if(m==3&&dd==3)return 'С ДНЁМ МАТЕРИ!';
  if(m==3&&dd==8)return 'С 8 МАРТА!';
  if(m==4&&dd==9)return 'С ДНЁМ ЕДИНСТВА ГРУЗИИ!';
  if(m==5&&dd==9)return 'С ДНЁМ ПОБЕДЫ!';
  if(m==5&&dd==26)return 'С ДНЁМ НЕЗАВИСИМОСТИ!';
  return '';
}
var msgs=[],mi=0;
function tick(){
  var d=tb(),m=d.getMonth()+1,dd=d.getDate(),p={};
  new Intl.DateTimeFormat('ru-RU',{timeZone:'Asia/Tbilisi',hour:'2-digit',minute:'2-digit',day:'numeric',month:'long',weekday:'long',hour12:false})
   .formatToParts(new Date()).forEach(function(x){p[x.type]=x.value});
  document.getElementById('time').innerHTML=p.hour+'<span>:</span>'+p.minute;
  document.getElementById('date').textContent=p.day+' '+p.month+', '+p.weekday;
  document.getElementById('st').innerHTML=p.hour+'<span class="c">:</span>'+p.minute;
  document.getElementById('sd').textContent=p.day+' '+p.month;
  var g=greeting(m,dd),e=document.getElementById('greet');e.style.display=g?'block':'none';e.textContent=g;
  window.winter=(m==12||m<=2);
  var ny=(m==12&&dd>=15)||(m==1&&dd<=8);
  var season=(m==12||m<=2)?'winter':m<=5?'spring':m<=8?'summer':'autumn';
  document.documentElement.className=(qp('full')!==null?'':'compact ')+(ny?'t-ny':'t-'+season);
  document.getElementById('ic').innerHTML=ny?ICONS.winter:ICONS[season];
  msgs=['ТЕСТОВЫЙ ЗАПУСК · ПРИНОСИМ ИЗВИНЕНИЯ ЗА НЕУДОБСТВА'];
  if(m==12){var left=32-dd;msgs.push(dd==31?'СЕГОДНЯ НОВОГОДНЯЯ НОЧЬ!':'ДО НОВОГО ГОДА ОСТАЛОСЬ '+left+' '+days(left).toUpperCase())}
  if(g)msgs.push(g);
}
tick();setInterval(tick,1000);
setInterval(function(){var e=document.getElementById('smsg');e.style.opacity=0;
  setTimeout(function(){mi=(mi+1)%msgs.length;e.textContent=msgs[mi]||'';e.style.opacity=1},600)},7000);
setTimeout(function(){document.getElementById('smsg').textContent=msgs[0]},50);
var cv=document.getElementById('snow'),cx=cv.getContext('2d'),fl=[];
for(var i=0;i<80;i++)fl.push({x:Math.random()*1280,y:Math.random()*720,r:1+Math.random()*2.5,s:.5+Math.random()*1.2,p:Math.random()*6});
function snow(){cx.clearRect(0,0,1280,720);
  if(window.winter){cx.fillStyle='rgba(255,255,255,.85)';
   fl.forEach(function(f){f.y+=f.s;f.p+=.02;f.x+=Math.sin(f.p)*.6;if(f.y>720){f.y=-5;f.x=Math.random()*1280}
    cx.beginPath();cx.arc(f.x,f.y,f.r,0,6.3);cx.fill()})}
  requestAnimationFrame(snow)}
snow();
</script></body></html>
'''


def playlist():
    with open("site/overlay.html", "w", encoding="utf-8") as f:
        f.write(OVERLAY)
    make_logo("site/logo.png")
    stamp = datetime.now().strftime("%Y%m%d%H%M")
    lines = ["#EXTM3U",
             '#EXTINF:-1 group-title="SGM TV",SGM TV',
             "http://145.241.170.22:8888/main/index.m3u8",
             '#EXTINF:-1 group-title="SGM TV",SGM TV (резерв)',
             BASE + "live.m3u8?v=" + stamp]
    for group, name, url in read_list()[2]:  # фильмы можно включить и отдельно
        lines += [f'#EXTINF:-1 group-title="{group}",{name}', url]
    with open("site/sgm.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    os.makedirs("site", exist_ok=True)
    try:
        animate(fetch(), "loop.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-stream_loop", "-1", "-i", "loop.mp4",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", "120", "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart",
            "site/meteo.mp4"], check=True)
    except Exception as error:  # нет погоды — эфир идёт без неё
        print("Погода: пропускаю выпуск:", error)
    if os.path.exists("site/meteo.mp4") and os.path.exists("promo.mp4"):
        try:
            add_intro("promo.mp4", "site/meteo.mp4")
        except subprocess.CalledProcessError:
            print("promo.mp4 не читается, эфир идёт без заставки")
    if os.path.exists("weather.png"):
        shutil.copy("weather.png", "site/weather.png")
    channel()
    playlist()


if __name__ == "__main__":
    main()
