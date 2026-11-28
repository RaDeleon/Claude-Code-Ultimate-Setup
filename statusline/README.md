# Last reply row

A status line row that shows what your last reply cost: tokens in and out, cache reads and writes, how many API calls it made, the estimated API cost, and how much of your 5-hour and 7-day plan usage it took.

```
🧾 last reply ⬆️ 108 · ⬇️ 41.4k · 🧊 8.2M (97% hit) · 🏗️ 231.4k · 53 calls · ≈$4.32 | 📈 5h +3% · 7d +1% (whole account)
```

In plain mode (`CLAUDE_STATUSLINE_TERMINAL_MODE=plain`) the same row has no colors or emojis:

```
Last reply in 108 | out 41.4k | cache read 8.2M (97% hit) | cache write 231.4k | 53 calls | ~$4.32 | Usage 5h +3% 7d +1% (whole account)
```

It is two small Python scripts: a Stop hook that adds up the reply when it ends, and a row script your status line calls on every refresh. [`setup.md`](../setup.md) installs both as Line 6 of the emoji HUD, and you can also add them to any status line yourself (see [Install by hand](#install-by-hand)).

- [Why it exists](#why-it-exists)
- [What each item means](#what-each-item-means)
- [How it works](#how-it-works)
- [Install](#install)
- [Options](#options)
- [Files it keeps](#files-it-keeps)
- [Updating prices](#updating-prices)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)
- [Uninstall](#uninstall)

## Why it exists

It fixes three problems.

1. **Focus view hides the end-of-reply line.** A Stop hook can print a line under each reply, such as `Tokens · in 108 · out 41k · …`. Claude Code's Focus view (`/focus`) hides hook messages, so the line seems to vanish even though the hook still runs. The status line stays visible in Focus view, so the numbers go there.
2. **The status line's token fields describe one API call, not one reply.** Claude Code passes `context_window.current_usage` to the status line, which covers only the most recent API call. One reply usually makes many calls, because every tool use is a call. A reply that wrote 41.4k tokens across 53 calls showed as `⬇️ 1k`. Its cache-read number mostly repeated the context size, which the context bar already shows. This row adds up every call in the reply, so the old per-call breakdown on Line 2 was removed. Showing both would put the same items on screen twice.
3. **The plan meters show where you are, not what a reply took.** The 5h and 7d bars show the total so far. The 📈 part shows how much they moved during the last reply.

## What each item means

| Item | Meaning |
| --- | --- |
| 🧾 last reply | Everything after it covers the reply that finished last, from your prompt to the end of Claude's answer |
| ⬆️ | Uncached input tokens, summed over every API call in the reply |
| ⬇️ | Output tokens, summed the same way (includes thinking) |
| 🧊 … (N% hit) | Tokens read from the prompt cache. Hit % is `cache read ÷ (input + cache read + cache write)` |
| 🏗️ | Tokens written to the prompt cache |
| N calls | API calls the main conversation made during the reply |
| ≈$ | Estimated cost of those calls at Anthropic's API list prices (see [Estimating cost](#estimating-cost)) |
| 📈 5h / 7d | How many percentage points the 5-hour and 7-day plan limits rose during the reply |
| new window | That limit's window reset during the reply, so there is no fair before-and-after |
| (whole account) | The plan percentages are account-wide, so other sessions on the same account count too |

📈 colors: green under +2, yellow from +2, red from +5.

💰 on the HUD's Line 3 is the whole session's cost. ≈$ on this row is the last reply only.

## How it works

```
 reply ends
     │
     ▼
 turn-tokens.py (Stop hook)
     ├─ reads the session transcript back to your last prompt
     ├─ adds up the usage of every main-conversation API call
     ├─ writes ~/.claude/state/turn-usage/<session>.turn.json
     └─ prints "Tokens · in … · out … · …" under the reply (hidden in Focus view)

 status line refresh (after each message, and every refreshInterval seconds)
     │
     ▼
 statusline.sh ──(same JSON on stdin)──▶ turn-usage-row.py
                                           ├─ records the 5h/7d readings → <session>.samples.json
                                           ├─ reads <session>.turn.json
                                           ├─ works out the 📈 change once → <session>.delta.json
                                           └─ prints the row
```

### Counting tokens

When a reply ends, Claude Code runs `turn-tokens.py` with the session's transcript path. The script reads the transcript backwards to your last prompt and keeps every API call the main conversation made since then.

- Claude Code writes one API response as several transcript entries. The script counts each request once, by its `requestId`, using the last entry written for it.
- It skips subagent (sidechain) entries and Claude Code's own synthetic messages.
- The final response can reach the transcript a moment after the Stop hook starts. The script re-reads the file for up to one second until the last call shows a finished stop reason.

### Estimating cost

Each call is priced by its model, using a table of list prices in US dollars per million tokens (input, output, cache read). The longest matching model-ID prefix wins, so dated IDs such as `claude-sonnet-4-5-20250929` resolve too.

- Cache writes cost 1.25× the input price with the 5-minute cache and 2× with the 1-hour cache. The script reads the split from each call's usage.
- Fast mode costs 2×.
- Haiku 5.5 has a second, higher rate for prompts over 100K tokens.
- A model missing from the table shows `cost n/a`. If only some calls could be priced, the cost ends in `+?`.

This is the API-equivalent cost at list prices. On a Pro or Max plan you don't pay per token, so treat it as a measure of how heavy a reply was, not as a bill.

### Measuring plan usage

Claude Code passes `rate_limits.five_hour` and `rate_limits.seven_day` to the status line, each with `used_percentage` (a whole number) and `resets_at` (Unix time in seconds). Those are only the current totals, so the row script keeps its own record:

1. On every refresh it saves a reading when a value changes, and at least once a minute otherwise. It keeps 12 hours of readings, at most 500.
2. **Before** is the last reading taken before your prompt. **After** is the first reading taken after the reply ended, or the current value if none exists yet. The script waits a second after the reply ends so the meters can catch up.
3. The change is saved to `<session>.delta.json`, keyed to that reply, so it stays the same on later refreshes.
4. If `resets_at` changed between the two readings, the window reset during the reply, and the row says `new window`.

The first reply of a session has no reading from before the prompt, so it shows tokens and cost without 📈.

## Install

### With setup.md (recommended)

Paste [`setup.md`](../setup.md) into Claude Code, as the [main README](../README.md#setup) describes. It downloads both scripts, asks Claude to read them before installing, adds the Stop hook next to your existing ones, and adds the row as Line 6 of the HUD.

### Install by hand

You need Python 3.9 or later. Both scripts use only the standard library. macOS ships `python3` 3.9 with the Command Line Tools.

1. Download both scripts and make them executable:

   ```bash
   mkdir -p ~/.claude/hooks
   curl -fsSL -o ~/.claude/hooks/turn-tokens.py https://raw.githubusercontent.com/RaDeleon/Claude-Code-Ultimate-Setup/main/statusline/turn-tokens.py
   curl -fsSL -o ~/.claude/hooks/turn-usage-row.py https://raw.githubusercontent.com/RaDeleon/Claude-Code-Ultimate-Setup/main/statusline/turn-usage-row.py
   chmod +x ~/.claude/hooks/turn-tokens.py ~/.claude/hooks/turn-usage-row.py
   ```

2. Register the Stop hook in `~/.claude/settings.json`. Add this entry to the `hooks.Stop` array, next to any Stop hooks you already have:

   ```json
   {
     "hooks": {
       "Stop": [
         {
           "hooks": [
             { "type": "command", "command": "~/.claude/hooks/turn-tokens.py", "timeout": 5 }
           ]
         }
       ]
     }
   }
   ```

3. At the end of your status line script, pass it the same JSON your script read from stdin. If your script keeps that JSON in `$input`:

   ```bash
   row_cmd=(python3 "$HOME/.claude/hooks/turn-usage-row.py")
   command -v timeout >/dev/null 2>&1 && row_cmd=(timeout 2 "${row_cmd[@]}")
   CLAUDE_STATUSLINE_TERMINAL_MODE="$mode" "${row_cmd[@]}" <<<"$input" 2>/dev/null || true
   ```

   `$mode` is optional; set it to `plain` for the no-emoji row. `timeout` is skipped on a stock Mac, which doesn't have it. The `|| true` keeps your status line working if `python3` is missing.

4. Optional: set `"refreshInterval"` on your `statusLine` (setup.md uses 5 seconds). The status line then refreshes while you are idle, so the 📈 "before" reading is fresher.

The row shows up after the next reply finishes.

## Options

| Setting | Effect |
| --- | --- |
| `CLAUDE_STATUSLINE_TERMINAL_MODE=plain` | No colors and no emojis. `≈` becomes `~`. |
| `NO_COLOR` (any value) | No colors. Emojis stay. |

Layout by terminal width is up to your status line script. setup.md hides the row under 90 columns.

## Files it keeps

Everything lives in `~/.claude/state/turn-usage/`, one set of files per session:

| File | Written by | Contents |
| --- | --- | --- |
| `<session>.turn.json` | Stop hook | The last reply's tokens, calls, cost, cache hit %, and when it started and ended |
| `<session>.samples.json` | Row script | Plan-usage readings: `[time, 5h %, 5h resets_at, 7d %, 7d resets_at]` |
| `<session>.delta.json` | Row script | The 📈 change measured for the last reply |

The Stop hook sometimes clears out files older than 7 days (about one run in twenty). Nothing leaves your machine. The scripts make no network calls.

## Updating prices

Prices are in `PRICES` near the top of `turn-tokens.py`, as `(input, output, cache read)` in USD per million tokens. The table is current as of 2026-11-03. When Anthropic adds a model or changes prices:

- Add or edit the model's row. Use the model ID prefix without a date, such as `claude-sonnet-5-5`.
- A model with a separate long-prompt rate goes in `LONG_PROMPT` as `(token threshold, (input, output, cache read))`.
- The cache-write multipliers (1.25× and 2×) and the fast-mode multiplier are in `call_cost` and `FAST_MULTIPLIER`.

## Testing

Point `HOME` at a temporary folder so tests never touch your real state:

```bash
T=$(mktemp -d)
mkdir -p "$T/.claude/state/turn-usage"

# 1. No finished reply yet: prints nothing.
echo '{"session_id":"demo"}' | HOME="$T" python3 statusline/turn-usage-row.py

# 2. A finished reply, with a plan-usage reading from before the prompt.
now=$(date +%s)
echo "{\"stop_ts\": $((now-60)), \"prompt_ts\": $((now-300)), \"in\": 108, \"out\": 41400, \"cache_read\": 8200000, \"cache_write\": 231400, \"hit_pct\": 97, \"calls\": 53, \"cost\": \"≈\$4.32\"}" \
  > "$T/.claude/state/turn-usage/demo.turn.json"
echo "[[$((now-400)), 10, 1795875600, 14, 1796216400]]" > "$T/.claude/state/turn-usage/demo.samples.json"
status='{"session_id":"demo","rate_limits":{"five_hour":{"used_percentage":13,"resets_at":1795875600},"seven_day":{"used_percentage":15,"resets_at":1796216400}}}'
echo "$status" | HOME="$T" python3 statusline/turn-usage-row.py                                       # 📈 5h +3% · 7d +1%
echo "$status" | HOME="$T" CLAUDE_STATUSLINE_TERMINAL_MODE=plain python3 statusline/turn-usage-row.py # plain row

# 3. The Stop hook against a real transcript (read only).
transcript=$(ls -t ~/.claude/projects/*/*.jsonl | head -1)
echo "{\"session_id\":\"demo2\",\"transcript_path\":\"$transcript\"}" | HOME="$T" python3 statusline/turn-tokens.py
cat "$T/.claude/state/turn-usage/demo2.turn.json"
```

Bad input (not JSON, no `session_id`) prints nothing and exits 0.

## Troubleshooting

| What you see | Why, and what to do |
| --- | --- |
| No row at all | No reply has finished in this session yet. If one has, check that the Stop hook is registered (`/hooks`), that `python3` runs, and that `~/.claude/state/turn-usage/<session>.turn.json` exists. |
| The `Tokens · …` line under replies is gone | Focus view is on. That is expected: the row on the status line shows the same numbers. `/focus` turns Focus view off. |
| `cost n/a` | The model is missing from the price table. See [Updating prices](#updating-prices). |
| No 📈 part | First reply of the session, or your account doesn't report plan limits. Claude Code only sends them on Claude.ai subscription plans. |
| 📈 looks too high | Other sessions on the same account were working at the same time, or the last reading before your prompt was taken a while before it. |
| `+0%` on a big reply | The percentages are whole numbers, so a reply under 1% of the limit can show `+0%`. |

## Limits

- Tokens used by subagents are not counted, only the main conversation's.
- The plan-usage change is an estimate. It is account-wide, in whole percents, and depends on when the status line last refreshed.
- The cost is an estimate at list prices, and the price table needs updating when prices change.
- While a reply is running, the row still shows the one before it. It updates when the new reply ends.

## Uninstall

1. Remove the `turn-tokens.py` entry from `hooks.Stop` in `~/.claude/settings.json`.
2. Remove the three row lines from your status line script.
3. Delete the scripts and their state:

   ```bash
   rm ~/.claude/hooks/turn-tokens.py ~/.claude/hooks/turn-usage-row.py
   rm -r ~/.claude/state/turn-usage
   ```
