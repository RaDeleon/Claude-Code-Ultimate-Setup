#!/usr/bin/env python3
"""Status line row: the last reply's tokens, cost and plan-usage change.

Called by ~/.claude/statusline.sh with the Claude Code status JSON on stdin.
Prints one row, or nothing when this session has no finished reply yet.

  🧾 last reply ⬆️ 8 · ⬇️ 1.6k · 🧊 286k (81% hit) · 🏗️ 68k · 4 calls · ≈$0.635 | 📈 5h +1% · 7d +0% (whole account)

Token and cost numbers come from the Stop hook (turn-tokens.py), which writes
~/.claude/state/turn-usage/<session>.turn.json at the end of every reply.

Plan usage ("5h" session limit and "7d" weekly limit) is only reported as an
account-wide whole-number percentage. To get the change caused by a reply, this
script samples those percentages on every status-line refresh, then compares
the last sample from before the prompt with the first one after the reply
ended. Other sessions on the same account in that time are included, so the
row says "whole account". A limit window that reset mid-reply is shown as such.

CLAUDE_STATUSLINE_TERMINAL_MODE=plain prints the row without colors or emojis;
NO_COLOR drops only the colors.
Fails silent: any error prints nothing, so the status line is never broken.
Part of https://github.com/RaDeleon/Claude-Code-Ultimate-Setup
"""
import json
import os
import sys
import time

STATE_DIR = os.path.expanduser("~/.claude/state/turn-usage")
SAMPLE_KEEP_S = 12 * 3600      # drop samples older than this
SAMPLE_HEARTBEAT_S = 60        # re-record an unchanged value at most this often
SETTLE_S = 1.0                 # take the "after" sample at least this long after Stop

DIM, RESET = "\033[2m", "\033[0m"
GREEN, YELLOW, RED = "\033[32m", "\033[33m", "\033[31m"


class Style:
    """Emoji + ANSI by default; no ANSI under NO_COLOR; neither in plain mode."""

    def __init__(self, env):
        mode = (env.get("CLAUDE_STATUSLINE_TERMINAL_MODE") or "").strip().lower()
        self.plain = mode == "plain"
        self.color = not self.plain and "NO_COLOR" not in env

    def paint(self, text, code):
        return f"{code}{text}{RESET}" if self.color else text

    def dim(self, text):
        return self.paint(text, DIM)

    @property
    def sep(self):
        return " | " if self.plain else f" {self.dim('|')} "

    @property
    def dot(self):
        return " | " if self.plain else f" {self.dim('·')} "


def fmt(n):
    """setup.md's token format: 950, 1.2k, 155.1k, 1M, 1.25M."""
    n = n or 0
    if n < 1000:
        return str(n)
    k = round(n / 100) / 10
    if k < 1000:
        return f"{k:.1f}".removesuffix(".0") + "k"
    m = round(n / 10_000) / 100
    return f"{m:.2f}".rstrip("0").rstrip(".") + "M"


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def limit(rl, key):
    """(used_percentage, resets_at) for one plan limit, or (None, None)."""
    v = (rl or {}).get(key) or {}
    pct = v.get("used_percentage")
    return (pct if isinstance(pct, (int, float)) else None), v.get("resets_at")


def record_sample(path, now, r5, r5_reset, r7, r7_reset):
    samples = load(path, [])
    if not isinstance(samples, list):
        samples = []
    if r5 is not None or r7 is not None:
        last = samples[-1] if samples else None
        cur = [r5, r5_reset, r7, r7_reset]
        if last is None or last[1:] != cur or now - last[0] >= SAMPLE_HEARTBEAT_S:
            samples.append([now] + cur)
            samples = [s for s in samples if now - s[0] <= SAMPLE_KEEP_S][-500:]
            save(path, samples)
    return samples


def delta(before, after, idx):
    """Change in one limit between two samples; idx 1 = 5h, 3 = 7d."""
    b, a = before[idx], after[idx]
    if a is None:
        return None
    if b is None or before[idx + 1] != after[idx + 1]:
        return "reset"  # window rolled over (or no earlier reading in this window)
    return a - b


def fmt_delta(label, d, st):
    if d is None:
        return None
    if d == "reset":
        return f"{label} {st.dim('new window')}"
    d = round(d)
    color = RED if d >= 5 else YELLOW if d >= 2 else GREEN
    return f"{label} {st.paint(f'+{d}%', color)}" if d >= 0 else f"{label} {d}%"


def usage_part(sid, turn, samples, now, cur, st):
    """Plan-usage change for the last reply, frozen once measured."""
    prompt_ts, stop_ts = turn.get("prompt_ts"), turn.get("stop_ts")
    if not prompt_ts or not stop_ts:
        return None
    dpath = os.path.join(STATE_DIR, f"{sid}.delta.json")
    d = load(dpath, {})
    if d.get("stop_ts") != stop_ts:
        if now - stop_ts < SETTLE_S:
            return None
        before = next((s for s in reversed(samples) if s[0] < prompt_ts), None)
        if before is None:
            return None  # no reading from before the prompt (e.g. first reply)
        after = next((s for s in samples if s[0] >= stop_ts), [now] + cur)
        d = {"stop_ts": stop_ts, "r5": delta(before, after, 1), "r7": delta(before, after, 3)}
        save(dpath, d)
    parts = [p for p in (fmt_delta("5h", d.get("r5"), st), fmt_delta("7d", d.get("r7"), st)) if p]
    if not parts:
        return None
    if st.plain:
        return f"Usage {' '.join(parts)} (whole account)"
    return f"📈 {st.dot.join(parts)} {st.dim('(whole account)')}"


def reply_part(turn, st):
    calls = turn.get("calls", 0)
    calls_text = f"{calls} call{'s' if calls != 1 else ''}"
    cost = str(turn.get("cost", ""))
    tin, tout = fmt(turn.get("in")), fmt(turn.get("out"))
    cr, cw, hit = fmt(turn.get("cache_read")), fmt(turn.get("cache_write")), turn.get("hit_pct", 0)
    if st.plain:
        items = [f"Last reply in {tin}", f"out {tout}", f"cache read {cr} ({hit}% hit)",
                 f"cache write {cw}", calls_text, cost.replace("≈", "~")]
    else:
        items = [f"🧾 {st.dim('last reply')} ⬆️ {tin}", f"⬇️ {tout}", f"🧊 {cr} ({hit}% hit)",
                 f"🏗️ {cw}", calls_text, st.paint(cost, GREEN)]
    return st.dot.join(items)


def main():
    data = json.load(sys.stdin)
    sid = data.get("session_id") or ""
    if not sid or "/" in sid:
        return
    st = Style(os.environ)
    os.makedirs(STATE_DIR, exist_ok=True)
    now = time.time()
    rl = data.get("rate_limits")
    r5, r5_reset = limit(rl, "five_hour")
    r7, r7_reset = limit(rl, "seven_day")
    samples = record_sample(os.path.join(STATE_DIR, f"{sid}.samples.json"),
                            now, r5, r5_reset, r7, r7_reset)

    turn = load(os.path.join(STATE_DIR, f"{sid}.turn.json"), None)
    if not isinstance(turn, dict):
        return
    row = reply_part(turn, st)
    usage = usage_part(sid, turn, samples, now, [r5, r5_reset, r7, r7_reset], st)
    if usage:
        row += st.sep + usage
    print(row)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
