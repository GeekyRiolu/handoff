<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/banner-still.webp">
    <img src="assets/banner.webp" alt="Handoff. Claude shares the work, so its own limit lasts. Four small characters stand on a desk. Claude throws one job each to Codex, OpenCode and Antigravity. They do them, each in their own way, and throw them back with a tick." width="100%">
  </picture>
</h1>

<p align="center">
  <a href="https://github.com/GeekyRiolu/handoff/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/GeekyRiolu/handoff/test.yml?branch=main&style=flat-square&label=tests&labelColor=0B0D16" alt="Tests"></a>
  <a href=".claude-plugin/plugin.json"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FGeekyRiolu%2Fhandoff%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&style=flat-square&label=version&color=2B3050&labelColor=0B0D16" alt="Version"></a>
  <img src="https://img.shields.io/badge/Claude_Code-plugin-2B3050?style=flat-square&labelColor=0B0D16" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/runs_on-Linux_%7C_macOS_%7C_WSL-2B3050?style=flat-square&labelColor=0B0D16" alt="Runs on Linux, macOS and WSL">
  <img src="https://img.shields.io/badge/python-3.9%2B-2B3050?style=flat-square&labelColor=0B0D16" alt="Python 3.9 or newer">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/GeekyRiolu/handoff?style=flat-square&color=2B3050&labelColor=0B0D16" alt="MIT license"></a>
</p>

<p align="center">
  When Claude Code would start a subagent, Handoff passes the job to your free<br>
  <b>Codex</b>, <b>Antigravity</b> or <b>OpenCode</b> limit instead. Claude writes the brief, they do the work, Claude checks it.
</p>

<p align="center">
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#use">Use</a> &nbsp;·&nbsp;
  <a href="#before-you-use-it-on-anything-private">Privacy</a> &nbsp;·&nbsp;
  <a href="#settings">Settings</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#if-something-isnt-right">Help</a>
</p>

Codex, Antigravity and OpenCode all come with free limits. If you spend your day in Claude Code, those mostly sit there unused, while every side job eats into your Claude limit. Handoff puts the free ones to work and keeps Claude for the main thing.

https://github.com/user-attachments/assets/8442adb7-ae92-4576-b237-66f04fece1e4

<p align="center"><sub>An invented API falls over under load. Claude splits up the job, and when Antigravity runs out, the other two carry it.</sub></p>

<table>
  <tr><td width="30%"><b>You can watch</b></td><td>Each job opens in the worker's own app, in a window or tmux pane, and you can type to it.</td></tr>
  <tr><td width="30%"><b>Jobs spread out</b></td><td>Three jobs at once become one Codex, one Antigravity and one OpenCode, not three of the same.</td></tr>
  <tr><td width="30%"><b>It moves on</b></td><td>If a worker runs out partway, another one carries on. When all are out, Claude uses its own subagents as usual.</td></tr>
  <tr><td width="30%"><b>Workers stay at their desk</b></td><td>They can change the project and temporary files, but not the rest of your computer, and they can't commit or push in your project.</td></tr>
</table>

## Install

You need [Claude Code](https://code.claude.com), Python 3.9 or newer, and Linux or macOS. On Windows, use WSL.

**1. Add the plugin.** In a terminal:

```sh
claude plugin marketplace add GeekyRiolu/handoff
claude plugin install handoff@handoff
```

**2. Start Claude Code.** It tells you which workers are missing and how to get them. You need **at least one**. They are separate apps, and Handoff doesn't install anything without asking you.

| Worker | Install | Sign in | What's free |
|:--|:--|:--|:--|
| **OpenCode**<br>quickest start | `curl -fsSL https://opencode.ai/v2/install \| bash` | Not needed for the free models | Free models with a daily limit |
| **Codex** | `curl -fsSL https://chatgpt.com/codex/install.sh \| sh` | `codex login`<br>ChatGPT account | A usage limit on the Free plan |
| **Antigravity** | `curl -fsSL https://antigravity.google/cli/install.sh \| bash` | `agy login`<br>Google account | A weekly limit on the $0 plan |

**3. Let Claude help.** Type this, and Claude installs the ones you want, helps you sign in, and runs a small test job:

```
/handoff:setup
```

> [!TIP]
> **Or let Claude do all of it.** Paste this into Claude Code:
>
> Install the handoff plugin for me: run `claude plugin marketplace add GeekyRiolu/handoff` and then `claude plugin install handoff@handoff`. Then tell me to run `/reload-plugins` followed by `/handoff:setup`.

<details>
<summary><b>More than one Claude?</b></summary>

If you keep several Claude Code setups in separate folders, whatever they're called, install the plugin once in each. Use the command you start that one with, or name its folder:

```sh
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin marketplace add GeekyRiolu/handoff
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin install handoff@handoff
```

Settings, limits and running jobs are shared between them, so you only set up the workers once.

</details>

<details>
<summary><b>Update or remove it</b></summary>

```sh
claude plugin marketplace update handoff && claude plugin update handoff@handoff
```

To remove it, run `claude plugin uninstall handoff@handoff`. Its own files are in `~/.config/handoff` and `~/.local/state/handoff`.

</details>

## Use

There's nothing to remember. Once it's installed, Claude hands work off by itself. You can also ask for it:

| Say | What happens |
|:--|:--|
| `/handoff:send review my last change for bugs` | Hands off that job |
| "Use Codex to write tests for this" | Picks the worker you name |
| "How much free limit do I have left?" | Shows what each worker has left |

A worker's window closes about a minute after its job ends, unless you're in it or carried on talking. A job is stopped after 45 minutes unless Claude sets a longer time.

To use it from your own terminal too, clone this repo and run `bin/handoff --help`.

## Before you use it on anything private

> [!IMPORTANT]
> Jobs send project files to OpenAI, Google, or the companies behind OpenCode's models, and Claude starts them without asking you each time.

- **ChatGPT:** personal plans may train on your content unless you turn off [Improve the model for everyone](https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance) in Data controls.
- **Antigravity:** check the telemetry choice in its [settings](https://antigravity.google/docs/settings/).
- **OpenCode:** Handoff leaves out free models whose [policy](https://opencode.ai/docs/zen) says they may use your data to improve or train a model. See [`data/opencode-models`](data/opencode-models).
- **Work code:** ask your employer first.

**To keep a folder out,** add its path to `~/.config/handoff/skip`, one per line. Jobs in that folder, or in a folder that contains it, then stay with Claude.

**Use your own accounts,** one per service. OpenAI's terms, for example, don't allow [several accounts to get around limits, or sharing one](https://openai.com/policies/sign-in-with-chatgpt-terms/).

### What workers can and can't do

- **They can read most of your computer,** not just the project. Antigravity and OpenCode can't see common places for sign-ins, such as SSH keys, cloud logins, browser profiles and your Claude and Codex setups. Codex can, but its commands have no internet access.
- **`.env` files in a project aren't locked away.** Workers are told not to open them, and only OpenCode is also blocked from it.
- **They follow a project's own instructions** in `AGENTS.md` and `CLAUDE.md`, so don't use this on code from people you don't trust.
- **Records stay on your computer.** Background jobs are logged in `~/.local/state/handoff/logs` for two weeks, and each app keeps its own history.

## Settings

`handoff --config` shows them all, and `handoff --config KEY=VALUE` changes one. Or just ask Claude to change it.

| Setting | Default | What it does |
|:--|:--|:--|
| `window` | `auto` | `off` runs jobs in the background |
| `trust` | `ask` | `always` answers Codex's and Antigravity's "Do you trust this folder?" for you. Trusting a folder lets settings inside it run code. With `ask`, a job you don't answer within a minute runs in the background instead |
| `sandbox` | `required` | `optional` uses Antigravity and OpenCode even where they can't be sandboxed. In testing, Antigravity's own rules didn't keep it inside the project |
| `redirect` | `on` | `off` stops redirecting Claude's subagents |
| `effort` | `medium` | `low` or `high` |
| `codex` `agy` `opencode` | `on` | `off` stops using that worker |

## How it works

<table>
  <tr>
    <td width="50%" valign="top"><img src="assets/step-1.webp" alt="Claude stands by three briefs called Gateway, Queue and Database. Glowing lines link each one to the piles of code it covers." width="100%"><br><b>Claude has work to share</b><br>It writes a brief instead of starting a subagent.</td>
    <td width="50%" valign="top"><img src="assets/step-2.webp" alt="Codex has 60% left, OpenCode is free and Antigravity has 12% left. Each has one brief." width="100%"><br><b>It goes to whoever is free</b><br>One job each before anyone gets a second.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="assets/step-3.webp" alt="Four windows side by side. Claude runs the tests, Codex follows a request through a map of the system, OpenCode types a fix and Antigravity reads pages floating around it." width="100%"><br><b>They do it in their own app</b><br>You can watch, and type to them.</td>
    <td width="50%" valign="top"><img src="assets/step-4.webp" alt="Claude goes along a board of findings. The real ones get a green tick, the others a red cross and then the bin." width="100%"><br><b>Claude checks it</b><br>Then you get one answer.</td>
  </tr>
  <tr>
    <td colspan="2" valign="top"><img src="assets/step-5.webp" alt="Antigravity is asleep on the heads of OpenCode and Codex, who carry on and lift the last part into place." width="100%"><br><b>If one runs out, another takes over</b><br>If everyone is out, Claude uses its own subagent.</td>
  </tr>
</table>

- **A hook** stops Claude's own subagent calls while a worker has limit left, and tells Claude what to do instead. If anything goes wrong in the hook, the call goes through.
- **`bin/handoff`** picks the worker, starts its app, follows the app's own session record, and prints the final report for Claude.
- **The sandbox** is bubblewrap on Linux and `sandbox-exec` on macOS for Antigravity and OpenCode, and Codex's own for Codex. Handoff tests it on your machine before relying on it. It guards against mistakes, not against software that is trying to break out.
- **Limits** come from Codex and Antigravity themselves. OpenCode has no meter, so Handoff notices when a model says it's out, moves to the next one, and tries again later.

## If something isn't right

Run `handoff --doctor`, or ask Claude to. Common causes:

| What you see | What to do |
|:--|:--|
| "Can't be sandboxed here" on Linux | Install the `bubblewrap` package. Ubuntu 24.04 and later also stop normal users from creating sandboxes by default |
| No window opens | Windows work with tmux, Hyprland, common Linux terminals, Terminal and iTerm. Over SSH without tmux, jobs run in the background |
| Claude asks permission for every job | Add `Bash(handoff *)` to `permissions.allow` in your Claude Code settings |
| Auto mode blocks a job | Update to 0.1.3 or later, then add the same rule. `/handoff:setup` can do it for you, with one more for auto mode. To let a single job through, open `/permissions` and then **Recently blocked** |
| A worker stopped working after an update | This was tested with Codex 0.180, Antigravity CLI 1.6 and OpenCode 2.6. OpenCode 1 doesn't work |

Still stuck? [Open an issue](https://github.com/GeekyRiolu/handoff/issues) with what `handoff --doctor` prints.

## Development

```sh
python3 -m unittest discover tests
```

The tests use stand-ins for the three workers, so they need no accounts and use no limits. They run on Linux and macOS for every change.

<p align="center">
  <img src="assets/logo.png" alt="" width="72"><br>
  <sub><a href="LICENSE">MIT licensed</a>. Not affiliated with Anthropic, OpenAI, Google or OpenCode.<br>Their names and logos, and Claude's mascot, belong to them.</sub>
</p>
