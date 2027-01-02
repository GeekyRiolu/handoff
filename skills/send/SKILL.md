---
name: send
description: Hand a self-contained job to the user's free Codex, Antigravity or OpenCode limits instead of a Claude subagent. Use whenever you would start a subagent, for any kind of work (research, exploring code, reviews, fixes, tests), when the user says "hand this off", "use codex", "use antigravity" or "use opencode", or asks what free limit is left.
argument-hint: "[job to hand off]"
allowed-tools: Bash(handoff *)
---

# Hand off a job

The `handoff` command gives a job to another coding agent the user is signed in to, so it doesn't use their Claude limit. If the user gave a job here, hand off that one: $ARGUMENTS

1. **Write a brief to a file** with the Write tool, in your scratchpad or a temporary folder, as complete as a prompt for one of your own subagents. The worker can't see this conversation. Start with a short title line, since the user sees the brief in the worker's window. Then give the goal, the relevant files and folders, what is already known or ruled out, constraints, and how to check the result. Never include passwords, keys or other secrets.
2. **Run it** with Bash and `run_in_background: true`, as the only command in that call:

   ```
   handoff /path/to/brief.md
   ```

   Put nothing before or after it: no `cd`, `cat`, variables, pipes or redirects. The permission rule `Bash(handoff *)` only matches the command on its own, and without a match auto mode can block the job.

   - `--read-only` for research, exploration and review.
   - `--dir FOLDER` if the project isn't the current folder. Needed for edits when you are in the home folder.
   - `--resume ID` to follow up with the same worker. The ID is at the end of each report.
   - `--to codex`, `--to agy` or `--to opencode` only if the user asks for one in particular.
   - `--status` shows what is left.
   - `--minutes N` for a long job. The default is 45, and the worker is stopped after that.
3. **Several independent jobs** can run at once: start one `handoff` for each. They are shared out on their own, one on each worker before any gets a second. Don't give two workers the same files to edit.
4. **You are responsible for the result.** Read the diff and run the checks yourself before you say it's done, and say which worker did it.

Workers can edit project files and run commands. Commits and pushes are switched off for them, so leave that out of briefs and do it yourself if the user wants it.

## When it doesn't work

- **Exit code 75:** no worker can take this job, because they're out of limit, not set up, or the folder is on the user's skip list. Use your own subagent.
- **Exit code 1:** read the message. Look for partly done edits, then do the job yourself, or use your own subagent with `CLAUDE-ONLY: the workers failed` as the first line of its prompt. If the user closed the worker's window, ask before starting the job again.
- **Auto mode or the user blocked it:** don't look for another way to send the job. Do it yourself, or use your own subagent with `CLAUDE-ONLY: handoff was blocked` as the first line of its prompt. Tell the user what was blocked, and that `/handoff:setup` can allow it.
- **The job needs something only you have** (MCP servers, a browser, artifacts, your skills, or this conversation's history): use your own subagent, and start its prompt with `CLAUDE-ONLY: ` and the reason.
- **No worker is set up:** offer the `/handoff:setup` skill.
