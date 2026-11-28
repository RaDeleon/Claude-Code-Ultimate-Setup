Update my existing Claude Code statusline setup.

Context:
I already have a custom Claude Code statusline setup. I want to update it so it works cleanly in any modern terminal, while keeping the full emoji HUD style I already like.

This update is specifically for:

* The main Claude Code statusline
* The subagent statusline
* Terminal compatibility across Terax, iTerm2, and other modern terminals
* A "last reply" row: tokens, cache and cost summed over the whole last reply, plus how much 5h/7d plan usage it took

Important:

* Keep the emoji style.
* Do not make this plain text.
* Do not remove my current HUD-style layout.
* Do not break my existing Claude Code settings.
* Do not remove existing MCP settings.
* Do not remove existing hooks.
* Do not remove existing permissions.
* Back up files before editing.
* Use Bash + jq for the statusline scripts. The two last-reply scripts are Python 3.9+ (standard library only) and come ready-made from this repo.
* Make all scripts executable.
* Hide missing fields gracefully instead of showing null/undefined/NaN.

Files to update:

* ~/.claude/statusline.sh
* ~/.claude/subagent-statusline.sh
* ~/.claude/settings.json
* ~/.claude/hooks/turn-tokens.py (new, downloaded from this repo)
* ~/.claude/hooks/turn-usage-row.py (new, downloaded from this repo)

Back up before editing:

* ~/.claude/statusline.sh
* ~/.claude/subagent-statusline.sh
* ~/.claude/settings.json
* ~/.claude/hooks/turn-tokens.py and ~/.claude/hooks/turn-usage-row.py, if they already exist

Use timestamped backups.

Main statusline goal:
Keep the statusline as a polished multi-line emoji HUD.

Use these emojis:

* 🤖 model
* 📁 project/repo
* 🌿 git branch
* 🧠 reasoning/thinking
* 📊 context usage
* 🪙 total tokens
* 🧾 last reply (the row with the per-reply numbers below)
* ⬆️ input tokens (last reply)
* ⬇️ output tokens (last reply)
* 🧊 cache read tokens and cache hit percentage (last reply)
* 🏗️ cache creation/write tokens (last reply)
* 📈 plan usage the last reply took (5h/7d change)
* 📏 context window size
* ⏱️ session duration/runtime
* 💰 cost
* 📝 lines changed
* 🚦 rate limit usage
* 🔄 reset time
* 🧩 subagent/task
* ⚙️ status
* 🔢 token count
* 🖥️ terminal mode

Main layout:

Line 1:
🤖 Model | 📁 Project/Repo | 🌿 Branch | 🧠 Effort/Thinking | 🖥️ Terminal Mode | 🧩 Agent if available

Line 2:
📊 Context [20-character progress bar] percent | 🪙 total/context window

Line 3:
⏱️ Session duration | 💰 Estimated cost | 📝 Lines added/removed

Line 4:
🚦 5h Claude.ai rate limit [20-character progress bar] percent | 🔄 Reset time if available

Line 5:
🚦 7d Claude.ai rate limit [20-character progress bar] percent | 🔄 Reset time if available

Line 6 (printed by ~/.claude/hooks/turn-usage-row.py, see "Last reply row" below):
🧾 last reply ⬆️ input · ⬇️ output · 🧊 cache read (hit %) · 🏗️ cache write · N calls · ≈$cost | 📈 5h +N% · 7d +N% (whole account)

Example output:
🤖 Opus 4.8 | 📁 TheOne | 🌿 main | 🧠 High | 🖥️ Terax | 🧩 main
📊 Context [███░░░░░░░░░░░░░░░░░] 16% | 🪙 155.1k/1M
⏱️ 2h 14m | 💰 $3.42 | 📝 +420/-88
🚦 5h [██████░░░░░░░░░░░░░░] 31% | 🔄 resets 1:42pm
🚦 7d [██░░░░░░░░░░░░░░░░░░] 12% | 🔄 resets Monday
🧾 last reply ⬆️ 108 · ⬇️ 41.4k · 🧊 8.2M (97% hit) · 🏗️ 231.4k · 53 calls · ≈$4.32 | 📈 5h +3% · 7d +1% (whole account)

Progress bars:

* Use a 20-character bar in full layout.
* Filled character: █
* Empty character: ░
* Use green under 70%.
* Use yellow from 70% to 89%.
* Use red at 90%+.
* In plain mode, use ASCII bars instead:
  [######--------------]

Token display:
Line 2 shows only the context bar and 🪙 total tokens/context window.

Do not put a per-call ⬆️/⬇️/🧊/🏗️/🎯 breakdown on Line 2. Those fields
(`.context_window.current_usage.*`) describe only the most recent API call, and
one reply usually makes many calls (every tool use is one). For a reply that
wrote 41.4k tokens across 53 calls, they show something like ⬇️ 1k, and their
cache-read number mostly repeats the context size that 🪙 already shows. The
🧾 last reply row (Line 6) shows those numbers summed over the whole reply
instead, so showing both would put the same items on screen twice.

If the context fields are missing, hide Line 2. Do not show broken values.

Token formatting:

* 950 → 950
* 1200 → 1.2k
* 155100 → 155.1k
* 1000000 → 1M
* 1250000 → 1.25M

Cache hit calculation:
The 🧾 row's hit percentage is worked out by turn-tokens.py over the whole reply:

cache_hit_percentage = cache_read_tokens / (input_tokens + cache_read_tokens + cache_creation_tokens) * 100

Cache writes count in the denominator because they are prompt tokens that were
not served from the cache. The script prints 0% when the denominator is zero.

Rate limits:
Show rate limit rows only if Claude Code provides the fields.

Check:

* .rate_limits.five_hour.used_percentage
* .rate_limits.five_hour.resets_at (Unix time in seconds)
* .rate_limits.seven_day.used_percentage
* .rate_limits.seven_day.resets_at (Unix time in seconds)

The field is `resets_at`, with an "s". If missing, hide those rows completely.

Last reply row:
Line 6 comes from two ready-made scripts in this repo's `statusline/` folder.
Do not rewrite them: download them, read them, and install them as they are.

* `turn-tokens.py` is a Stop hook. When a reply ends, it reads the session
  transcript, adds up the token usage of every main-conversation API call since
  the last prompt (subagents not included), estimates the cost from its built-in
  price table, and saves the result to
  ~/.claude/state/turn-usage/<session_id>.turn.json. It also prints the same
  numbers as a line under the reply ("Tokens · in … · out … · …"), which
  Claude Code hides in Focus view (/focus). That is why the numbers also go on
  the status line, which stays visible in Focus view.
* `turn-usage-row.py` is called by statusline.sh on every refresh with the same
  JSON on stdin. It prints Line 6, or nothing before the session's first reply
  has finished. It also records the 5h/7d `used_percentage` readings so it can
  show how much plan usage the reply took (📈).

Install steps:

1. Create ~/.claude/hooks/ if it is missing. Back up existing copies of the two
   files first.
2. Download both scripts:
   curl -fsSL -o ~/.claude/hooks/turn-tokens.py https://raw.githubusercontent.com/RaDeleon/Claude-Code-Ultimate-Setup/main/statusline/turn-tokens.py
   curl -fsSL -o ~/.claude/hooks/turn-usage-row.py https://raw.githubusercontent.com/RaDeleon/Claude-Code-Ultimate-Setup/main/statusline/turn-usage-row.py
3. Read both files and tell me what they do before going on.
4. chmod +x both files. Check that `python3 --version` is 3.9 or later. If
   python3 is missing, skip Line 6 and tell me.
5. Add the Stop hook to ~/.claude/settings.json (see "Claude Code settings" below).
   Add it next to any existing Stop hooks. Never replace them.
6. At the end of ~/.claude/statusline.sh, after the other lines, print Line 6:

   row_cmd=(python3 "$HOME/.claude/hooks/turn-usage-row.py")
   command -v timeout >/dev/null 2>&1 && row_cmd=(timeout 2 "${row_cmd[@]}")
   CLAUDE_STATUSLINE_TERMINAL_MODE="$mode" "${row_cmd[@]}" <<<"$input" 2>/dev/null || true

   `$mode` is the mode the script resolved (universal, iterm2, terax or plain)
   and `$input` is the JSON the script read from stdin. macOS has no `timeout`
   unless coreutils is installed, so only use it when present. Never let this
   line fail the statusline: keep the `|| true`, so a missing python3 leaves
   the exit code at 0.

What the row shows:

* ⬆️ uncached input, ⬇️ output, 🧊 cache read (with hit %), 🏗️ cache write,
  the number of API calls, and ≈$ the estimated API cost of the reply. All are
  summed over the whole reply.
* The cost is "cost n/a" for a model missing from the price table, and ends
  in "+?" when only some calls could be priced.
* 📈 is the change in the 5h and 7d plan usage between the last reading before
  the prompt and the first reading after the reply ended. Green under +2,
  yellow from +2, red from +5. "new window" means that limit window reset during
  the reply. The percentages are account-wide whole numbers, so other sessions
  on the same account count too, hence "(whole account)". The first reply of
  a session has no earlier reading, so it shows no 📈 part. The value is saved
  once measured, so later refreshes don't change it.
* 💰 on Line 3 is the session total. ≈$ on Line 6 is the last reply only.

Files it keeps in ~/.claude/state/turn-usage/ (per session): <id>.turn.json,
<id>.samples.json (readings from the last 12 hours, at most 500), and
<id>.delta.json. The Stop hook deletes files older than 7 days.

Terminal compatibility requirement:
Make this statusline work in any modern terminal first, then add optional terminal-specific behavior for iTerm2 and Terax.

Default universal mode:
The main script should be:
~/.claude/statusline.sh

This must work in:

* macOS Terminal
* iTerm2
* Terax
* Warp
* Ghostty
* WezTerm
* Alacritty
* VS Code terminal
* Any standard ANSI-compatible terminal

Default universal behavior:

* Use standard ANSI color codes only.
* Preserve emojis.
* Avoid terminal-specific escape sequences in the default mode.
* Avoid OSC sequences in the default mode.
* Avoid anything that breaks copy/paste.
* Avoid assuming a specific terminal width.
* Detect terminal width with `tput cols` when available.
* Fall back safely if `tput` is unavailable.
* Hide optional sections if space is limited.
* Never print null/undefined/NaN.

Terminal detection:
Detect terminal mode using safe environment variables such as:

* $TERM_PROGRAM
* $TERM
* $COLORTERM
* $ITERM_SESSION_ID
* $TERAX_SESSION_ID if available
* $TERAX if available
* $WT_SESSION if available
* $WEZTERM_PANE if available
* $VSCODE_INJECTION if available

Do not assume Terax exposes a specific environment variable unless confirmed locally.

Manual terminal mode override:
Support this environment variable:
CLAUDE_STATUSLINE_TERMINAL_MODE

Allowed values:

* auto
* universal
* iterm2
* terax
* plain

Behavior:

* auto: detect terminal and choose best mode
* universal: standard ANSI + emojis
* iterm2: iTerm2-friendly ANSI + emojis
* terax: Terax-friendly ANSI + emojis
* plain: minimal output, no colors, safest symbols

Default:
If missing, use:
CLAUDE_STATUSLINE_TERMINAL_MODE=auto

Show the detected/selected terminal mode on Line 1:
🖥️ Terax
🖥️ iTerm2
🖥️ Universal
🖥️ Plain

Create optional wrapper scripts:

* ~/.claude/statusline-universal.sh
* ~/.claude/statusline-iterm2.sh
* ~/.claude/statusline-terax.sh
* ~/.claude/statusline-plain.sh

Wrappers should call the main script with the mode set.

Examples:
~/.claude/statusline-iterm2.sh:
CLAUDE_STATUSLINE_TERMINAL_MODE=iterm2 ~/.claude/statusline.sh

~/.claude/statusline-terax.sh:
CLAUDE_STATUSLINE_TERMINAL_MODE=terax ~/.claude/statusline.sh

~/.claude/statusline-universal.sh:
CLAUDE_STATUSLINE_TERMINAL_MODE=universal ~/.claude/statusline.sh

~/.claude/statusline-plain.sh:
CLAUDE_STATUSLINE_TERMINAL_MODE=plain ~/.claude/statusline.sh

iTerm2 mode:
When mode is iterm2:

* Use standard ANSI colors.
* Keep emojis.
* Assume strong Unicode support.
* Keep 20-character bars if width allows.
* Use compact layout if narrow.
* Do not use iTerm2 proprietary features unless harmless.
* Make it look clean on dark themes.

Terax mode:
When mode is terax:

* Use standard ANSI colors.
* Keep emojis.
* Assume modern xterm-style rendering.
* Avoid risky escape sequences.
* Do not depend on Terax internals.
* Do not depend on undocumented Terax environment variables.
* Make output clean in tabs and split panes.
* Use compact layout if narrow.

Plain mode:
When mode is plain:

* Disable ANSI colors.
* Use minimal or no emojis if needed.
* Use ASCII bars.
* Pass CLAUDE_STATUSLINE_TERMINAL_MODE=plain to turn-usage-row.py, which then
  prints Line 6 without colors or emojis.
* Example:
  Model Opus 4.8 | Project TheOne | Branch main | Terminal Plain
  Context [######--------------] 31% | Tokens 155.1k/1M
  Duration 2h 14m | Cost $3.42 | Lines +420/-88
  Last reply in 108 | out 41.4k | cache read 8.2M (97% hit) | cache write 231.4k | 53 calls | ~$4.32 | Usage 5h +3% 7d +1% (whole account)

Terminal width behavior:
Adapt layout based on width.

Suggested behavior:

* 120+ columns:
  Full 6-line emoji HUD.
* 90–119 columns:
  Compact emoji HUD (5h and 7d on one line), still with the 🧾 last reply row.
* 70–89 columns:
  Hide the 🧾 last reply row and keep total tokens only.
* Under 70 columns:
  Minimal 2-line layout:
  Line 1: 🤖 model | 📁 repo | 🌿 branch | 🖥️ mode
  Line 2: 📊 context % | 🪙 tokens | ⏱️ duration | 💰 cost

Subagent statusline:
Keep/create:
~/.claude/subagent-statusline.sh

It should read the Claude Code subagent JSON object from stdin and output one JSON line per task:

{"id":"<task id>","content":"<formatted row body>"}

Each subagent row should use emojis:
🧩 Agent/task name | ⚙️ Status | 📝 Label/description | 🔢 Token count | ⏱️ Runtime | 📁 Current project folder

Example:
{"id":"task_123","content":"🧩 frontend-agent | ⚙️ working | 📝 Building dashboard card | 🔢 42.1k | ⏱️ 12m | 📁 TheOne"}

Subagent requirements:

* Output valid JSON lines only.
* Escape strings correctly.
* Skip broken/malformed tasks.
* Omit task ids that cannot be safely rendered so Claude Code falls back to default rendering.
* Do not show null/undefined/NaN.

Claude Code settings:
Keep ~/.claude/settings.json pointed at the universal auto-detecting script:

{
"statusLine": {
"type": "command",
"command": "~/.claude/statusline.sh",
"padding": 2,
"refreshInterval": 5
},
"subagentStatusLine": {
"type": "command",
"command": "~/.claude/subagent-statusline.sh"
}
}

Add the last-reply Stop hook as one more entry in the existing "hooks" → "Stop"
array (create the array only if it does not exist):

{
"hooks": {
"Stop": [
{
"hooks": [
{
"type": "command",
"command": "~/.claude/hooks/turn-tokens.py",
"timeout": 5
}
]
}
]
}
}

Keep every existing hook, including other Stop hooks.

Do not point Claude Code directly at iTerm2/Terax wrappers unless I ask.
The main script should auto-detect or use CLAUDE_STATUSLINE_TERMINAL_MODE override.

Testing:
Create mock JSON files if needed:

* ~/.claude/statusline-mock-full.json
* ~/.claude/statusline-mock-minimal.json
* ~/.claude/statusline-mock-no-cache.json
* ~/.claude/statusline-mock-no-rate-limits.json
* ~/.claude/subagent-statusline-mock.json

Test:

1. Auto mode
2. Universal mode
3. iTerm2 mode
4. Terax mode
5. Plain mode
6. Narrow terminal behavior
7. Missing token fields
8. Missing cache fields
9. Missing rate limit fields
10. Missing git branch
11. Minimal JSON payload
12. Subagent JSON rendering
13. Last reply row before any reply: prints nothing
14. Last reply row after a reply, with a 📈 change and with a "new window" reset
15. Last reply row in plain mode: no colors, no emojis
16. Last reply row with bad input (not JSON, no session_id): prints nothing, exits 0

For tests 13–16, point HOME at a temporary folder so the tests never touch
the real ~/.claude/state. Give the mock JSON a "session_id", write a mock
<session_id>.turn.json into $HOME/.claude/state/turn-usage/, and for the 📈
case add a <session_id>.samples.json with an earlier reading. Each reading is
[unix_seconds, five_hour_pct, five_hour_resets_at, seven_day_pct, seven_day_resets_at],
and the earlier reading must come before the turn file's prompt_ts. Then run
the Stop hook against a real transcript (a .jsonl under ~/.claude/projects/)
with {"session_id": "...", "transcript_path": "..."} on stdin and check
that it prints a "Tokens ·" line and writes the turn file.

Add optional test aliases:
alias cc-status-test='~/.claude/statusline.sh < ~/.claude/statusline-mock-full.json'
alias cc-status-universal='CLAUDE_STATUSLINE_TERMINAL_MODE=universal ~/.claude/statusline.sh < ~/.claude/statusline-mock-full.json'
alias cc-status-iterm2='CLAUDE_STATUSLINE_TERMINAL_MODE=iterm2 ~/.claude/statusline.sh < ~/.claude/statusline-mock-full.json'
alias cc-status-terax='CLAUDE_STATUSLINE_TERMINAL_MODE=terax ~/.claude/statusline.sh < ~/.claude/statusline-mock-full.json'
alias cc-status-plain='CLAUDE_STATUSLINE_TERMINAL_MODE=plain ~/.claude/statusline.sh < ~/.claude/statusline-mock-full.json'

After implementation, show me:

* Files backed up
* Updated ~/.claude/statusline.sh
* Updated ~/.claude/subagent-statusline.sh
* Wrapper scripts
* Updated settings.json statusLine/subagentStatusLine sections
* The Stop hook entry added to settings.json, and the other Stop hooks it kept
* Example 🧾 last reply row, in emoji and plain mode
* Example output for auto/universal mode
* Example output for iTerm2 mode
* Example output for Terax mode
* Example output for plain mode
* How to force terminal mode manually
* Test results with mock JSON

Do not remove existing Claude Code settings.
Do not overwrite unrelated settings.
Do not remove existing MCP config.
Do not remove existing hooks.
Do not remove existing permissions.
Only update the statusline/subagent statusline pieces needed for this setup.
