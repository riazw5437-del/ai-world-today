import asyncio
import os
import re
import subprocess
import textwrap
import base64
from datetime import datetime, timezone

import requests
import feedparser
import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUTPUT = "AI_World_Today.mp4"
AUDIO = "narration.mp3"
IMAGE = "presenter.png"
DRIVE_FOLDER_ID = "12hRGpnKyNjfWZm6R6JOBPjRoI3pA-TdE"
MAX_HEADLINES = 6
NEWS_TIMEOUT = 25


def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def collect_news():
    print("Collecting AI news from multiple sources...")
    sources = [
        (
            "Google News - AI companies",
            "https://news.google.com/rss/search",
            {"q": "OpenAI OR ChatGPT OR Gemini OR Anthropic OR Claude OR Grok",
             "hl": "en-US", "gl": "US", "ceid": "US:en"},
        ),
        (
            "Google News - AI research",
            "https://news.google.com/rss/search",
            {"q": "artificial intelligence OR AI models OR AI agents",
             "hl": "en-US", "gl": "US", "ceid": "US:en"},
        ),
        (
            "TechCrunch AI",
            "https://techcrunch.com/category/artificial-intelligence/feed/",
            None,
        ),
    ]

    articles = []
    seen = set()
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; AIWorldToday/1.0)"})

    for name, url, params in sources:
        try:
            print(f"Checking {name}...")
            response = session.get(url, params=params, timeout=NEWS_TIMEOUT)
            response.raise_for_status()
            feed = feedparser.parse(response.content)

            if feed.bozo and not feed.entries:
                raise RuntimeError(f"Feed parsing failed: {feed.bozo_exception}")

            added = 0
            for entry in feed.entries:
                title = re.sub(r"<[^>]+>", "", entry.get("title", "")).strip()
                normalized = title.casefold()
                if title and normalized not in seen:
                    seen.add(normalized)
                    articles.append(title)
                    added += 1
                if len(articles) >= MAX_HEADLINES:
                    break

            print(f"{name}: added {added} unique headlines.")
            if len(articles) >= MAX_HEADLINES:
                break
        except Exception as error:
            print(f"{name} unavailable; trying next source. Reason: {error}")

    if not articles:
        raise RuntimeError("No AI news headlines were collected from any configured source.")

    print(f"Collected {len(articles)} headlines.")
    return articles[:MAX_HEADLINES]


def make_script(articles):
    today = datetime.now().strftime("%A, %B %d")
    lines = [
        "Hello everyone! I'm Vicky, and this is your AI World Today news roundup, "
        "bringing you the latest developments from around the world. "
        "Let's get started with today's top AI stories.",
        f"Today is {today}.",
    ]
    for index, title in enumerate(articles[:MAX_HEADLINES], start=1):
        lines.append(f"Story {index}. {title}.")
    lines.append(
        "That is today's AI World Today roundup. I'm Vicky. "
        "Thank you for watching. Join us again for the latest developments in artificial intelligence."
    )
    return " ".join(lines)


async def make_voice(script):
    print("Generating English narration with Microsoft Edge text to speech...")
    voice = edge_tts.Communicate(
        script,
        voice="en-US-GuyNeural",
        rate="+5%",
        volume="+0%",
    )
    await voice.save(AUDIO)
    if not os.path.isfile(AUDIO) or os.path.getsize(AUDIO) < 1000:
        raise RuntimeError("Narration audio was not created correctly.")
    print(f"Audio created: {AUDIO} ({os.path.getsize(AUDIO)} bytes)")


def make_presenter_image(articles):
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), "#101B35")
    draw = ImageDraw.Draw(img)

    draw.text((65, 42), "AI WORLD TODAY", font=get_font(52), fill="#FFFFFF")
    draw.text((68, 112), "YOUR DAILY AI NEWS", font=get_font(26), fill="#58D5FF")
    draw.text((68, 155), datetime.now().strftime("%A, %d %B %Y"),
              font=get_font(19), fill="#B8C7E6")

    y = 220
    for index, title in enumerate(articles, start=1):
        draw.text((70, y), f"{index}.", font=get_font(24), fill="#58D5FF")
        wrapped = textwrap.wrap(title, width=57)
        for line in wrapped[:2]:
            draw.text((125, y), line, font=get_font(22), fill="#FFFFFF")
            y += 34
        y += 18
        if y > 630:
            break

    # Simple illustrated host used by the original project design.
    draw.ellipse((1010, 210, 1190, 390), fill="#E6B99A")
    draw.ellipse((1035, 265, 1055, 285), fill="#172033")
    draw.ellipse((1145, 265, 1165, 285), fill="#172033")
    draw.arc((1070, 285, 1135, 345), 0, 180, fill="#7B3434", width=5)
    draw.rounded_rectangle((970, 390, 1230, 690), radius=80, fill="#2774A8")
    draw.text((1005, 630), "AI HOST", font=get_font(25), fill="#FFFFFF")

    img.save(IMAGE, quality=95)
    if not os.path.isfile(IMAGE) or os.path.getsize(IMAGE) < 1000:
        raise RuntimeError("Presenter image was not created correctly.")
    print(f"Presenter image created: {IMAGE}")


def make_video():
    if not os.path.isfile(IMAGE) or not os.path.isfile(AUDIO):
        raise RuntimeError("Cannot render video: presenter image or narration is missing.")

    command = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "25", "-i", IMAGE,
        "-i", AUDIO,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "128k",
        "-pix_fmt", "yuv420p",
        "-vf", "scale=1280:720,format=yuv420p",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT,
    ]
    print("Rendering MP4 with FFmpeg...")
    subprocess.run(command, check=True)

    if not os.path.isfile(OUTPUT) or os.path.getsize(OUTPUT) < 10000:
        raise RuntimeError("FFmpeg did not create a valid MP4 video.")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", OUTPUT],
        check=True, capture_output=True, text=True,
    )
    duration = float(probe.stdout.strip())
    if duration <= 0:
        raise RuntimeError("Generated MP4 has an invalid duration.")

    print(f"Video verified: {OUTPUT}, duration {duration:.1f} seconds, "
          f"size {os.path.getsize(OUTPUT)} bytes")


def upload_to_drive():
    print("Uploading the newly generated MP4 to the configured Google Drive web app...")
    upload_url = os.environ.get("UPLOAD_WEB_APP_URL", "").strip()
    upload_secret = os.environ.get("UPLOAD_SECRET", "").strip()

    if not upload_url:
        raise RuntimeError("GitHub Actions secret UPLOAD_WEB_APP_URL is missing.")
    if not upload_secret:
        raise RuntimeError(
            "GitHub Actions secret UPLOAD_SECRET is empty or missing. "
            "Add its value in Repository Settings > Secrets and variables > Actions."
        )
    if not os.path.isfile(OUTPUT) or os.path.getsize(OUTPUT) < 10000:
        raise RuntimeError("Upload stopped: generated MP4 is missing or empty.")

    with open(OUTPUT, "rb") as video_file:
        encoded_video = base64.b64encode(video_file.read()).decode("ascii")

    payload = {
        "key": upload_secret,
        "video": encoded_video,
        "filename": OUTPUT,
        "folderId": DRIVE_FOLDER_ID,
    }

    response = requests.post(upload_url, json=payload, timeout=300)
    print("Google Drive web app HTTP status:", response.status_code)
    print("Google Drive web app response:", response.text[:2000])
    response.raise_for_status()

    if not response.text.strip().startswith("SUCCESS:"):
        raise RuntimeError("Google Drive did not confirm upload: " + response.text[:1000])

    print("Google Drive web app confirmed the upload.")


def main():
    print("=== AI World Today video job started ===")
    articles = collect_news()
    script = make_script(articles)
    print("Narration script prepared:")
    print(script)

    asyncio.run(make_voice(script))
    if not os.path.isfile(IMAGE):
        raise RuntimeError("The committed presenter.png file is missing from the repository.")
    print("Using the professional presenter image from the repository.")
    make_video()
    upload_to_drive()

    print("=== SUCCESS: video generated and upload confirmed ===")


if __name__ == "__main__":
    main()
