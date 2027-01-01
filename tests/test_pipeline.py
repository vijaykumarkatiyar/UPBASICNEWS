import unittest
from datetime import datetime, timedelta, timezone
from src.dedup import canonical_url, dedup_items, is_near_duplicate, normalize_title
from src.fetcher import build_google_news_url, parse_feed
from src.wordpress import build_content, clamp_date

class PipelineTests(unittest.TestCase):
    def test_google_news_url(self):
        url = build_google_news_url("उत्तर प्रदेश", "hi", "IN")
        self.assertIn("news.google.com/rss/search", url)
        self.assertIn("hl=hi-IN", url)
    def test_parse_feed(self):
        xml = "<rss><channel><item><title>लखनऊ खबर - Source</title><link>https://example.com/a</link><description>विवरण</description><source>Source</source><pubDate>Fri, 01 Jan 2027 10:00:00 GMT</pubDate></item></channel></rss>"
        items = parse_feed(xml, tag="लखनऊ")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "लखनऊ खबर")
        self.assertEqual(items[0]["tag"], "लखनऊ")
    def test_canonical_url(self):
        self.assertEqual(canonical_url("https://www.Example.com/a/?utm_source=x&b=1#top"), "https://example.com/a?b=1")
    def test_normalize_hindi_title(self):
        self.assertEqual(normalize_title("लखनऊ: ५ खबरें!"), "लखनऊ 5 खबरें")
    def test_near_duplicate_number_guard(self):
        self.assertTrue(is_near_duplicate("लखनऊ में 5 लोग घायल", "लखनऊ में 5 लोग घायल हुए"))
        self.assertFalse(is_near_duplicate("लखनऊ में 5 लोग घायल", "लखनऊ में 6 लोग घायल"))
    def test_dedup_items(self):
        items = [{"title": "खबर एक", "url": "https://example.com/1"}, {"title": "खबर एक", "url": "https://example.com/1?utm_source=x"}]
        self.assertEqual(len(dedup_items(items, [])), 1)
    def test_build_content_credit(self):
        content = build_content({"summary": "सार", "source": "स्रोत नाम", "url": "https://example.com/a"})
        self.assertIn("स्रोत:", content)
        self.assertIn("https://example.com/a", content)
    def test_clamp_date_future(self):
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(clamp_date(now + timedelta(days=1), now=now), now)

if __name__ == "__main__":
    unittest.main()
