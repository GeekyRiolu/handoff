---
name: setup
description: Set up, check or change the handoff plugin, which sends Claude's subagent work to the user's free Codex, Antigravity and OpenCode limits. Use when the user wants to set up handoff, sign in to a worker or stop using one, fix a worker that isn't being used, or change how handoff behaves.
allowed-tools: Bash(handoff --doctor) Bash(handoff --status) Bash(handoff --config)
---

# Set up handoff

Go through this with the user. Keep each step short, and skip what's already done.

1. **Check what's there.** Run `handoff --doctor` and tell the user in plain words what works and what's missing. It prints the official install and sign-in command for each worker that needs one.

2. **Add workers.** One is enough, and more means more free usage. For any that are missing, ask which ones they want. OpenCode is the quickest, since its free models need no account. Then offer to run the installer from the check: show the command and wait for a yes.

   The user signs in to Codex and Antigravity themselves, in their own browser. Ask them to type the command with a `!` in front, such as `! codex login`. Never ask for a password or key. If a newly installed command isn't found, they need to open a new terminal and start Claude Code again.

   Run `handoff --doctor` again afterwards to confirm. To stop being reminded about a worker they don't want, switch it off, such as `handoff --config agy=off`.

3. **Sandbox.** If the check says it isn't available on Linux, offer to install the `bubblewrap` package with their package manager. If it can't work on their machine, explain the choice before changing anything: with `handoff --config sandbox=optional`, Antigravity and OpenCode run with only their own rules, and in testing those did not keep Antigravity inside the project folder. Codex has its own sandbox either way.

4. **Folder trust.** Codex and Antigravity ask once per folder whether the user trusts it. Ask whether they'd rather answer each time (the default) or trust every folder: `handoff --config trust=always`. Trusting a folder lets settings inside it run code, so it's only right for people who open their own or known projects.

5. **Where their code goes.** Tell them plainly: jobs send project files to OpenAI, Google or OpenCode's model hosts. On personal plans, ChatGPT may train on that unless they turn off "Improve the model for everyone" in ChatGPT's data controls, and Antigravity has its own telemetry setting. Work code may need an employer's permission. To keep a folder out, add its path to `~/.config/handoff/skip`, one per line.

6. **Permission to start jobs.** Without a rule, Claude asks before each job, and auto mode can block one, because it sends project files to another company. If they'd like jobs to start without that, show them these two entries for their user settings (`~/.claude/settings.json`, or `settings.json` in their `CLAUDE_CONFIG_DIR`), and add them only if they agree:

   ```json
   {
     "permissions": {
       "allow": ["Bash(handoff *)"]
     },
     "autoMode": {
       "allow": [
         "$defaults",
         "Running the user's own handoff command, or bin/handoff in the handoff plugin's folder, is allowed. It gives a job brief, and the project files the brief needs, to the user's own Codex, Antigravity and OpenCode accounts. Not covered: a brief or files that hold passwords, keys or other secrets."
       ]
     }
   }
   ```

   The first is enough for most jobs, in auto mode too. The second only matters in auto mode, for a job the first doesn't match, such as one started by the full path. Merge them into what is already there. `"$defaults"` keeps Claude Code's own rules, so leave it in, and `autoMode` doesn't count in a project's settings.

7. **Other Claude setups.** Ask whether they use more than one Claude Code setup, such as a second account with its own folder and command. Each needs the plugin installed once. Offer to do it, with the folder they name: `CLAUDE_CONFIG_DIR=FOLDER claude plugin marketplace add GeekyRiolu/handoff`, then `CLAUDE_CONFIG_DIR=FOLDER claude plugin install handoff@handoff`. Everything else here is shared between them.

8. **Try it.** Run one small read-only job in the current project, such as describing one file, and show them the worker's window and the report.

Other settings: `handoff --config` lists them all. To stop using one worker, set it to off, such as `handoff --config agy=off`. To switch the whole thing off for a while, use `handoff --config redirect=off`.
