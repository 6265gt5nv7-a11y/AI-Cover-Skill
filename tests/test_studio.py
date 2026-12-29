"""Read-only smoke checks for a running studio. No model download or inference."""
from html.parser import HTMLParser
import json
import os
import unittest
import urllib.error
import urllib.request

PORT = int(os.environ.get("AI_COVER_TEST_PORT", "7865"))
BASE = f"http://127.0.0.1:{PORT}"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get(path, **headers):
    req = urllib.request.Request(BASE + path, headers=headers)
    with opener.open(req, timeout=20) as res:
        return res.read()


class StudioTest(unittest.TestCase):
    def test_assets(self):
        page = get("/").decode()
        self.assertIn('id="waveform"', page)
        for file in ("icon.svg", "style.css", "app.js", "library.css", "library.js"):
            self.assertTrue(get("/assets/" + file))

    def test_shared_player_outside_pages(self):
        class Media(HTMLParser):
            def __init__(self):
                super().__init__()
                self.page = None
                self.players = []

            def handle_starttag(self, tag, attrs):
                if tag == "section":
                    self.page = dict(attrs).get("id")
                if tag == "audio":
                    self.players.append((dict(attrs).get("id"), self.page))

            def handle_endtag(self, tag):
                if tag == "section":
                    self.page = None

        html = Media()
        html.feed(get("/").decode())
        self.assertCountEqual(html.players, [("original", "home"), ("audition", None)])

    def test_local_boundary(self):
        for path, headers in [("/api/status", {"Origin": "https://example.org"}),
                              ("/api/job", {"Host": "example.org"})]:
            with self.assertRaises(urllib.error.HTTPError) as exc:
                get(path, **headers)
            exc.exception.close()
            self.assertEqual(exc.exception.code, 403)

    def test_status(self):
        status = json.loads(get("/api/status"))
        self.assertEqual(set(status["modes"]), {"lite","standard","pro"})
        self.assertEqual(len(status["voices"]), 5)

    def test_history(self):
        rows = json.loads(get("/api/history"))
        for row in rows:
            self.assertNotIn("lead", row)
            self.assertGreater(row["seconds"], 0)
        if rows:
            header = get("/api/audio/" + rows[0]["id"], Range="bytes=0-11")
            self.assertEqual(header[8:12], b"WAVE")


if __name__ == "__main__":
    unittest.main()
