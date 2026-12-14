
import asyncio
import os
import re
import subprocess
import textwrap
import json
import requests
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
    print("Collecting AI news from multiple sources...")

    sources = [
        (
            "Google News",
            "https://news.google.com/rss/search",
            {
                "q": "OpenAI OR ChatGPT OR Gemini OR Anthropic OR Claude OR Grok",
                "hl": "en-US",
                "gl": "US",
                "ceid": "US:en"
            }
        ),
        (
            "Google News AI research",
            "https://news.google.com/rss/search",
            {
                "q": "artificial intelligence OR AI models OR AI agents",
                "hl": "en-US",
                "gl": "US",
                "ceid": "US:en"
            }
        ),
        (
            "TechCrunch AI",
            "https://techcrunch.com/category/artificial-intelligence/feed/",
            None
        )
    ]

    articles = []
    seen = set()

    for name, url, params in sources:
        try:
            print(f"Checking {name}...")

            response = requests.get(
                url,
                params=params,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=25
            )
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            for entry in feed.entries:
                title = entry.get("title", "").strip()

                if title and title.lower() not in seen:
                    seen.add(title.lower())
                    articles.append(title)

                if len(articles) >= 6:
                    break

            print(f"{name}: {len(articles)} headlines collected.")

            if len(articles) >= 6:
                break

        except Exception as error:
            print(f"{name} unavailable: {error}")
            continue

    if not articles:
        raise RuntimeError("No AI news found. All news sources failed.")

    print(f"Successfully collected {len(articles)} headlines.")
    return articles
