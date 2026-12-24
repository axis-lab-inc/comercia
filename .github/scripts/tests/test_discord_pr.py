import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import discord_pr  # noqa: E402


def event(**pr):
    base = dict(number=7, title="Idea: radar semanal", html_url="https://github.com/o/r/pull/7", state="open",
                draft=False, merged=False, body="", user=dict(login="ana", html_url="https://github.com/ana",
                avatar_url="https://avatars.example/ana.png"), merged_by=None,
                base=dict(ref="main", repo=dict(full_name="o/r")), head=dict(label="ana:idea/radar"),
                labels=[dict(name="idea")], commits=2, changed_files=3, additions=40, deletions=5,
                created_at="2026-12-22T10:00:00Z", merged_at=None, closed_at=None)
    base.update(pr)
    return {"action": "opened", "repository": {"full_name": "o/r"}, "pull_request": base}


class DiscordPrTests(unittest.TestCase):
    def test_status(self):
        self.assertEqual(discord_pr.summarize(event())["status"], "opened")
        self.assertEqual(discord_pr.summarize(event(draft=True))["status"], "draft")
        self.assertEqual(discord_pr.summarize(event(state="closed", merged=True))["status"], "merged_main")
        other = event(state="closed", merged=True, base=dict(ref="dev", repo=dict(full_name="o/r")))
        self.assertEqual(discord_pr.summarize(other)["status"], "merged")
        self.assertEqual(discord_pr.summarize(event(state="closed"))["status"], "closed")
        e = event(); e["action"] = "ready_for_review"
        self.assertEqual(discord_pr.summarize(e)["status"], "updated")

    def test_template_summary_and_image(self):
        body = ("<!-- ![](https://hidden.example/x.png) -->\n- Idea ID and SHA: X\n"
                "- Administrative summary: Ahorra 3 horas por semana.\n![diagrama](https://img.example/d.png)")
        s = discord_pr.summarize(event(body=body))
        self.assertEqual(s["summary"], "Ahorra 3 horas por semana.")
        self.assertEqual(s["image"], "https://img.example/d.png")

    def test_empty_template_line_falls_back_to_body(self):
        body = '- Administrative summary:\n- Area: x\n<img alt="a" src="https://img.example/h.png">'
        s = discord_pr.summarize(event(body=body))
        self.assertIn("Area: x", s["summary"])
        self.assertNotIn("img.example", s["summary"])
        self.assertEqual(s["image"], "https://img.example/h.png")

    def test_default_image_and_no_description(self):
        s = discord_pr.summarize(event(body=None), "https://img.example/logo.png")
        self.assertEqual(s["image"], "https://img.example/logo.png")
        self.assertEqual(s["summary"], "_Sin descripción._")

    def test_payload_limits_and_mentions(self):
        s = discord_pr.summarize(event(title="T" * 400, body="@everyone " + "x" * 5000, merged=True,
                                       state="closed", merged_by=dict(login="jorge")))
        p = discord_pr.payload(s)
        e = p["embeds"][0]
        self.assertLessEqual(len(e["title"]), 256)
        self.assertLessEqual(len(e["description"]), 4096)
        self.assertEqual(p["allowed_mentions"], {"parse": []})
        self.assertEqual(e["color"], discord_pr.COLORS["merged_main"])
        self.assertIn("jorge", [f["value"] for f in e["fields"]])
        self.assertEqual(e["thumbnail"]["url"], "https://avatars.example/ana.png")

    def test_merged_to_main_banner(self):
        s = discord_pr.summarize(event(state="closed", merged=True, merged_by=dict(login="jorge"),
                                       merge_commit_sha="abcdef1234567890", merged_at="2026-12-23T01:00:00Z"))
        p = discord_pr.payload(s)
        e = p["embeds"][0]
        self.assertTrue(p["content"].startswith("🚀 **FUSIONADO EN `main`** por **jorge**"))
        self.assertTrue(e["title"].startswith("🚀 FUSIONADO EN MAIN · #7"))
        self.assertEqual(e["timestamp"], "2026-12-23T01:00:00Z")
        values = {f["name"]: f["value"] for f in e["fields"]}
        self.assertEqual(values["Fusionado en"], "`main`")
        self.assertIn("https://github.com/o/r/commit/abcdef1234567890", values["Commit"])

    def test_merged_to_other_branch_has_no_main_banner(self):
        s = discord_pr.summarize(event(state="closed", merged=True,
                                       base=dict(ref="dev", repo=dict(full_name="o/r"))))
        p = discord_pr.payload(s)
        self.assertNotIn("MAIN", p["content"] + p["embeds"][0]["title"])
        self.assertEqual(p["embeds"][0]["color"], discord_pr.COLORS["merged"])

    def test_open_pr_has_no_merge_fields(self):
        names = [f["name"] for f in discord_pr.payload(discord_pr.summarize(event()))["embeds"][0]["fields"]]
        self.assertNotIn("Fusionado en", names)

    def test_username_from_env_or_repo(self):
        s = discord_pr.summarize(event())
        with mock.patch.dict(os.environ, {"DISCORD_USERNAME": ""}):
            self.assertEqual(discord_pr.payload(s)["username"], "r")
        with mock.patch.dict(os.environ, {"DISCORD_USERNAME": "ComercIA"}):
            self.assertEqual(discord_pr.payload(s)["username"], "ComercIA")

    def test_latin_characters_survive_utf8(self):
        texto = "Notificación: añadir señal de ñandú, acción pública ¿sí? ¡Ü!"
        s = discord_pr.summarize(event(title=texto, body="- Administrative summary: " + texto))
        p = discord_pr.payload(s)
        self.assertIn(texto, p["embeds"][0]["title"])
        data = json.dumps(s, ensure_ascii=False).encode("utf-8")
        body, _ = discord_pr.multipart(p, "pr-7.json", data)
        self.assertIn(texto.encode("utf-8"), body)
        self.assertIn(b"charset=utf-8", body)
        self.assertNotIn("Ã".encode("utf-8"), body)
        part = body.split(b"\r\n\r\n", 1)[1].split(b"\r\n--", 1)[0]
        self.assertEqual(json.loads(part.decode("utf-8"))["embeds"][0]["description"], texto)

    def test_event_with_bom(self):
        with tempfile.TemporaryDirectory() as d:
            ev = pathlib.Path(d, "ev.json"); out = pathlib.Path(d, "out.json")
            ev.write_bytes(b"\xef\xbb\xbf" + json.dumps(event(title="Acción"), ensure_ascii=False).encode("utf-8"))
            with mock.patch.dict(os.environ, {"DISCORD_WEBHOOK_URL": ""}):
                self.assertEqual(discord_pr.main(["--event", str(ev), "--out", str(out), "--dry-run"]), 0)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["title"], "Acción")

    def test_multipart_contains_payload_and_file(self):
        body, ctype = discord_pr.multipart({"content": "hola"}, "pr-7.json", b'{"n": 7}')
        boundary = ctype.split("boundary=")[1].encode()
        self.assertIn(b'name="payload_json"', body)
        self.assertIn(b'filename="pr-7.json"', body)
        self.assertTrue(body.endswith(b"--" + boundary + b"--\r\n"))

    def test_main_without_webhook_only_writes_json(self):
        with tempfile.TemporaryDirectory() as d:
            ev = pathlib.Path(d, "ev.json"); out = pathlib.Path(d, "out.json")
            ev.write_text(json.dumps(event()), encoding="utf-8")
            with mock.patch.dict(os.environ, {"DISCORD_WEBHOOK_URL": ""}), \
                 mock.patch.object(discord_pr, "send") as send:
                self.assertEqual(discord_pr.main(["--event", str(ev), "--out", str(out)]), 0)
                send.assert_not_called()
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["number"], 7)

    def test_main_sends_with_webhook(self):
        with tempfile.TemporaryDirectory() as d:
            ev = pathlib.Path(d, "ev.json"); ev.write_text(json.dumps(event()), encoding="utf-8")
            with mock.patch.dict(os.environ, {"DISCORD_WEBHOOK_URL": "https://discord.example/api/webhooks/1/x"}), \
                 mock.patch.object(discord_pr, "send", return_value=200) as send:
                self.assertEqual(discord_pr.main(["--event", str(ev), "--out", str(pathlib.Path(d, "o.json"))]), 0)
            self.assertEqual(send.call_args.args[2], "pr-7.json")


if __name__ == "__main__":
    unittest.main()
