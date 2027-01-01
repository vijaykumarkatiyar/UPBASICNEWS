import base64
import html
import json
import os
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
try:
    from .config import CONFIG
except ImportError:
    from config import CONFIG

def clamp_date(value, now=None):
    now = now or datetime.now(timezone.utc)
    if value is None:
        return now
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    value = value.astimezone(timezone.utc)
    if value > now:
        return now
    if value < now - timedelta(days=30):
        return now - timedelta(days=30)
    return value

def build_content(item):
    summary = html.escape(item.get("summary") or item.get("description") or "")
    source = html.escape(item.get("source") or "मूल स्रोत")
    link = html.escape(item.get("url") or item.get("link") or "", quote=True)
    parts = []
    if summary:
        parts.append("<p>" + summary + "</p>")
    parts.append('<p>स्रोत: <a href="' + link + '" target="_blank" rel="noopener noreferrer">' + source + "</a></p>")
    parts.append('<p><a href="' + link + '" target="_blank" rel="noopener noreferrer">पूरी खबर मूल स्रोत पर पढ़ें</a></p>')
    return "\n".join(parts)

class WordPressClient:
    def __init__(self, config=None):
        config = config or CONFIG
        wp = dict(config.get("wordpress", {}))
        self.site_url = os.getenv("WP_SITE_URL", wp.get("site_url", "https://nipunup.com/blog")).rstrip("/")
        self.username = os.getenv("WP_USERNAME", wp.get("username", ""))
        self.app_password = os.getenv("WP_APP_PASSWORD", wp.get("app_password", ""))
        self.post_status = os.getenv("WP_POST_STATUS", wp.get("post_status", "draft"))
        self.category_name = wp.get("category_name", "उत्तर प्रदेश")
        self.default_tags = list(wp.get("tags", []))
        self.api = self.site_url + "/wp-json/wp/v2"
    def _request(self, path, method="GET", payload=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(self.api + path, data=data, method=method)
        request.add_header("Content-Type", "application/json")
        request.add_header('User-Agent','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36')
        request.add_header('Accept','application/json')
        if self.username and self.app_password:
            token = base64.b64encode((self.username + ":" + self.app_password).encode("utf-8")).decode("ascii")
            request.add_header("Authorization", "Basic " + token)
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8") or "{}")
        except HTTPError as exc:
            raise RuntimeError("WordPress API " + str(exc.code) + ": " + exc.read().decode("utf-8", "replace")) from exc
    def _term_id(self, endpoint, name):
        if not name:
            return None
        found = self._request("/" + endpoint + "?search=" + quote(name) + "&per_page=100")
        for term in found:
            if term.get("name") == name:
                return term.get("id")
        return self._request("/" + endpoint, method="POST", payload={"name": name}).get("id")
    def create_post(self, item, status=None):
        tags = list(dict.fromkeys(self.default_tags + list(item.get("tags") or [])))
        payload = {"title": item.get("title", ""), "content": build_content(item), "status": status or self.post_status or "draft", "date_gmt": clamp_date(item.get("published") or item.get("published_at")).strftime("%Y-%m-%dT%H:%M:%S")}
        category_id = self._term_id("categories", self.category_name)
        if category_id:
            payload["categories"] = [category_id]
        tag_ids = [self._term_id("tags", tag) for tag in tags if tag]
        payload["tags"] = [tag_id for tag_id in tag_ids if tag_id]
        return self._request("/posts", method="POST", payload=payload)
    def create_draft(self, item):
        return self.create_post(item, status="draft")
