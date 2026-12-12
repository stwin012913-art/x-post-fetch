"""Offline tests for x_fetch: no network access is used."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import x_fetch


class ParseStatusRefTest(unittest.TestCase):
    def test_full_url(self):
        self.assertEqual(
            x_fetch.parse_status_ref("https://x.com/jack/status/20"),
            ("jack", "20"),
        )

    def test_url_with_query(self):
        self.assertEqual(
            x_fetch.parse_status_ref("https://twitter.com/jack/status/20?s=20"),
            ("jack", "20"),
        )

    def test_bare_id(self):
        self.assertEqual(x_fetch.parse_status_ref("20"), (None, "20"))

    def test_handle_slash_id(self):
        self.assertEqual(x_fetch.parse_status_ref("jack/20"), ("jack", "20"))

    def test_handle_status_id(self):
        self.assertEqual(
            x_fetch.parse_status_ref("@jack/status/20"),
            ("jack", "20"),
        )

    def test_invalid(self):
        with self.assertRaises(ValueError):
            x_fetch.parse_status_ref("not-a-status")


class NormalizeFxTest(unittest.TestCase):
    def test_status(self):
        status = {
            "id": "20",
            "url": "https://x.com/jack/status/20",
            "text": "just setting up my twttr",
            "created_at": "Tue Mar 21 20:50:14 +0000 2006",
            "created_timestamp": 1142974214,
            "lang": "en",
            "author": {"name": "jack", "screen_name": "jack", "followers": 1},
            "replies": 1,
            "reposts": 2,
            "likes": 3,
            "media": {"all": [{"type": "photo", "url": "https://example.com/a.jpg"}]},
        }
        normalized = x_fetch.normalize_fx_status(status)
        self.assertEqual(normalized["text"], "just setting up my twttr")
        self.assertEqual(normalized["author"]["screen_name"], "jack")
        self.assertEqual(normalized["counts"]["likes"], 3)
        self.assertEqual(normalized["media"][0]["url"], "https://example.com/a.jpg")

    def test_tombstone(self):
        normalized = x_fetch.normalize_fx_status(
            {"type": "tombstone", "reason": "deleted", "id": "1"}
        )
        self.assertTrue(normalized["tombstone"])
        self.assertEqual(normalized["reason"], "deleted")

    def test_non_dict(self):
        self.assertIsNone(x_fetch.normalize_fx_status(None))


class NormalizeVxTest(unittest.TestCase):
    def test_status(self):
        data = {
            "tweetID": "20",
            "tweetURL": "https://x.com/jack/status/20",
            "text": "just setting up my twttr",
            "user_name": "jack",
            "user_screen_name": "jack",
            "likes": 3,
            "retweets": 2,
            "replies": 1,
            "mediaURLs": ["https://example.com/a.jpg"],
        }
        normalized = x_fetch.normalize_vx_status(data)
        self.assertEqual(normalized["id"], "20")
        self.assertEqual(normalized["counts"]["reposts"], 2)
        self.assertEqual(normalized["media"][0]["url"], "https://example.com/a.jpg")

    def test_missing_tweet_id(self):
        self.assertIsNone(x_fetch.normalize_vx_status({"text": "x"}))


class FallbackTest(unittest.TestCase):
    def test_falls_back_to_vx_when_fx_fails(self):
        original_fx, original_vx = x_fetch.fx_status, x_fetch.vx_status
        try:
            x_fetch.fx_status = lambda sid, lang=None: {
                "ok": False, "http_status": 500, "error": "boom", "normalized": None,
            }
            x_fetch.vx_status = lambda handle, sid: {
                "ok": True, "http_status": 200,
                "normalized": {"id": sid, "text": "from vx"},
            }
            output = x_fetch.get_status("https://x.com/jack/status/20")
        finally:
            x_fetch.fx_status, x_fetch.vx_status = original_fx, original_vx
        self.assertTrue(output["ok"])
        self.assertEqual(output["source"], "vxtwitter")
        self.assertEqual(output["post"]["text"], "from vx")
        self.assertEqual(len(output["attempts"]), 2)

    def test_cross_check_keeps_longer_text(self):
        original_fx, original_vx = x_fetch.fx_status, x_fetch.vx_status
        try:
            x_fetch.fx_status = lambda sid, lang=None: {
                "ok": True, "http_status": 200,
                "normalized": {"id": sid, "text": "short"},
            }
            x_fetch.vx_status = lambda handle, sid: {
                "ok": True, "http_status": 200,
                "normalized": {"id": sid, "text": "a much longer text"},
            }
            output = x_fetch.get_status("20", cross_check=True)
        finally:
            x_fetch.fx_status, x_fetch.vx_status = original_fx, original_vx
        self.assertEqual(output["source"], "vxtwitter_longer_text")
        self.assertEqual(output["post"]["text"], "a much longer text")


class RetryTest(unittest.TestCase):
    def _with_once(self, results):
        original = x_fetch._fetch_json_once
        calls = []

        def fake(url, timeout=20):
            calls.append(url)
            return dict(results[min(len(calls) - 1, len(results) - 1)])

        x_fetch._fetch_json_once = fake
        try:
            return x_fetch.fetch_json("https://example.com/x"), calls
        finally:
            x_fetch._fetch_json_once = original

    def test_retries_once_on_500_then_succeeds(self):
        output, calls = self._with_once([
            {"ok": False, "http_status": 500, "error": "boom"},
            {"ok": True, "http_status": 200, "data": {}},
        ])
        self.assertTrue(output["ok"])
        self.assertEqual(len(calls), 2)
        self.assertEqual(output["fetch_attempts"], 2)

    def test_no_retry_on_503(self):
        output, calls = self._with_once([
            {"ok": False, "http_status": 503, "error": "unavailable"},
        ])
        self.assertFalse(output["ok"])
        self.assertEqual(len(calls), 1)

    def test_no_retry_on_404(self):
        output, calls = self._with_once([
            {"ok": False, "http_status": 404, "error": "missing"},
        ])
        self.assertFalse(output["ok"])
        self.assertEqual(len(calls), 1)


class TombstoneTest(unittest.TestCase):
    def test_tombstone_skips_vx_fallback_and_keeps_reason(self):
        original_fx, original_vx = x_fetch.fx_status, x_fetch.vx_status
        vx_calls = []
        try:
            x_fetch.fx_status = lambda sid, lang=None: {
                "ok": False,
                "http_status": 200,
                "error": "post unavailable: deleted",
                "normalized": {"tombstone": True, "reason": "deleted", "id": sid},
            }
            x_fetch.vx_status = lambda handle, sid: vx_calls.append(sid) or {
                "ok": False, "http_status": 200, "error": "vx html failure",
            }
            output = x_fetch.get_status("https://x.com/jack/status/1")
        finally:
            x_fetch.fx_status, x_fetch.vx_status = original_fx, original_vx
        self.assertFalse(output["ok"])
        self.assertEqual(vx_calls, [])
        self.assertEqual(output["post"]["reason"], "deleted")
        self.assertIn("deleted", output["error"])


class TrendsNoteTest(unittest.TestCase):
    def test_empty_trends_gets_note(self):
        output = x_fetch.annotate_trends({"ok": True, "data": {"trends": []}})
        self.assertIn("note", output)

    def test_nonempty_trends_unchanged(self):
        output = x_fetch.annotate_trends({"ok": True, "data": {"trends": [{"name": "x"}]}})
        self.assertNotIn("note", output)


if __name__ == "__main__":
    unittest.main()
