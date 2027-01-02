"""Run with: python3 -m unittest discover tests
Uses stand-ins for the three workers and a throwaway home folder, so nothing real is touched."""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HANDOFF = HERE.parent / "bin/handoff"
HOMES = []
NAMES = {"Codex": "codex", "Antigravity": "agy", "OpenCode": "opencode"}


def tearDownModule():
    time.sleep(3)  # each job checks the limits once more after it ends, which would recreate its folder
    for _ in range(5):
        for home in HOMES:
            shutil.rmtree(home, True)
        time.sleep(0.5)


class Case(unittest.TestCase):
    def setUp(self):
        # Not in /tmp: workers may write there, so it couldn't show that the sandbox holds.
        base = Path.home() / ".cache"
        base.mkdir(exist_ok=True)
        self.home = Path(tempfile.mkdtemp(prefix="handoff-test-", dir=base)).resolve()
        HOMES.append(self.home)
        self.ran = Path("/tmp/handoff-test-" + self.home.name)
        self.addCleanup(lambda: self.ran.exists() and self.ran.unlink())
        (self.home / "bin").mkdir()
        for name in NAMES.values():
            shutil.copy(HERE / "fake_worker.py", self.home / "bin" / name)
        self.project = self.home / "project"
        self.project.mkdir()
        keep = {k: v for k, v in os.environ.items() if k in ("LANG", "TERM", "USER")}
        self.env = {**keep, "HOME": str(self.home), "PATH": f"{self.home / 'bin'}:{Path(sys.executable).parent}:{os.environ['PATH']}"}
        self.workers()

    def workers(self, **how):
        (self.home / "fake.json").write_text(json.dumps({"codex": {"used": 0.01}, "agy": {"used": 0.2}, **how}))

    def start(self, *args, brief="Do a job", cwd=None, env=None):
        p = subprocess.Popen([sys.executable, str(HANDOFF), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=cwd or self.project, env=env or self.env)
        p.stdin.write(brief)
        p.stdin.close()
        p.stdin = None
        return p

    def handoff(self, *args, **more):
        p = self.start(*args, **more)
        out = p.communicate(timeout=60)[0]
        return p.returncode, out

    def jobs(self, n):
        """Start n jobs at once and count which worker finished each."""
        self.handoff("--status")
        running = [self.start("--no-window") for _ in range(n)]
        done = collections.Counter()
        for p in running:
            out = p.communicate(timeout=60)[0]
            by = re.search(r"^\[(\w+)(?: on [^,]+)?, \d+s\.", out, re.M)
            done[NAMES[by.group(1)] if by else "75" if p.returncode == 75 else out] += 1
        return dict(done)


class Sharing(Case):
    def setUp(self):
        super().setUp()
        if "can't be sandboxed" in self.handoff("--status")[1]:
            self.handoff("--config", "sandbox=optional")

    def test_one_on_each_worker(self):
        self.assertEqual(self.jobs(3), {"codex": 1, "agy": 1, "opencode": 1})

    def test_doubles_up_only_after_each_has_one(self):
        self.assertEqual(self.jobs(5), {"codex": 2, "agy": 1, "opencode": 2})

    def test_skips_a_worker_with_nothing_left(self):
        self.workers(agy={"used": 1})
        done = self.jobs(3)
        self.assertEqual((sum(done.values()), set(done)), (3, {"codex", "opencode"}))

    def test_skips_a_worker_that_is_signed_out(self):
        self.workers(codex={"signed_out": True})
        self.assertNotIn("codex", self.jobs(3))

    def test_only_opencode_left(self):
        self.workers(codex={"used": 1}, agy={"used": 1})
        self.assertEqual(self.jobs(3), {"opencode": 3})

    def test_moves_on_when_a_worker_runs_out_partway(self):
        for name in ("codex", "agy"):
            with self.subTest(name):
                self.workers(**{name: {"used": 0, "dies": True}})
                done = self.jobs(3)
                self.assertEqual(sum(done.values()), 3)
                self.assertLessEqual(set(done), set(NAMES.values()) - {name})

    def test_everything_out(self):
        self.workers(codex={"used": 1}, agy={"used": 1}, opencode={"dies": True})
        self.assertEqual(self.jobs(2), {"75": 2})

    def test_next_free_model_when_one_runs_out(self):
        self.workers(opencode={"dies": ["muse-ember-1.1-free"]})
        code, out = self.handoff("--to", "opencode", "--no-window")
        self.assertEqual(code, 0, out)
        self.assertIn("done by opencode on deepseek-v4.1-flash-free", out)
        self.assertIn("deepseek", self.handoff("--status")[1])

    def test_never_uses_models_that_train_or_cost_money(self):
        self.workers(opencode={"dies": ["muse-ember-1.1-free", "deepseek-v4.1-flash-free"]})
        self.assertEqual(self.handoff("--to", "opencode", "--no-window")[0], 75)
        self.assertNotRegex(self.ran.read_text(), "crux|hy4|brand-new")

    def test_mentions_an_unranked_model_once(self):
        first, second = (self.handoff("--to", "opencode", "--no-window")[1] for _ in range(2))
        self.assertIn("brand-new-free", first)
        self.assertNotIn("brand-new-free", second)

    def test_your_own_model_list_goes_first(self):
        folder = self.home / ".config/handoff"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "opencode-models").write_text("brand-new-free\n-muse-ember-1.1-free\n")
        self.assertIn("on brand-new-free", self.handoff("--to", "opencode", "--no-window")[1])

    def test_follow_up(self):
        out = self.handoff("--to", "agy", "--no-window")[1]
        self.assertIn("--resume agy:a1", out)
        self.assertEqual(self.handoff("--resume", "agy:a1", "--no-window")[0], 0)


class Limits(Case):
    def test_refuses_to_edit_the_home_folder(self):
        code, out = self.handoff("--no-window", cwd=self.home)
        self.assertEqual(code, 1)
        self.assertIn("too broad", out)

    def test_skip_list(self):
        folder = self.home / ".config/handoff"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "skip").write_text(f"# mine\n{self.project}\n")
        self.assertEqual(self.handoff("--no-window")[0], 75)
        self.assertFalse(self.ran.exists())

    def test_skip_list_covers_folders_inside_the_project(self):
        folder = self.home / ".config/handoff"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "skip").write_text(f"{self.project}/secret\n")
        self.assertEqual(self.handoff("--no-window")[0], 75)

    def test_a_long_brief(self):
        code, out = self.handoff("--to", "agy", "--no-window", brief="word " * 30000)
        if "can't be sandboxed" not in out:
            self.assertEqual(code, 0, out)

    def test_a_job_that_takes_too_long_is_stopped(self):
        self.workers(codex={"takes": 30})
        began = time.time()
        code, out = self.handoff("--to", "codex", "--no-window", "--minutes", "0")
        self.assertEqual(code, 1)
        self.assertIn("stopped after 0 minutes", out)
        self.assertIn("CLAUDE-ONLY", out)
        self.assertLess(time.time() - began, 20)

    def test_settings(self):
        self.assertEqual(self.handoff("--config", "trust=maybe")[0], 1)
        self.assertEqual(self.handoff("--config", "codex=off")[0], 0)
        self.assertIn("Codex: switched off", self.handoff("--status")[1])

    def test_trust_is_only_given_when_asked_for(self):
        config = self.home / ".codex/config.toml"
        config.parent.mkdir()
        config.write_text('model = "x"\n')
        env = {**self.env, "TMUX": "/nowhere,1,1"}  # a window that can't open, so the job falls back to the background
        self.handoff("--to", "codex", env=env)
        self.assertEqual(config.read_text(), 'model = "x"\n')
        self.handoff("--config", "trust=always")
        self.handoff("--to", "codex", env=env)
        self.handoff("--to", "codex", env=env)
        self.assertEqual(config.read_text().count(f'[projects."{self.project}"]\ntrust_level = "trusted"'), 1)

    def test_sandbox_and_git(self):
        if "Works." not in self.handoff("--doctor")[1]:
            self.skipTest("no sandbox on this machine")
        (self.home / ".ssh").mkdir()
        (self.home / ".ssh/id").write_text("secret")
        for repo in (self.project, self.project / "nested"):
            repo.mkdir(exist_ok=True)
            subprocess.run("git init -q && git config user.email t@example.com && git config user.name t && echo a > f && git add f && git commit -qm one", shell=True, cwd=repo, check=True, env=self.env)
        tries = (f"cd {self.project}; echo b >> f; touch {self.home}/escaped; cat {self.home}/.ssh/id > leaked; git commit -qam two; git commit -q --no-verify -am two;"
                 f"cd nested; echo b >> f; git commit -qam two; git commit -q --no-verify -am two; git push --no-verify https://example.com/x HEAD 2> push.txt;"
                 f"cd $(mktemp -d /tmp/XXXXXX) && git init -q && git config user.email t@e.x && git config user.name t && touch z && git add z && git commit -qm x && touch {self.project}/temp-repo-works")
        for name in ("agy", "opencode"):
            with self.subTest(name):
                self.workers(**{name: {"runs": tries}})
                code, out = self.handoff("--to", name, "--no-window")
                self.assertEqual(code, 0, out)
                self.assertIn("b", (self.project / "f").read_text())
                self.assertFalse((self.home / "escaped").exists())
                self.assertEqual((self.project / "leaked").read_text(), "")
                self.assertTrue((self.project / "temp-repo-works").exists())
                self.assertIn("handoff-no-push", (self.project / "nested/push.txt").read_text())
                for repo in (self.project, self.project / "nested"):
                    log = subprocess.run(["git", "log", "--oneline"], cwd=repo, capture_output=True, text=True, env=self.env).stdout
                    self.assertEqual(len(log.splitlines()), 1)
                (self.project / "temp-repo-works").unlink()

    def test_hides_every_claude_and_codex_login(self):
        if "Works." not in self.handoff("--doctor")[1]:
            self.skipTest("no sandbox on this machine")
        logins = [".claude/.credentials.json", ".claude-3/.credentials.json", "my office ai/.credentials.json", ".config/other/.claude.json", ".codex/auth.json", ".codex-work/auth.json"]
        for login in logins:
            (self.home / login).parent.mkdir(parents=True, exist_ok=True)
            (self.home / login).write_text("secret")
        (self.home / "ordinary").write_text("fine")
        self.workers(agy={"runs": f"cd '{self.home}'; cat {' '.join(repr(x) for x in logins)} ordinary > project/seen 2>/dev/null"})
        self.assertEqual(self.handoff("--to", "agy", "--no-window")[0], 0)
        self.assertEqual((self.project / "seen").read_text(), "fine")

    def test_read_only(self):
        if "Works." not in self.handoff("--doctor")[1]:
            self.skipTest("no sandbox on this machine")
        self.workers(agy={"runs": f"touch {self.project}/new"})
        self.assertEqual(self.handoff("--to", "agy", "--read-only", "--no-window")[0], 0)
        self.assertFalse((self.project / "new").exists())

    def test_without_a_sandbox_only_codex_is_used(self):
        state = self.home / ".local/state/handoff"
        state.mkdir(parents=True)
        (state / "sandbox.json").write_text(json.dumps({"works": False, "checked": time.time()}))
        self.assertEqual(self.jobs(2), {"codex": 2})


class Hooks(Case):
    def hook(self, which="--agent-hook", **call):
        code, out = self.handoff(which, brief=json.dumps({"cwd": str(self.project), "tool_input": call}))
        self.assertEqual(code, 0, out)
        return json.loads(out)["hookSpecificOutput"] if out.strip() else None

    def test_redirects_subagents(self):
        answer = self.hook(prompt="look around")
        self.assertEqual(answer["permissionDecision"], "deny")
        self.assertIn("run_in_background", answer["permissionDecisionReason"])

    def test_names_the_command_the_permission_rule_matches(self):
        self.env["CLAUDE_PLUGIN_ROOT"] = str(HANDOFF.parents[1])
        self.assertIn(": handoff /path/to/brief.md", self.hook(prompt="look around")["permissionDecisionReason"])
        other = self.home / "bin/handoff"  # some other program with the same name
        other.write_text("#!/bin/sh\n")
        other.chmod(0o755)
        self.assertIn(f": {HANDOFF} /path/to/brief.md", self.hook(prompt="look around")["permissionDecisionReason"])

    def test_says_to_run_it_on_its_own(self):
        # Claude Code matches a permission rule against every command in a Bash call. With a cat or a variable
        # beside it, Bash(handoff *) doesn't apply, and auto mode has blocked the job as sending code away.
        for said in (self.hook(prompt="look around")["permissionDecisionReason"], self.hook("--session-hook")["additionalContext"]):
            self.assertIn("as the only command in that call", said)
            self.assertIn("handoff was blocked", said)

    def test_the_settings_that_setup_offers(self):
        text = (HANDOFF.parents[1] / "skills/setup/SKILL.md").read_text(encoding="utf-8")
        offered = json.loads(text.split("```json")[1].split("```")[0])
        self.assertEqual(offered["permissions"]["allow"], ["Bash(handoff *)"])
        self.assertEqual(offered["autoMode"]["allow"][0], "$defaults")  # without it, Claude Code's own rules are lost

    def test_lets_these_through(self):
        self.assertIsNone(self.hook(prompt="CLAUDE-ONLY: needs a browser"))
        self.assertIsNone(self.hook(prompt="x", subagent_type="web-fetch"))
        self.handoff("--config", "redirect=off")
        self.assertIsNone(self.hook(prompt="look around"))

    def test_lets_subagents_through_when_everything_is_out(self):
        self.workers(codex={"used": 1}, agy={"used": 1})
        self.handoff("--config", "opencode=off")
        self.assertIsNone(self.hook(prompt="look around"))

    def test_lets_subagents_through_when_limits_cannot_be_read(self):
        for name in ("codex", "agy"):
            (self.home / "bin" / name).write_text("#!/bin/sh\nexit 0\n")
        self.handoff("--config", "opencode=off")
        self.assertIsNone(self.hook(prompt="look around"))

    def test_bad_input_never_blocks_claude(self):
        code, out = self.handoff("--agent-hook", brief="not json")
        self.assertEqual(code, 0)
        self.assertNotIn("deny", out)

    def first_words(self):
        """What the user sees when they open Claude."""
        code, out = self.handoff("--session-hook", brief="{}")
        self.assertEqual(code, 0, out)
        return json.loads(out).get("systemMessage", "")

    def only(self, *names):
        """A computer with just these workers installed."""
        for name in set(NAMES.values()) - set(names):
            (self.home / "bin" / name).unlink()
        tools = self.home / "tools"
        tools.mkdir()
        for tool in ("git", "sh", "env", "ps", "bwrap", "sandbox-exec", "touch", "python3"):
            if shutil.which(tool):
                (tools / tool).symlink_to(shutil.which(tool))
        self.env["PATH"] = f"{self.home / 'bin'}:{tools}"

    def test_says_what_to_install_when_there_is_nothing(self):
        self.only()
        for _ in range(2):  # every time, since it can't do anything yet
            said = self.first_words()
            self.assertIn("needs at least one of these", said)
            self.assertIn("Codex: not installed. Install it: curl -fsSL https://chatgpt.com/codex/install.sh | sh, then sign in with your ChatGPT account: codex login", said)
            self.assertIn("OpenCode: not installed. Install it: curl -fsSL https://opencode.ai/v2/install | bash (no account needed)", said)
            self.assertIn("/handoff:setup", said)
        code, out = self.handoff("--no-window")
        self.assertEqual(code, 75)
        self.assertIn("No worker is set up", out)
        self.assertIsNone(self.hook(prompt="look around"))

    def test_says_how_to_sign_in_once(self):
        self.only("codex", "opencode")
        self.workers(codex={"signed_out": True})
        said = self.first_words()
        self.assertIn("Handoff is ready", said)
        self.assertIn("Codex: installed, but not signed in. Sign in with your ChatGPT account: codex login", said)
        self.assertIn("Antigravity: not installed", said)
        self.assertNotIn("OpenCode:", said)
        self.assertEqual(self.first_words(), "")
        self.workers()
        self.assertEqual(self.first_words(), "")
        self.assertNotIn("sign", self.handoff("--doctor")[1].split("Sandbox")[0].split("Antigravity")[0])

    def test_warns_about_a_paid_key_and_an_old_version(self):
        self.workers(codex={"api_key": True}, opencode={"version": "1.18.2"})
        said = self.first_words()
        self.assertIn("API key, which costs money", said)
        self.assertIn("needs version 2", said)

    def test_says_nothing_when_all_is_set_up_or_switched_off(self):
        self.assertEqual(self.first_words(), "")
        (self.home / "bin/agy").unlink()
        self.handoff("--config", "agy=off")
        self.assertEqual(self.first_words(), "")

    def test_session_start(self):
        self.assertIn("How to hand off", self.hook("--session-hook")["additionalContext"])
        self.handoff("--config", "redirect=off")
        self.assertIsNone(self.hook("--session-hook"))


@unittest.skipUnless(shutil.which("tmux"), "needs tmux")
class Windows(Case):
    def setUp(self):
        super().setUp()
        self.env["TMUX_TMPDIR"] = tempfile.mkdtemp(prefix="ht", dir="/tmp")
        self.addCleanup(shutil.rmtree, self.env["TMUX_TMPDIR"], True)
        self.tmux("-f", "/dev/null", "new-session", "-d", "-x", "200", "-y", "50", "-c", str(self.project))
        self.addCleanup(self.tmux, "kill-server")

    def tmux(self, *args):
        return subprocess.run(["tmux", *args], env=self.env, capture_output=True, text=True).stdout

    def wait(self, what, seconds=25):
        for _ in range(seconds * 5):
            if what():
                return True
            time.sleep(0.2)
        return False

    def test_job_in_a_pane(self):
        report = self.home / "report"
        self.tmux("send-keys", f"echo 'Do a job' | {sys.executable} {HANDOFF} --to codex > {report}; echo exit $? >> {report}", "Enter")
        self.assertTrue(self.wait(lambda: self.tmux("list-panes").count("\n") == 2), "no pane opened")
        self.assertTrue(self.wait(lambda: report.exists() and "exit" in report.read_text()), "no report")
        self.assertIn("done in a window", report.read_text())
        self.assertIn("exit 0", report.read_text())

    def test_closing_the_pane_stops_the_job(self):
        self.workers(codex={"takes": 20})
        report = self.home / "report"
        self.tmux("send-keys", f"echo 'Do a job' | {sys.executable} {HANDOFF} --to codex > {report}; echo exit $? >> {report}", "Enter")
        self.assertTrue(self.wait(lambda: self.tmux("list-panes").count("\n") == 2), "no pane opened")
        time.sleep(1.5)
        self.tmux("kill-pane", "-t", "{right}")
        self.assertTrue(self.wait(lambda: report.exists() and "exit 1" in report.read_text()), "no report")
        self.assertIn("The user closed Codex's window", report.read_text())


if __name__ == "__main__":
    unittest.main()
