# Handoff

**Save your Claude usage.** When Claude Code would start a subagent, Handoff gives the job to your free Codex, Antigravity or OpenCode limit instead. Claude writes the brief, the other agent does the work, and Claude checks the result.

- **You can watch.** Each job opens in the worker's own app, in a window or tmux pane, and you can type to it.
- **Jobs spread out.** Three jobs at once become one Codex, one Antigravity and one OpenCode, not three of the same.
- **It moves on.** If a worker runs out partway, the job carries on with another. When all of them are out, Claude uses its own subagents as usual.
- **Workers are kept in bounds.** They can change the project and temporary files, but not the rest of your computer, and they can't commit or push in your project.

## Install

You need [Claude Code](https://code.claude.com), Python 3.9 or newer, and Linux or macOS (on Windows, use WSL).

**1. Add the plugin.** In a terminal:

```
claude plugin marketplace add GeekyRiolu/handoff
claude plugin install handoff@handoff
```

**2. Start Claude Code.** It tells you which workers are missing and how to get them. **You need at least one.** They are separate apps, and Handoff doesn't install anything without asking you:

| Worker | Install | Sign in |
|---|---|---|
| OpenCode | `curl -fsSL https://opencode.ai/v2/install \| bash` | Not needed for the free models |
| Codex | `curl -fsSL https://chatgpt.com/codex/install.sh \| sh` | `codex login`, with your ChatGPT account |
| Antigravity | `curl -fsSL https://antigravity.google/cli/install.sh \| bash` | `agy login`, with your Google account |

**3. Let Claude help.** Type this, and Claude installs the ones you want, helps you sign in, and runs a small test job:

```
/handoff:setup
```

**Or let Claude do all of it.** Paste this into Claude Code:

> Install the handoff plugin for me: run `claude plugin marketplace add GeekyRiolu/handoff` and then `claude plugin install handoff@handoff`. Then tell me to run `/reload-plugins` followed by `/handoff:setup`.

**More than one Claude?** If you keep several Claude Code setups in separate folders, whatever they're called, install the plugin once in each. Use the command you start that one with, or name its folder:

```
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin marketplace add GeekyRiolu/handoff
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin install handoff@handoff
```

Settings, limits and running jobs are shared between them, so you only set up the workers once.

**What's free:** Codex has a usage limit on ChatGPT's Free plan, Antigravity has a weekly limit on its $0 plan, and OpenCode has free models with a daily limit, which change every few weeks. Paid plans work too, and give you more room.

## Use

There's nothing to remember: once it's installed, Claude hands work off by itself. You can also ask for it:

- `/handoff:send review my last change for bugs`
- "Use Codex to write tests for this"
- "How much free limit do I have left?"

A worker's window closes about a minute after its job ends, unless you're in it or carried on talking. A job is stopped after 45 minutes unless Claude sets a longer time.

To use it from your own terminal too, clone this repo and run `bin/handoff --help`.

## Before you use it on anything private

Jobs send project files to OpenAI, Google, or the companies behind OpenCode's models, and Claude starts them without asking you each time.

- **ChatGPT:** personal plans may train on your content unless you turn off [Improve the model for everyone](https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance) in Data controls.
- **Antigravity:** check the telemetry choice in its [settings](https://antigravity.google/docs/settings/).
- **OpenCode:** Handoff leaves out free models whose [policy](https://opencode.ai/docs/zen) says they may use your data to improve or train a model. See [`data/opencode-models`](data/opencode-models).
- **Work code:** ask your employer first.

To keep a folder out, add its path to `~/.config/handoff/skip`, one per line. Jobs in that folder, or in a folder that contains it, then stay with Claude.

Use your own accounts, one per service. OpenAI's terms, for example, don't allow [several accounts to get around limits, or sharing one](https://openai.com/policies/sign-in-with-chatgpt-terms/).

### What workers can and can't do

- **They can read most of your computer,** not just the project. Antigravity and OpenCode can't see common places for sign-ins, such as SSH keys, cloud logins, browser profiles and your Claude and Codex setups. Codex can, but its commands have no internet access.
- **`.env` files in a project aren't locked away.** Workers are told not to open them, and only OpenCode is also blocked from it.
- **They follow a project's own instructions** in `AGENTS.md` and `CLAUDE.md`, so don't use this on code from people you don't trust.
- **Records stay on your computer.** Background jobs are logged in `~/.local/state/handoff/logs` for two weeks, and each app keeps its own history.

## Settings

`handoff --config` shows them all, and `handoff --config KEY=VALUE` changes one.

| Setting | Default | |
|---|---|---|
| `window` | `auto` | `off` runs jobs in the background |
| `trust` | `ask` | `always` answers Codex's and Antigravity's "Do you trust this folder?" for you. With `ask`, a job you don't answer within a minute runs in the background instead. Trusting a folder lets settings inside it run code |
| `sandbox` | `required` | `optional` uses Antigravity and OpenCode even where they can't be sandboxed. In testing, Antigravity's own rules didn't keep it inside the project |
| `redirect` | `on` | `off` stops redirecting Claude's subagents |
| `effort` | `medium` | `low` or `high` |
| `codex`, `agy`, `opencode` | `on` | `off` stops using that worker |

## How it works

- **A hook** stops Claude's own subagent calls while a worker has limit left, and tells Claude what to do instead. If anything goes wrong in the hook, the call goes through.
- **`bin/handoff`** picks the worker, starts its app, follows the app's own session record, and prints the final report for Claude.
- **The sandbox** is bubblewrap on Linux and `sandbox-exec` on macOS for Antigravity and OpenCode, and Codex's own for Codex. Handoff tests it on your machine before relying on it. It guards against mistakes, not against software that is trying to break out.
- **Limits** come from Codex and Antigravity themselves. OpenCode has no meter, so Handoff notices when a model says it's out, moves to the next one, and tries again later.

## If something isn't right

Run `handoff --doctor`. Common causes:

- **"Can't be sandboxed here" on Linux:** install the `bubblewrap` package. Ubuntu 24.04 and later also stop normal users from creating sandboxes by default.
- **No window opens:** windows work with tmux, Hyprland, common Linux terminals, Terminal and iTerm. Over SSH without tmux, jobs run in the background.
- **Claude asks permission for every job:** add `Bash(handoff *)` to `permissions.allow` in your Claude Code settings.
- **A worker changed:** this was tested with Codex 0.180, Antigravity CLI 1.6 and OpenCode 2.6. OpenCode 1 doesn't work.

To remove it: `claude plugin uninstall handoff@handoff`. Its own files are in `~/.config/handoff` and `~/.local/state/handoff`.

## Development

```
python3 -m unittest discover tests
```

The tests use stand-ins for the three workers, so they need no accounts and use no limits.

MIT licensed. Not affiliated with Anthropic, OpenAI, Google or OpenCode.
