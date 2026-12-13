"""Contract tests for the discourse api. stdlib unittest only.

temp db, ephemeral port, dummy token. never prod, never fake entries
in real history.
"""

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app  # noqa: E402
from redact import redact_text  # noqa: E402

TOKEN = "test-token-not-a-secret"


class RedactionTest(unittest.TestCase):
    def test_cleared_names_pass(self):
        for name in ("Nik", "Steve", "Derrick", "Tracy"):
            self.assertIn(name, redact_text(f"{name} said a thing"))

    def test_others_become_roles(self):
        out = redact_text("Sabrina and DJ and Taylor walked in")
        self.assertNotIn("Sabrina", out)
        self.assertNotIn("DJ", out)
        self.assertNotIn("Taylor", out)
        self.assertIn("my child", out)
        self.assertIn("my roommate", out)


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["DISCOURSE_DB"] = str(Path(cls.tmp.name) / "test.db")
        os.environ["DISCOURSE_WRITE_TOKEN"] = TOKEN
        os.environ["DISCOURSE_COMMENTARY_RATE"] = "3"
        app.connect().close()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    # helpers ---------------------------------------------------------
    def req(self, method, path, payload=None, token=None, headers=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(payload).encode() if payload is not None else None
        r = urllib.request.Request(url, data=data, method=method)
        if data:
            r.add_header("Content-Type", "application/json")
        if token:
            r.add_header("Authorization", f"Bearer {token}")
        for k, v in (headers or {}).items():
            r.add_header(k, v)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                body = resp.read().decode()
                return resp.status, resp.headers.get_content_type(), body
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get_content_type(), e.read().decode()

    def jreq(self, method, path, payload=None, token=None, headers=None):
        code, _ct, body = self.req(method, path, payload, token, headers)
        return code, json.loads(body) if body else {}

    def create(self, **over):
        payload = {
            "property": "cads", "subject_type": "entry",
            "subject_id": over.pop("subject_id", "20"),
            "title": over.pop("title", "ritual memory, no craving"),
            "status": "open",
            "summary_md": "Steve pushed back. DJ was mentioned. "
                          "Sabrina too.",
            "sections": {"positions": ["oz holds x"],
                         "pushback": ["tacitus challenged y"],
                         "watch": ["change in kind"]},
            "seed_note": "private seed",
            "source_ref": "chat:secret-ref",
            "turns": [
                {"speaker": "oz", "kind": "position", "beat": "beat one",
                 "text_md": "oz angle"},
                {"speaker": "tacitus", "kind": "pushback", "beat": "beat one",
                 "text_md": "tacitus angle", "responds_to": 1},
            ],
        }
        payload.update(over)
        code, body = self.jreq("POST", "/discourse", payload, TOKEN)
        self.assertEqual(code, 201, body)
        return body["recorded"]

    # tests -----------------------------------------------------------
    def test_health_and_manifest(self):
        code, body = self.jreq("GET", "/discourse/health")
        self.assertEqual(code, 200)
        self.assertTrue(body["ok"])
        code, body = self.jreq("GET", "/discourse/manifest.json")
        self.assertEqual(code, 200)
        self.assertEqual(body["service"], "discourse")
        self.assertIn("by_subject", body["endpoints"])
        code, ct, body = self.req("GET", "/discourse",
                                  headers={"Accept": "text/html"})
        self.assertEqual(code, 200)
        self.assertEqual(ct, "text/html")
        self.assertIn("discourse", body)

    def test_create_private_by_default_and_invisible(self):
        d = self.create(subject_id="inv1")
        self.assertEqual(d["visibility"], "private")
        self.assertEqual(d["seed_note"], "private seed")  # auth receipt
        for path in (f"/discourse/{d['id']}.json",
                     f"/discourse/{d['id']}.txt",
                     f"/discourse/{d['id']}/turns.json",
                     f"/discourse/{d['id']}/fragment.html",
                     "/discourse/by-subject?property=cads"
                     "&subject_type=entry&subject_id=inv1"):
            code, _ = self.jreq("GET", path)
            self.assertEqual(code, 404, path)
        code, body = self.jreq("GET", "/discourse/index.json")
        self.assertNotIn(d["id"], [x["id"] for x in body["discourses"]])
        code, body = self.jreq("GET", f"/discourse/{d['id']}.json",
                               token=TOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(body["source_ref"], "chat:secret-ref")

    def test_create_rejects_public_and_bad_status(self):
        code, _ = self.jreq("POST", "/discourse", {
            "property": "x", "subject_type": "page", "subject_id": "1",
            "visibility": "public"}, TOKEN)
        self.assertEqual(code, 400)
        code, _ = self.jreq("POST", "/discourse", {
            "property": "x", "subject_type": "page", "subject_id": "1",
            "status": "bogus"}, TOKEN)
        self.assertEqual(code, 400)

    def test_auth_required_for_writes_and_pins(self):
        code, _ = self.jreq("POST", "/discourse", {
            "property": "x", "subject_type": "page", "subject_id": "2"})
        self.assertEqual(code, 401)
        code, _ = self.jreq("POST", "/discourse", {
            "property": "x", "subject_type": "page", "subject_id": "2"},
            token="wrong")
        self.assertEqual(code, 401)
        code, _ = self.jreq("GET", "/discourse/pins")
        self.assertEqual(code, 401)
        code, _ = self.jreq("GET", "/discourse/index.json", token="wrong")
        self.assertEqual(code, 401)

    def test_pin_lifecycle(self):
        code, body = self.jreq("POST", "/discourse", {
            "property": "tunes", "subject_type": "track",
            "subject_id": "abc", "title": "talk about this track",
            "anchor": {"kind": "track-timestamp", "at_seconds": 42},
            "seed_note": "the bridge"}, TOKEN)
        self.assertEqual(code, 201, body)
        pin = body["recorded"]
        self.assertEqual(pin["status"], "pinned")
        self.assertEqual(pin["anchor"]["at_seconds"], 42)
        code, body = self.jreq("GET", "/discourse/pins", token=TOKEN)
        self.assertIn(pin["id"], [p["id"] for p in body["pins"]])
        code, body = self.jreq("PUT", f"/discourse/{pin['id']}",
                               {"status": "discussing"}, TOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(body["recorded"]["status"], "discussing")
        code, body = self.jreq("GET", "/discourse/pins", token=TOKEN)
        self.assertNotIn(pin["id"], [p["id"] for p in body["pins"]])

    def test_publish_redacts_and_unpublish_hides(self):
        d = self.create(subject_id="pub1")
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/publish", {},
                            TOKEN)
        self.assertEqual(code, 200)
        code, body = self.jreq("GET", f"/discourse/{d['id']}.json")
        self.assertEqual(code, 200)
        self.assertIn("Steve", body["summary_md"])       # cleared
        self.assertNotIn("DJ", body["summary_md"])       # role-only
        self.assertNotIn("Sabrina", body["summary_md"])
        self.assertIn("my roommate", body["summary_md"])
        self.assertNotIn("seed_note", body)
        self.assertNotIn("source_ref", body)
        code, ct, txt = self.req("GET", f"/discourse/{d['id']}.txt")
        self.assertEqual(code, 200)
        self.assertIn("turn history:", txt)
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/unpublish", {},
                            TOKEN)
        self.assertEqual(code, 200)
        code, _ = self.jreq("GET", f"/discourse/{d['id']}.json")
        self.assertEqual(code, 404)

    def test_revise_retains_revisions(self):
        d = self.create(subject_id="rev1")
        code, body = self.jreq("PUT", f"/discourse/{d['id']}", {
            "summary_md": "revised summary", "incorporated_turn_seq": 2},
            TOKEN)
        self.assertEqual(code, 200, body)
        self.assertEqual(body["recorded"]["revision"], 2)
        self.assertEqual(body["recorded"]["incorporated_turn_seq"], 2)
        self.assertEqual(len(body["recorded"]["revisions"]), 2)
        code, body = self.jreq(
            "GET", f"/discourse/{d['id']}/revisions.json", token=TOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(len(body["revisions"]), 2)
        self.assertIn("Steve pushed back",
                      body["revisions"][0]["snapshot"]["summary_md"])
        code, _ = self.jreq("GET", f"/discourse/{d['id']}/revisions.json")
        self.assertEqual(code, 401)
        code, _ = self.jreq("PUT", f"/discourse/{d['id']}",
                            {"visibility": "public"}, TOKEN)
        self.assertEqual(code, 400)

    def test_turns_append_only_and_correction(self):
        d = self.create(subject_id="turn1")
        code, body = self.jreq("POST", f"/discourse/{d['id']}/turns", {
            "speaker": "oz", "kind": "correction", "beat": "beat one",
            "text_md": "correcting my earlier angle", "responds_to": 1},
            TOKEN)
        self.assertEqual(code, 201, body)
        self.assertEqual(body["recorded"]["seq"], 3)
        code, body = self.jreq("GET", f"/discourse/{d['id']}/turns.json",
                               token=TOKEN)
        self.assertEqual([t["seq"] for t in body["turns"]], [1, 2, 3])
        self.assertEqual(body["turns"][0]["text_md"], "oz angle")
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/turns", {
            "speaker": "oz", "kind": "bogus", "text_md": "x"}, TOKEN)
        self.assertEqual(code, 400)
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/turns", {
            "speaker": "oz", "kind": "position", "text_md": "x",
            "responds_to": 99}, TOKEN)
        self.assertEqual(code, 400)

    def test_by_subject_and_alias_drift(self):
        d = self.create(subject_id="old-id")
        self.jreq("POST", f"/discourse/{d['id']}/publish", {}, TOKEN)
        code, body = self.jreq(
            "GET", "/discourse/by-subject?property=cads"
                   "&subject_type=entry&subject_id=old-id")
        self.assertEqual(code, 200)
        self.assertEqual(body["discourses"][0]["id"], d["id"])
        # subject renumbered: revise subject, old ref becomes alias
        code, _ = self.jreq("PUT", f"/discourse/{d['id']}", {
            "subject": {"subject_id": "new-id"}}, TOKEN)
        self.assertEqual(code, 200)
        for sid in ("old-id", "new-id"):
            code, body = self.jreq(
                "GET", "/discourse/by-subject?property=cads"
                       f"&subject_type=entry&subject_id={sid}")
            self.assertEqual(code, 200, sid)
            self.assertEqual(body["discourses"][0]["id"], d["id"])
        code, body = self.jreq("GET", "/discourse/property/cads.json")
        self.assertIn(d["id"], [x["id"] for x in body["discourses"]])

    def test_duplicate_subject_slug_conflicts(self):
        d = self.create(subject_id="dup1")
        code, body = self.jreq("POST", "/discourse", {
            "property": "cads", "subject_type": "entry",
            "subject_id": "dup1", "title": "ritual memory, no craving"},
            TOKEN)
        self.assertEqual(code, 409)
        self.assertEqual(body["existing_id"], d["id"])
        # explicit distinct slug = distinct topic, allowed
        code, _ = self.jreq("POST", "/discourse", {
            "property": "cads", "subject_type": "entry",
            "subject_id": "dup1", "title": "a different topic",
            "slug": "dup1-other-topic"}, TOKEN)
        self.assertEqual(code, 201)

    def test_fragment_renders_no_js(self):
        d = self.create(subject_id="frag1")
        self.jreq("POST", f"/discourse/{d['id']}/publish", {}, TOKEN)
        code, ct, body = self.req(
            "GET", f"/discourse/{d['id']}/fragment.html")
        self.assertEqual(code, 200)
        self.assertEqual(ct, "text/html")
        self.assertIn("<details>", body)
        self.assertIn("turn-by-turn history", body)
        self.assertIn("var(--discourse-", body)
        self.assertIn("turns.json", body)
        self.assertNotIn("<script", body)
        self.assertNotIn("Sabrina", body)
        self.assertIn("leave commentary", body)

    def test_commentary_submit_queue_raw_never_public(self):
        d = self.create(subject_id="comm1")
        # private discourse: commentary endpoint must not leak existence
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/commentary",
                            {"text": "hi", "consent": True})
        self.assertEqual(code, 404)
        self.jreq("POST", f"/discourse/{d['id']}/publish", {}, TOKEN)
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/commentary",
                            {"text": "no consent given"})
        self.assertEqual(code, 400)
        code, _ = self.jreq("POST", f"/discourse/{d['id']}/commentary",
                            {"text": "x" * 4001, "consent": True})
        self.assertEqual(code, 400)
        code, body = self.jreq("POST", f"/discourse/{d['id']}/commentary", {
            "text": "a visitor angle with <script>alert(1)</script>",
            "handle": "visitor-one", "consent": True})
        self.assertEqual(code, 201, body)
        cid = body["recorded"]["id"]
        # raw commentary nowhere public
        for path in (f"/discourse/{d['id']}.json",
                     f"/discourse/{d['id']}/fragment.html",
                     "/discourse/index.json"):
            _c, _ct, text = self.req("GET", path)
            self.assertNotIn("visitor angle", text, path)
        code, _ = self.jreq("GET", "/discourse/commentary/queue")
        self.assertEqual(code, 401)
        code, body = self.jreq("GET", "/discourse/commentary/queue",
                               token=TOKEN)
        self.assertEqual(code, 200)
        mine = [c for c in body["commentary"] if c["id"] == cid]
        self.assertEqual(len(mine), 1)
        self.assertIn("visitor angle", mine[0]["text"])
        code, _ = self.jreq("POST", f"/discourse/commentary/{cid}/status",
                            {"status": "integrated",
                             "integrated_revision": 2}, TOKEN)
        self.assertEqual(code, 200)
        code, body = self.jreq("GET", "/discourse/commentary/queue",
                               token=TOKEN)
        self.assertNotIn(cid, [c["id"] for c in body["commentary"]])

    def test_commentary_rate_limit_and_crisis_flag(self):
        d = self.create(subject_id="comm2")
        self.jreq("POST", f"/discourse/{d['id']}/publish", {}, TOKEN)
        for i in range(3):
            code, _ = self.jreq(
                "POST", f"/discourse/{d['id']}/commentary",
                {"text": f"note {i}", "consent": True},
                headers={"X-Forwarded-For": "203.0.113.9"})
            self.assertEqual(code, 201)
        code, _ = self.jreq(
            "POST", f"/discourse/{d['id']}/commentary",
            {"text": "one too many", "consent": True},
            headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertEqual(code, 429)
        code, body = self.jreq(
            "POST", f"/discourse/{d['id']}/commentary",
            {"text": "i want to die", "consent": True},
            headers={"X-Forwarded-For": "203.0.113.10"})
        self.assertEqual(code, 201)
        cid = body["recorded"]["id"]
        code, body = self.jreq("GET", "/discourse/commentary/queue",
                               token=TOKEN)
        mine = [c for c in body["commentary"] if c["id"] == cid]
        self.assertEqual(mine[0]["needs_attention"], 1)
        # needs-attention sorts first in the queue
        self.assertEqual(body["commentary"][0]["id"], cid)


if __name__ == "__main__":
    unittest.main()
