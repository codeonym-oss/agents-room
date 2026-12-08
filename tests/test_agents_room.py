"""Run the real script: a room in one process, the sessions in others."""

import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "skills/agents-room/scripts/agents-room"


class RoomTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="room")
        self.addCleanup(shutil.rmtree, self.folder)
        self.env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "AGENTS_ROOM_SESSION")}
        self.env["AGENTS_ROOM_DIR"] = self.folder
        self.server = self.popen("serve", "aaa", "bbb", "ddd")
        self.assertIn("room 'main'", self.server.stdout.readline())

    def popen(self, *args):
        process = subprocess.Popen(
            [sys.executable, SCRIPT, *args], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        self.addCleanup(self.close, process)
        return process

    def close(self, process):
        process.kill()
        process.communicate()

    def run_cli(self, *args, stdin=""):
        return subprocess.run(
            [sys.executable, SCRIPT, *args], env=self.env, input=stdin, capture_output=True, text=True, timeout=10
        )

    def listen(self, session, name, *flags):
        listener = self.popen("--session", session, "listen", name, *flags)
        self.assertEqual(self.event(listener)["event"], "connected")
        return listener

    def event(self, listener):
        return json.loads(listener.stdout.readline())

    def sessions(self):
        return {s["session_id"]: s for s in json.loads(self.run_cli("sessions").stdout)}

    def wait_until_away(self, session):
        for _ in range(50):
            if not self.sessions()[session]["listening"]:
                return
            time.sleep(0.1)
        self.fail(f"{session} still listening")

    def test_both_sides_talk(self):
        a, b = self.listen("aaa", "jira"), self.listen("bbb", "dev")
        sent = self.run_cli("--session", "bbb", "send", "aaa", "read ABC-1")
        self.assertTrue(json.loads(sent.stdout)["recipients"][0]["listening"])
        got = self.event(a)
        self.assertEqual((got["from"], got["from_name"], got["body"]), ("bbb", "dev", "read ABC-1"))
        self.run_cli("--session", "aaa", "send", "bbb", stdin="line one\nline \"two\" é")
        self.assertEqual(self.event(b)["body"], "line one\nline \"two\" é")

    def test_messages_wait_for_an_absent_session_and_arrive_once(self):
        self.listen("aaa", "jira")
        for body in ("one", "two"):
            sent = json.loads(self.run_cli("--session", "aaa", "send", "bbb", body).stdout)
            self.assertFalse(sent["recipients"][0]["listening"])
        first = self.listen("bbb", "dev", "--once")
        self.assertEqual(self.event(first)["body"], "one")
        self.assertEqual(first.wait(5), 0)
        second = self.listen("bbb", "dev")
        self.assertEqual(self.event(second)["body"], "two")

    def test_one_to_one_reaches_only_its_destination(self):
        self.listen("aaa", "jira")
        self.listen("bbb", "dev")
        self.listen("ddd", "docs")
        sent = json.loads(self.run_cli("--session", "aaa", "send", "bbb", "for you").stdout)
        self.assertEqual([r["session_id"] for r in sent["recipients"]], ["bbb"])
        self.assertNotEqual(self.run_cli("--session", "ddd", "read", str(sent["id"])).returncode, 0)

    def test_a_broadcast_reaches_every_other_joined_session(self):
        a, b = self.listen("aaa", "jira"), self.listen("bbb", "dev")
        sent = json.loads(self.run_cli("--session", "aaa", "send", "all", "to everyone").stdout)
        self.assertEqual([r["session_id"] for r in sent["recipients"]], ["bbb"])  # ddd has not joined
        d = self.listen("ddd", "docs")
        d.kill()
        self.wait_until_away("ddd")
        self.run_cli("--session", "aaa", "send", "all", "again")
        self.assertEqual([self.event(b)["body"], self.event(b)["body"]], ["to everyone", "again"])
        got = self.event(self.listen("ddd", "docs"))  # it was between two listeners
        self.assertEqual((got["to"], got["body"]), ("all", "again"))
        self.run_cli("--session", "bbb", "send", "aaa", "done")
        self.assertEqual(self.event(a)["body"], "done")  # the sender never got its own broadcast

    def test_a_message_not_acknowledged_comes_again(self):
        self.listen("aaa", "jira")
        self.run_cli("--session", "aaa", "send", "bbb", "hello")
        curl = ["curl", "-sN", "-m", "1", "--unix-socket", f"{self.folder}/main.sock"]
        raw = subprocess.run([*curl, "http://room/subscribe?session_id=bbb&name=dev"], capture_output=True, text=True)
        self.assertEqual(json.loads(raw.stdout.splitlines()[1])["body"], "hello")
        self.assertEqual(self.event(self.listen("bbb", "dev"))["body"], "hello")

    def test_a_killed_listener_is_seen_as_away(self):
        b = self.listen("bbb", "dev")
        self.assertTrue(self.sessions()["bbb"]["listening"])
        b.send_signal(signal.SIGKILL)
        self.wait_until_away("bbb")

    def test_a_newer_listener_replaces_the_older(self):
        old = self.listen("bbb", "dev")
        self.listen("bbb", "dev")
        self.assertEqual(self.event(old)["event"], "replaced")
        self.assertEqual(old.wait(5), 0)
        self.assertTrue(self.sessions()["bbb"]["listening"])

    def test_long_messages_are_cut_and_readable_whole(self):
        a = self.listen("aaa", "jira")
        self.listen("bbb", "dev")
        body = "x" * 5000
        self.run_cli("--session", "bbb", "send", "aaa", stdin=body)
        got = self.event(a)
        self.assertEqual(len(got["body"]), 200)
        self.assertLess(list(got).index("cut"), list(got).index("body"))
        self.assertEqual(self.run_cli("--session", "aaa", "read", str(got["id"])).stdout, body + "\n")

    def test_refusals(self):
        self.listen("aaa", "jira")
        for args, reason in (
            (("--session", "ccc", "send", "aaa", "hi"), "not in this room"),
            (("--session", "aaa", "send", "ccc", "hi"), "not in this room"),
            (("--session", "bbb", "send", "aaa", "hi"), "subscribe before"),
            (("--session", "aaa", "send", "aaa", "hi"), "to itself"),
            (("--session", "aaa", "send", "bbb", " "), "empty"),
            (("--session", "aaa", "send", "all", "hi"), "no other session"),
            (("--room", "other", "serve", "aaa", "all"), "not a session id"),
            (("send", "aaa", "hi"), "no session id"),
            (("serve", "aaa", "aaa"), "already running"),
            (("--room", "other", "serve", "aaa", "aaa"), "at least two"),
            (("--room", "other", "sessions"), "not reachable"),
        ):
            with self.subTest(args):
                result = self.run_cli(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)
        self.assertIn("is taken", self.run_cli("--session", "bbb", "listen", "jira").stdout)

    def test_a_listener_says_when_the_room_stops(self):
        a = self.listen("aaa", "jira")
        self.server.kill()
        self.assertEqual(self.event(a)["event"], "closed")
        self.assertEqual(a.wait(5), 1)

    def test_the_socket_is_for_this_user_only(self):
        mode = stat.S_IMODE(os.stat(f"{self.folder}/main.sock").st_mode)
        self.assertEqual(mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
