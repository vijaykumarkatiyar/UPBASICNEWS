import hashlib
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
ROOT = Path(__file__).resolve().parent.parent
SEEN_PATH = ROOT / "data" / "seen_news.json"
TRACKING = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid", "ocid"}
HINDI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

def canonical_url(url):
    parsed = urlparse((url or "").strip())
    host = parsed.netloc.lower().removeprefix("www.")
    path = re.sub(r"/+", "/", parsed.path).rstrip("/") or "/"
    query = urlencode([(k, v) for k, v in parse_qsl(parsed.query) if k.lower() not in TRACKING])
    return urlunparse(((parsed.scheme or "https").lower(), host, path, "", query, ""))

def normalize_title(title):
    text = unicodedata.normalize("NFKC", title or "").translate(HINDI_DIGITS).lower()
    text = re.sub(r"\s+-\s+[^-]+$", "", text)
    text = re.sub(r"[^0-9a-z\u0900-\u097f ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def _numbers(text):
    return re.findall(r"\d+(?:\.\d+)?", text.translate(HINDI_DIGITS))

def is_near_duplicate(title, other, threshold=0.88):
    left = normalize_title(title)
    right = normalize_title(other)
    if not left or not right:
        return False
    if _numbers(left) != _numbers(right):
        return False
    if left == right:
        return True
    return SequenceMatcher(None, left, right).ratio() >= threshold

def item_key(item):
    basis = canonical_url(item.get("url") or item.get("link") or "") or normalize_title(item.get("title", ""))
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()

def dedup_items(items, seen_keys=None):
    seen = set(seen_keys or [])
    kept = []
    titles = []
    for item in items:
        key = item_key(item)
        title_key = "title:" + hashlib.sha256(normalize_title(item.get("title", "")).encode("utf-8")).hexdigest()
        if key in seen or title_key in seen:
            continue
        if any(is_near_duplicate(item.get("title", ""), title) for title in titles):
            continue
        item = dict(item)
        item["key"] = key
        item["seen_keys"] = [key, title_key]
        kept.append(item)
        titles.append(item.get("title", ""))
        seen.add(key)
        seen.add(title_key)
    return kept

def load_seen(path=None):
    path = Path(path) if path else SEEN_PATH
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    return list(data.get("seen_keys", [])) if isinstance(data, dict) else list(data)

def save_seen(seen_keys, path=None):
    path = Path(path) if path else SEEN_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    unique = list(dict.fromkeys(seen_keys))
    path.write_text(json.dumps({"seen_keys": unique}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return unique
