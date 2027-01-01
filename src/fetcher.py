import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
try:
    from .config import CONFIG
except ImportError:
    from config import CONFIG

def build_google_news_url(query, language="hi", country="IN"):
    return "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=" + language + "-" + country + "&gl=" + country + "&ceid=" + country + ":" + language

def _clean(value):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value or ""))).strip()

def _text(node, tag):
    child = node.find(tag)
    return _clean(child.text if child is not None else "")

def _date(value):
    try:
        parsed = parsedate_to_datetime(value)
    except Exception:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)

def parse_feed(xml_text, tag="", limit=None):
    root = ET.fromstring(xml_text)
    items = []
    for node in root.findall(".//item"):
        title = _text(node, "title")
        link = _text(node, "link")
        if not title or not link:
            continue
        source_node = node.find("source")
        source = _clean(source_node.text if source_node is not None else "")
        if source and title.endswith(" - " + source):
            title = title[:-(len(source) + 3)].strip()
        published = _date(_text(node, "pubDate"))
        description = _text(node, "description")
        items.append({"title": title, "link": link, "url": link, "description": description, "summary": description, "source": source, "tag": tag, "tags": [tag] if tag else [], "published": published, "published_at": published})
    return items[:limit] if limit else items

def fetch_feed(url, tag="", limit=None, timeout=20):
    request = Request(url, headers={"User-Agent": "UPBASICNEWS/1.0"})
    with urlopen(request, timeout=timeout) as response:
        return parse_feed(response.read(), tag=tag, limit=limit)

def fetch_all(config=None):
    config = config or CONFIG
    fetching = config.get("fetching", {})
    per_query = int(fetching.get("per_query_limit", 20))
    items = []
    for entry in config.get("search_queries", []):
        url = build_google_news_url(entry.get("query", ""), entry.get("language", "hi"), entry.get("country", "IN"))
        try:
            items.extend(fetch_feed(url, tag=entry.get("tag", ""), limit=per_query))
        except Exception as exc:
            print("Fetch failed:", entry.get("query", ""), exc)
    for feed in config.get("custom_rss_feeds", []):
        url = feed if isinstance(feed, str) else feed.get("url", "")
        tag = "" if isinstance(feed, str) else feed.get("tag", "")
        if url:
            try:
                items.extend(fetch_feed(url, tag=tag, limit=per_query))
            except Exception as exc:
                print("Fetch failed:", url, exc)
    max_age = int(fetching.get("max_age_days", 7))
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age)
    items = [item for item in items if not item.get("published") or item["published"] >= cutoff]
    return sorted(items, key=lambda item: item.get("published") or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
