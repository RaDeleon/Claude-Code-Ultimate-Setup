#!/usr/bin/env python3
"""Stop hook: show token usage for the turn that just ended.

Reads the session transcript, sums usage for every main-thread API call made
since the last user prompt (deduped by requestId, since one response is split
across several transcript entries), and prints it as a systemMessage.

It also saves the same numbers to ~/.claude/state/turn-usage/<session>.turn.json
so the status line can show them (the status line stays visible in Focus view,
which hides hook messages). turn-usage-row.py reads that file.

Install: copy to ~/.claude/hooks/turn-tokens.py, chmod +x, and add it as a
Stop hook in ~/.claude/settings.json (see setup.md). Needs Python 3.9+, no
packages. Part of https://github.com/RaDeleon/Claude-Code-Ultimate-Setup
"""
import json
import os
import random
import sys
import time
from datetime import datetime

STATE_DIR = os.path.expanduser("~/.claude/state/turn-usage")
STATE_MAX_AGE_S = 7 * 86400  # prune per-session state files older than this

DONE_REASONS = {"end_turn", "max_tokens", "stop_sequence", "refusal", "pause_turn"}

# USD per 1M tokens: (input, output, cache read). Cache writes are 1.25x input
# for the 5-minute TTL and 2x for 1-hour. Prices are Anthropic's list prices as
# of 2026-11-03; update this table when they change. A model missing here shows
# "cost n/a". Longest matching prefix wins, so dated IDs resolve too.
PRICES = {
    "claude-fable-5-2": (8.00, 40.00, 0.20),
    "claude-mythos-5-2": (8.00, 40.00, 0.20),
    "claude-fable-5-1": (10.00, 50.00, 0.25),
    "claude-mythos-5-1": (10.00, 50.00, 0.25),
    "claude-fable-5": (10.00, 50.00, 1.00),
    "claude-mythos-5": (10.00, 50.00, 1.00),
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-opus-5": (5.00, 25.00, 0.50),
    "claude-opus-4-8": (5.00, 25.00, 0.50),
    "claude-opus-4-7": (5.00, 25.00, 0.50),
    "claude-opus-4-6": (5.00, 25.00, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-sonnet-5": (2.00, 10.00, 0.20),
    "claude-sonnet-4-6": (3.00, 15.00, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-haiku-4-5": (1.00, 5.00, 0.10),
}
# Haiku 5.5 has a second rate card for prompts over 100K tokens (cache read 0.1x).
LONG_PROMPT = {"claude-haiku-5-5": (100_000, (0.50, 2.50, 0.05))}
FAST_MULTIPLIER = 2.0  # fast mode bills 2x standard on Opus 5.5 and Fable/Mythos 5.2


def price_for(model):
    model = (model or "").split("[")[0]
    keys = [k for k in PRICES if model.startswith(k)]
    return PRICES[max(keys, key=len)] if keys else None


def call_cost(usage, model):
    p = price_for(model)
    if not p:
        return None
    inp, out, read = p
    prompt = (usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
              + usage.get("cache_creation_input_tokens", 0))
    for prefix, (limit, long_price) in LONG_PROMPT.items():
        if (model or "").startswith(prefix) and prompt > limit:
            inp, out, read = long_price
    cc = usage.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0)
    w5m = usage.get("cache_creation_input_tokens", 0) - w1h
    cost = (
        usage.get("input_tokens", 0) * inp
        + usage.get("output_tokens", 0) * out
        + usage.get("cache_read_input_tokens", 0) * read
        + w5m * inp * 1.25
        + w1h * inp * 2.0
    ) / 1_000_000
    if usage.get("speed") == "fast":
        cost *= FAST_MULTIPLIER
    return cost


def fmt_cost(c):
    if c < 0.01:
        return f"${c:.4f}"
    if c < 1:
        return f"${c:.3f}"
    return f"${c:.2f}"


def fmt(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1000:.0f}k"
    if n >= 1_000:
        return f"{n / 1000:.1f}k"
    return str(n)


def is_prompt(e):
    if e.get("type") != "user" or e.get("isMeta") or e.get("isSidechain"):
        return False
    if e.get("toolUseResult") is not None:
        return False
    if (e.get("origin") or {}).get("kind") == "human":
        return True
    return isinstance((e.get("message") or {}).get("content"), str)


def collect(path):
    with open(path, "rb") as f:
        lines = f.read().splitlines()
    calls, last_stop, prompt_ts = {}, None, None
    for raw in reversed(lines):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if is_prompt(e):
            prompt_ts = parse_ts(e.get("timestamp"))
            break
        if e.get("type") != "assistant" or e.get("isSidechain"):
            continue
        msg = e.get("message") or {}
        usage = msg.get("usage")
        key = e.get("requestId") or msg.get("id")
        if not usage or not key or msg.get("model") == "<synthetic>":
            continue
        if not calls:
            last_stop = msg.get("stop_reason")
        calls.setdefault(key, (usage, msg.get("model")))
    return calls, last_stop, prompt_ts


def parse_ts(s):
    """ISO-8601 transcript timestamp -> epoch seconds (None if unparseable)."""
    if not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def save_state(session_id, data):
    """Atomically write this turn's numbers for the status line. Never raises."""
    if not session_id or "/" in session_id:
        return
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        dst = os.path.join(STATE_DIR, f"{session_id}.turn.json")
        tmp = f"{dst}.{os.getpid()}.tmp"
        with open(tmp, "w") as f:
            json.dump(data, f)
        os.replace(tmp, dst)
        if random.random() < 0.05:  # occasional cleanup of old sessions' files
            cutoff = time.time() - STATE_MAX_AGE_S
            for name in os.listdir(STATE_DIR):
                p = os.path.join(STATE_DIR, name)
                if os.path.getmtime(p) < cutoff:
                    os.remove(p)
    except OSError:
        pass


def main():
    try:
        hook = json.load(sys.stdin)
    except ValueError:
        return
    path = hook.get("transcript_path")
    if not path:
        return

    # The final response can land in the transcript a moment after Stop fires.
    for _ in range(10):
        calls, last_stop, prompt_ts = collect(path)
        if last_stop in DONE_REASONS:
            break
        time.sleep(0.1)
    if not calls:
        return

    usages = [u for u, _ in calls.values()]
    inp = sum(u.get("input_tokens", 0) for u in usages)
    out = sum(u.get("output_tokens", 0) for u in usages)
    cr = sum(u.get("cache_read_input_tokens", 0) for u in usages)
    cw = sum(u.get("cache_creation_input_tokens", 0) for u in usages)
    total_in = inp + cr + cw
    hit = round(100 * cr / total_in) if total_in else 0
    n = len(calls)

    costs = [call_cost(u, m) for u, m in calls.values()]
    known = [c for c in costs if c is not None]
    if not known:
        cost = "cost n/a"
    else:
        cost = "≈" + fmt_cost(sum(known)) + ("+?" if len(known) < len(costs) else "")

    save_state(hook.get("session_id"), {
        "stop_ts": time.time(), "prompt_ts": prompt_ts,
        "in": inp, "out": out, "cache_read": cr, "cache_write": cw,
        "hit_pct": hit, "calls": n, "cost": cost,
    })

    msg = (
        f"Tokens · in {fmt(inp)} · out {fmt(out)} · "
        f"cache hit {fmt(cr)} ({hit}%) · cache write {fmt(cw)} · "
        f"{n} call{'s' if n != 1 else ''} · {cost}"
    )
    print(json.dumps({"systemMessage": msg}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
