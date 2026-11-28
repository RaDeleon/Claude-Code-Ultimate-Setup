# Claude-Code-Ultimate-Setup

Fully decked out Claude Code configuration. For people who spend lots of time in Claude Code in the terminal, this is for you.

## What's in here

- **`setup.md`** — a detailed spec for a polished, emoji-driven Claude Code statusline (main + subagent), with terminal-compatibility modes for universal ANSI, iTerm2, Terax, and plain-text terminals, plus a full test plan.
- **`statusline/`** — the two ready-made scripts behind the statusline's 🧾 last reply row (a Stop hook and a row script). setup.md installs them. See [`statusline/README.md`](statusline/README.md) for how they work.
- **`CLAUDE.md`** — project instructions for Claude Code so it understands the repo's purpose and conventions when working here.
- **`mods/`** — Claude Code [mods](https://code.claude.com/docs/en/plugins/mods/overview) you install as plugins. This repo is also a plugin marketplace (`.claude-plugin/marketplace.json`).

## Goal

Provide a reusable, shareable Claude Code setup — statusline, settings, hooks — that works cleanly across modern terminals (Terminal.app, iTerm2, Terax, Warp, Ghostty, WezTerm, Alacritty, VS Code) without sacrificing the full emoji HUD look.

## Setup

No install scripts to run — Claude Code does the installation for you.

1. Open [`setup.md`](setup.md) and copy its entire contents.
2. Start a Claude Code session (in any directory).
3. Paste the copied text as your prompt and send it.
4. Claude Code will back up your existing `~/.claude/statusline.sh`, `~/.claude/subagent-statusline.sh`, and `~/.claude/settings.json`, then create/update the statusline scripts, wrapper scripts, and settings described in the spec.
5. Review what Claude Code changed and try the test aliases it sets up (e.g. `cc-status-test`) to confirm the statusline renders correctly in your terminal.

## Last reply row

The statusline's last line shows what your last reply cost, summed over every API call it made, and how much plan usage it took:

```
🧾 last reply ⬆️ 108 · ⬇️ 41.4k · 🧊 8.2M (97% hit) · 🏗️ 231.4k · 53 calls · ≈$4.32 | 📈 5h +3% · 7d +1% (whole account)
```

It stays visible in Focus view (`/focus`), which hides the end-of-reply lines that hooks print. It replaces the per-call token breakdown the context line used to show: Claude Code's status line fields cover only the most recent API call, so a reply that wrote 41.4k tokens across 53 calls showed as `⬇️ 1k`. Details, manual install and troubleshooting are in [`statusline/README.md`](statusline/README.md).

## Mods

Mods run inside Claude Code (the terminal and the Desktop app's Code tab) and need Claude Code 2.1.287 or later. Add this repo as a marketplace once, then install the mods you want:

```bash
claude plugin marketplace add RaDeleon/Claude-Code-Ultimate-Setup
claude plugin install ultimate-hud@ultimate-setup
```

| Mod | What it does |
| --- | --- |
| [`ultimate-hud`](mods/ultimate-hud) | Emoji HUD above the prompt: model, repo, branch, context, tokens in/out, cache hit/write %, cost and rate limits. `/hud` hides or shows it. |

## License

Apache License 2.0 — see [LICENSE](LICENSE).
