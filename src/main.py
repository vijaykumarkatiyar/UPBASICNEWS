import argparse
from datetime import datetime, timezone
try:
    from .config import CONFIG
    from .dedup import dedup_items, load_seen, save_seen
    from .fetcher import fetch_all
    from .wordpress import WordPressClient
except ImportError:
    from config import CONFIG
    from dedup import dedup_items, load_seen, save_seen
    from fetcher import fetch_all
    from wordpress import WordPressClient

def _published(item):
    return item.get("published") or item.get("published_at") or datetime.min.replace(tzinfo=timezone.utc)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch UP news and create WordPress drafts")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and print without posting")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of posts")
    args = parser.parse_args(argv)
    fetching = CONFIG.get("fetching", {})
    limit = args.limit if args.limit is not None else int(fetching.get("max_posts_per_run", 15))
    items = fetch_all(CONFIG)
    items = sorted(items, key=_published, reverse=True)
    seen = load_seen()
    fresh = dedup_items(items, seen)[:limit]
    fresh = sorted(fresh, key=_published)
    print("Fetched:", len(items), "Fresh:", len(fresh), "Dry run:", args.dry_run)
    if args.dry_run:
        for item in fresh:
            print(_published(item).isoformat(), item.get("title", ""), item.get("url", ""))
        return 0
    client = WordPressClient(CONFIG)
    posted_keys = []
    for item in fresh:
        try:
            result = client.create_post(item)
        except Exception as exc:
            print("Post failed:", item.get("title", ""), exc)
            continue
        print("Created draft:", result.get("id"), item.get("title", ""))
        posted_keys.extend(item.get("seen_keys") or [item.get("key")])
    if posted_keys:
        save_seen(seen + [key for key in posted_keys if key])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
