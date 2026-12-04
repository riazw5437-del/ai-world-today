
import asyncio
import os
import re
import subprocess
import textwrap
import json
from datetime import datetime

import feedparser
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

NEWS_URL = (
    "https://news.google.com/rss/search?"
    "q=OpenAI+OR+ChatGPT+OR+Gemini+OR+Anthropic+OR+Claude+OR+Grok"
    "&hl=en-US&gl=US&ceid=US:en"
)

OUTPUT = "AI_World_Today.mp4"
AUDIO = "narration.mp3"
IMAGE = "presenter.png"
DRIVE_FOLDER_ID = "12hRGpnKyNjfWZm6R6JOBPjRoI3pA-TdE"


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
    feed = feedparser.parse(NEWS_URL)
    articles = []

    for entry in feed.entries[:6]:
        title = re.sub(r"<[^>]+>", "", entry.get("title", "")).strip()
        if title:
            articles.append(title)

    if not articles:
        raise RuntimeError("No AI news headlines were found.")

    return articles


def make_script(articles):
    lines = [
        "Welcome to AI World Today.",
        "Here are the latest artificial intelligence headlines."
    ]

    for index, title in enumerate(articles, start=1):
        lines.append(f"News number {index}. {title}.")

    lines.append(
        "That is your AI news update. Follow AI World Today for more."
    )
    return " ".join(lines)


async def make_voice(script):
    voice = edge_tts.Communicate(
        script,
        voice="en-US-GuyNeural",
        rate="+0%"
    )
    await voice.save(AUDIO)


def make_presenter_image(articles):
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), "#101B35")
    draw = ImageDraw.Draw(img)

    draw.text((65, 45), "AI WORLD TODAY",
              font=get_font(52), fill="#FFFFFF")
    draw.text((65, 115), "YOUR DAILY AI NEWS",
              font=get_font(25), fill="#58D5FF")

    y = 190
    for index, title in enumerate(articles, start=1):
        draw.text((70, y), f"{index}.", font=get_font(25),
                  fill="#58D5FF")
        wrapped = textwrap.wrap(title, width=52)
        for line in wrapped[:2]:
            draw.text((125, y), line, font=get_font(22),
                      fill="#FFFFFF")
            y += 34
        y += 18
        if y > 600:
            break

    draw.ellipse((1010, 210, 1190, 390), fill="#E6B99A")
    draw.ellipse((1035, 265, 1055, 285), fill="#172033")
    draw.ellipse((1145, 265, 1165, 285), fill="#172033")
    draw.arc((1070, 285, 1135, 345), 0, 180,
             fill="#7B3434", width=5)
    draw.rounded_rectangle((970, 390, 1230, 690),
                           radius=80, fill="#2774A8")
    draw.text((1005, 630), "AI HOST",
              font=get_font(25), fill="#FFFFFF")

    img.save(IMAGE)


def make_video():
    command = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", IMAGE,
        "-i", AUDIO,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "128k",
        "-pix_fmt", "yuv420p",
                "-shortest",
        "-vf", "scale=1280:720",
        "-movflags", "+faststart",
        OUTPUT
    ]
    subprocess.run(command, check=True)


def upload_to_drive():
    print("Connecting to Google Drive...")

    key_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not key_json:
        raise RuntimeError("Google service account secret is missing.")

    credentials_info = json.loads(key_json)
    credentials = service_account.Credentials.from_service_account_info(
        credentials_info,
        scopes=["https://www.googleapis.com/auth/drive"]
    )

    drive = build("drive", "v3", credentials=credentials)

    metadata = {
        "name": OUTPUT,
        "parents": [DRIVE_FOLDER_ID]
    }

    media = MediaFileUpload(
        OUTPUT,
        mimetype="video/mp4",
        resumable=True
    )

    result = drive.files().create(
        body=metadata,
        media_body=media,
        fields="id,name,webViewLink",
        supportsAllDrives=True
    ).execute()

    print("Drive upload successful:", result.get("webViewLink"))


def main():
    print("Collecting AI news...")
    articles = collect_news()

    print("Preparing narration...")
    script = make_script(articles)
    print(script)

    print("Generating voice...")
    asyncio.run(make_voice(script))

    print("Creating presenter image...")
    make_presenter_image(articles)

    print("Creating video...")
    make_video()

    print("Video created:", OUTPUT)

    print("Uploading video to Google Drive...")
   
import os
import base64
import requests

def upload_to_drive():
    video_path = "AI_World_Today.mp4"

    with open(video_path, "rb") as video_file:
        encoded_video = base64.b64encode(video_file.read()).decode("utf-8")

    payload = {
        "key": os.environ["UPLOAD_SECRET"],
        "video": encoded_video
    }

    response = requests.post(
        os.environ["UPLOAD_WEB_APP_URL"],
        json=payload,
        timeout=300
    )

    print("Google Drive response:", response.text)
    response.raise_for_status()

    if not response.text.startswith("SUCCESS:"):
        raise RuntimeError("Google Drive upload failed: " + response.text)

    print("Video uploaded successfully to Google Drive.")



if __name__ == "__main__":
    main()
