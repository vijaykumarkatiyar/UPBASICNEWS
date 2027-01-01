import json
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
WORDPRESS = CONFIG.setdefault("wordpress", {})
WORDPRESS["site_url"] = os.getenv("WP_SITE_URL", WORDPRESS.get("site_url", "https://nipunup.com/blog")).rstrip("/")
WORDPRESS["username"] = os.getenv("WP_USERNAME", WORDPRESS.get("username", ""))
WORDPRESS["app_password"] = os.getenv("WP_APP_PASSWORD", WORDPRESS.get("app_password", ""))
WORDPRESS["post_status"] = os.getenv("WP_POST_STATUS", WORDPRESS.get("post_status", "draft"))
