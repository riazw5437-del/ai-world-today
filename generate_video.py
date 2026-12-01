
import feedparser
from datetime import datetime, timezone

NEWS_URL = (
    "https://news.google.com/rss/search?"
    "q=OpenAI+OR+ChatGPT+OR+Gemini+OR+Anthropic+OR+Claude+OR+Grok"
    "&hl=en-US&gl=US&ceid=US:en"
)

def collect_news():
    feed = feedparser.parse(NEWS_URL)
    articles = []

    for entry in feed.entries[:8]:
        articles.append({
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "published": entry.get("published", "")
        })

    return articles

if __name__ == "__main__":
    news = collect_news()

    print("AI WORLD TODAY")
    print("Collected:", datetime.now(timezone.utc).isoformat())
    print()

    for number, article in enumerate(news, start=1):
        print(f"{number}. {article['title']}")
        print(article["link"])
        print()
