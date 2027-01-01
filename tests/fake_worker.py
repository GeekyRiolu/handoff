#!/usr/bin/env python3
"""Stands in for codex, agy and opencode in the tests, so they cost nothing and need no accounts.
~/fake.json says how each one behaves: {"codex": {"used": 0.1, "dies": true, "signed_out": true}, ...}"""
import json
import os
import re
import sys
import time
from pathlib import Path

me, args, home = Path(sys.argv[0]).name, sys.argv[1:], Path.home()
mine = json.loads((home / "fake.json").read_text()).get(me, {})
line = " ".join(args)
FREE = {"input": 0, "output": 0}


def say(**data):
    print(json.dumps(data), flush=True)


if "--version" in args:
    print(f"{me} {mine.get('version', '9.9.9')}")
elif me == "codex" and "app-server" in args:
    for row in sys.stdin:
        message = json.loads(row)
        if message.get("id") == 1:
            say(id=1, result={})
        elif message.get("id") == 2 and mine.get("signed_out"):
            say(id=2, error={"message": "authentication required"})
        elif message.get("id") == 2:
            say(id=2, result={"rateLimits": {"primary": {"usedPercent": mine.get("used", 0) * 100, "resetsAt": time.time() + 9999}}})
elif args[:1] == ["login"]:
    print("Logged in using an API key" if mine.get("api_key") else "Logged in using ChatGPT")
    sys.exit(1 if mine.get("signed_out") else 0)
elif me == "agy" and args[:1] == ["usage"]:
    bucket = {"remaining_fraction": 1 - mine.get("used", 0), "reset_time": "2099-01-01T00:00:00Z"}
    say(command={"data": {"groups": [{"name": "Gemini Models", "buckets": [bucket]}]}})
elif me == "opencode" and args[:1] == ["api"]:
    models = [dict(id=m, name=m, cost=[FREE]) for m in ("muse-ember-1.1-free", "deepseek-v4.1-flash-free", "crux-alpha-free", "brand-new-free")]
    models.append(dict(id="hy4-flash-free", name="not free any more", cost=[{"input": 1, "output": 2}]))
    say(data=[dict(m, providerID="opencode", status="active", enabled=True, variants=["low", "medium"]) for m in models])
else:  # a job
    model = (re.search(r"opencode/([\w.-]+)", line + os.environ.get("OPENCODE_CONFIG_CONTENT", "")) or [None, ""])[1]
    dies = mine.get("dies") is True or model in (mine.get("dies") or []) if me == "opencode" else mine.get("dies")
    with open("/tmp/handoff-test-" + home.name, "a") as f:
        f.write(f"{me} {model}\n")
    window = me == "codex" and "exec" not in args
    prompt = sys.stdin.read() if me == "codex" and not window else args[-1]
    time.sleep(0.5 if dies else mine.get("takes", 1.5))
    if mine.get("runs"):  # a shell command to try, to test what workers are kept from doing
        os.system(mine["runs"])
    if window:
        folder = home / ".codex/sessions/2027/01/01"
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "rollout-x-01234567-89ab-cdef-0123-456789abcdef.jsonl", "a") as f:
            f.write(json.dumps({"type": "response_item", "payload": {"text": prompt}}) + "\n")
            f.write(json.dumps({"type": "event_msg", "payload": {"type": "task_complete", "last_agent_message": "done in a window"}}) + "\n")
        time.sleep(30)
    elif me == "codex":
        if dies:
            sys.exit("ERROR: You've hit your usage limit.")
        print("session id: 01234567-89ab-cdef-0123-456789abcdef")
        Path(args[args.index("-o") + 1]).write_text("done by codex")
    elif me == "agy":
        if dies:
            sys.exit("RESOURCE_EXHAUSTED: quota exceeded")
        say(status="SUCCESS", response="done by agy", conversation_id="a1")
    elif dies:
        say(type="error", sessionID="o1", error={"type": "provider.free-limit", "message": "Free usage limit reached."})
        sys.exit(1)
    else:
        say(type="text", sessionID="o1", part={"messageID": "m1", "text": f"done by opencode on {model}"})
