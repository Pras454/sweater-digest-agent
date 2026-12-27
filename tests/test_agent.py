import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import agent  # noqa: E402

REPOS = [{"name": "demo", "html_url": "https://github.com/x/demo",
          "updated_at": "2026-12-26T00:00:00Z", "open_issues_count": 2}]
ISSUES = {"items": [
    {"title": "Fix <bug>", "html_url": "https://github.com/x/demo/issues/1",
     "updated_at": "2026-12-26T00:00:00Z"},
    {"title": "Add feature", "html_url": "https://github.com/x/demo/pull/2",
     "updated_at": "2026-12-25T00:00:00Z", "pull_request": {}},
]}


def fake_fetch(path):
    return REPOS if "/repos" in path else ISSUES


class DigestTest(unittest.TestCase):
    def test_digest_shape(self):
        with patch.object(agent, "fetch_json", fake_fetch):
            d = agent.build_digest("someone")
        self.assertEqual(d["repos"][0]["name"], "demo")
        self.assertEqual([i["kind"] for i in d["open_items"]],
                         ["issue", "pull request"])

    def test_html_escapes_and_renders(self):
        with patch.object(agent, "fetch_json", fake_fetch):
            page = agent.render_html(agent.build_digest("someone"))
        self.assertIn("Sweater Digest Agent", page)
        self.assertIn("Fix &lt;bug&gt;", page)
        self.assertNotIn("Fix <bug>", page)

    def test_no_auth_header_ever(self):
        captured = {}

        class FakeResp:
            def read(self):
                return b"{}"

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=0):
            captured["headers"] = dict(req.header_items())
            captured["url"] = req.full_url
            return FakeResp()

        with patch.object(agent.urllib.request, "urlopen", fake_urlopen):
            agent.fetch_json("/users/someone/repos")
        self.assertNotIn("Authorization", captured["headers"])


if __name__ == "__main__":
    unittest.main()
