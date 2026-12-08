import json, os, shutil, subprocess, urllib.request
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont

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


def fetch():
    lat = ",".join(str(c[1]) for c in CITIES)
    lon = ",".join(str(c[2]) for c in CITIES)
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,weather_code,wind_speed_10m")
    with urllib.request.urlopen(url, timeout=30) as r:
        return [d["current"] for d in json.load(r)]


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)


def picture(data):
    img = Image.new("RGB", (1280, 720), (10, 30, 70))
    d = ImageDraw.Draw(img)
    now = datetime.now(timezone(timedelta(hours=4)))
    d.text((50, 30), "SGM TV  |  Погода в Грузии", font=font(44, True), fill="white")
    d.text((50, 95), "Stepanyan Global Media · обновлено " + now.strftime("%d.%m.%Y %H:%M"),
           font=font(24), fill=(170, 200, 255))
    for i, ((city, _, _), w) in enumerate(zip(CITIES, data)):
        y = 150 + i * 52
        if i == 0:
            d.rectangle((35, y - 6, 1245, y + 42), fill=(30, 70, 140))
        d.text((50, y), city, font=font(30, True), fill="white")
        d.text((340, y), f"{round(w['temperature_2m']):+d}°C", font=font(30, True), fill=(255, 215, 90))
        d.text((500, y), sky(w["weather_code"]), font=font(30), fill="white")
        d.text((970, y), f"ветер {round(w['wind_speed_10m'])} км/ч", font=font(26), fill=(170, 200, 255))
    d.text((50, 680), "Данные: Open-Meteo.com", font=font(20), fill=(170, 200, 255))
    img.save("weather.png")


def playlist():
    lines = ["#EXTM3U",
             '#EXTINF:-1 group-title="SGM TV",SGM Meteo',
             BASE + "meteo.mp4"]
    if os.path.exists("list.txt"):
        for row in open("list.txt", encoding="utf-8-sig"):
            parts = [p.strip() for p in row.split("|")]
            if len(parts) == 3 and not row.startswith("#") and parts[2].startswith("http"):
                group, name, url = parts
                lines += [f'#EXTINF:-1 group-title="{group}",{name}', url]
    with open("site/sgm.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    os.makedirs("site", exist_ok=True)
    picture(fetch())
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", "25", "-i", "weather.png",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", "120", "-c:v", "libx264", "-tune", "stillimage",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
        "site/meteo.mp4"], check=True)
    shutil.copy("weather.png", "site/weather.png")
    playlist()


if __name__ == "__main__":
    main()
