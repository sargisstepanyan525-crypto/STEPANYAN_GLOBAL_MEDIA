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


def mountains():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # небо
        k = y / H
        d.line((0, y, W, y), fill=(int(20 + 90 * k), int(50 + 120 * k), int(110 + 110 * k)))
    layers = [
        ((105, 135, 180), [(0, 430), (170, 250), (330, 400), (520, 190), (700, 390), (900, 230), (1100, 400), (1280, 270)]),
        ((60, 90, 135), [(0, 520), (250, 370), (430, 500), (650, 330), (860, 510), (1080, 380), (1280, 500)]),
        ((25, 50, 80), [(0, 610), (200, 540), (450, 640), (750, 520), (1000, 630), (1280, 560)]),
    ]
    for color, ridge in layers:
        d.polygon(ridge + [(W, H), (0, H)], fill=color)
        if color[2] > 100:  # снежные вершины
            for (x0, y0), (x, y), (x1, y1) in zip(ridge, ridge[1:], ridge[2:]):
                if y < y0 and y < y1:
                    a, c = 55 / (y0 - y), 55 / (y1 - y)
                    d.polygon([(x, y), (x + (x1 - x) * c, y + 55), (x, y + 38),
                               (x + (x0 - x) * a, y + 55)], fill=(235, 242, 250))
    return img


def backgrounds():
    # свои фото: photo1.jpg, photo2.jpg ... в репозитории
    names = sorted(n for n in os.listdir(".")
                   if n.lower().startswith("photo") and n.lower().endswith((".jpg", ".jpeg", ".png")))
    photos = [ImageOps.fit(ImageOps.exif_transpose(Image.open(n)).convert("RGB"), (W, H))
              for n in names[:5]]
    return photos or [mountains()]


def table(data):
    """Прозрачный слой с таблицей погоды."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    now = datetime.now(timezone(timedelta(hours=4)))
    d.rounded_rectangle((30, 20, 1250, 660), 20, fill=(5, 20, 50, 165))
    d.text((50, 30), "SGM TV | Погода в Грузии", font=font(44, True), fill="white")
    d.text((50, 95), "Stepanyan Global Media · обновлено " + now.strftime("%d.%m.%Y %H:%M"),
           font=font(24), fill=(170, 200, 255))
    d.text((1236, 100), "Данные: MET Norway (CC BY 4.0)", font=font(20), fill=(170, 200, 255), anchor="ra")
    for i, ((city, _, _), w) in enumerate(zip(CITIES, data)):
        y = 145 + i * 51
        d.text((50, y), city, font=font(30, True), fill="white")
        d.text((340, y), f"{round(w['temperature_2m']):+d}°C", font=font(30, True), fill=(255, 215, 90))
        d.text((500, y), sky(w["weather_code"]), font=font(30), fill="white")
        d.text((970, y), f"ветер {round(w['wind_speed_10m'])} км/ч", font=font(26), fill=(190, 215, 255))
    return img


def ticker(data):
    text = " • ".join(
        f"{c[0]} {round(w['temperature_2m']):+d}°C, {sky(w['weather_code']).lower()}"
        for c, w in zip(CITIES, data))
    text = "SGM TV — Stepanyan Global Media • " + text + " • "
    f = font(28, True)
    img = Image.new("RGB", (int(f.getlength(text)), 52), (190, 30, 45))
    ImageDraw.Draw(img).text((0, 10), text, font=f, fill="white")
    return img


def animate(data, out):
    bgs, top, line = backgrounds(), table(data), ticker(data)
    rnd = random.Random(1)
    flakes = [(rnd.randrange(W), rnd.randrange(H), rnd.choice((1, 2)), rnd.uniform(0, 6.28))
              for _ in range(130)]
    cloud = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    cd = ImageDraw.Draw(cloud)
    for x, y in ((150, 120), (600, 60), (950, 170)):
        for dx, dy, r in ((0, 0, 50), (55, -18, 65), (120, 0, 48)):
            cd.ellipse((x + dx - r, y + dy - r * 0.6, x + dx + r, y + dy + r * 0.6), fill=(255, 255, 255, 120))
    cloud = cloud.filter(ImageFilter.GaussianBlur(9))
    total = FPS * SECONDS
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p", out],
        stdin=subprocess.PIPE)
    for f in range(total):
        t = f / total
        i, part = divmod(t * len(bgs), 1)
        i = int(i)
        frame = bgs[i].copy()
        if len(bgs) > 1 and part > 0.8:  # плавная смена фото
            frame = Image.blend(frame, bgs[(i + 1) % len(bgs)], (part - 0.8) * 5)
        shift = int(t * W)  # облака
        frame.paste(cloud, (shift, 0), cloud)
        frame.paste(cloud, (shift - W, 0), cloud)
        frame = frame.convert("RGBA")
        frame.alpha_composite(top)
        d = ImageDraw.Draw(frame, "RGBA")
        y = 145 + int(t * len(CITIES)) * 51  # подсветка города
        d.rounded_rectangle((38, y - 6, 1242, y + 42), 10, outline=(120, 200, 255, 255), width=3)
        frame = frame.convert("RGB")
        d = ImageDraw.Draw(frame, "RGBA")
        for x, y0, speed, phase in flakes:  # снег
            fx = (x + 18 * math.sin(6.283 * t * 3 + phase)) % W
            fy = (y0 + t * H * speed) % H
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


# Эфир с 09:00 до 03:00 по Грузии (время Тбилиси, UTC+4)
START, END = 9, 03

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
    (18, 23, "music"),
    (23, 24, "weather"),
    (24, 01, "film"),
    (02, 03, "music"),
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


def cut(source, name):
    """Режет видео на кусочки для эфира. Возвращает строки расписания."""
    fix = ("scale=1280:720:force_original_aspect_ratio=decrease,"
           "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25,format=yuv420p")
    index = f"site/ch/{name}.m3u8"
    done = subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", source,
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-map", "0:v:0", "-map", "0:a:0?" if has_sound(source) else "1:a",
        "-shortest", "-t", "1200", "-vf", fix,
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
    return cut("testcard.mp4", "test")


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
    weather = cut("site/meteo.mp4", "meteo")  # внутри уже есть заставка канала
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
