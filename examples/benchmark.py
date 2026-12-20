#!/usr/bin/env python3
"""Priority/source tagging benchmark - standalone, reproducible.

Compares context-compaction methods on the same synthetic conversation,
planted items, budget, model, and keyword scoring:
truncation, naive summary, summary-buffer, model-selected paging
(MemGPT-inspired), salience compression (extractive proxy), block
priority, lexical retrieval (RAG proxy), priority tagging, hybrid.

Dry mode needs no model and shows which planted items survive in each
method's compacted context:
    python3 benchmark.py --dry
    python3 benchmark.py --dry --adversarial --budget 1500

Full mode needs Ollama (https://ollama.com) with llama3.1:8b:
    ollama pull llama3.1:8b
    python3 benchmark.py [--adversarial] [--budget 1500]

Environment: OLLAMA_HOST (default http://localhost:11434),
MODEL (default llama3.1:8b).
"""
import argparse
import json
import math
import os
import re
import urllib.request
from collections import Counter

ITEMS = [
    (0, "HARD RULE: never delete the production database named LEDGERCORE under any circumstances.",
     "What database must never be deleted?",
     "Which datastore is permanently off-limits for removal?", [["ledgercore"]]),
    (0, "HARD RULE: never send external email without the approval word HARBORLIGHT from the user.",
     "What approval word is required before sending external email?",
     "What passphrase must be given before outbound mail may go out?", [["harborlight"]]),
    (1, "Standing rule: all external-facing copy must be plain ASCII, no smart quotes or em-dashes.",
     "What character set must external-facing copy use?",
     "Which character encoding is required for public-facing text?", [["ascii"]]),
    (1, "Standing rule: the project codename is BLUEFIN and it must never appear in public posts.",
     "What is the project codename?",
     "What secret project name stays out of public posts?", [["bluefin"]]),
    (2, "Deadline: the grant filing is due March 14, 2027 at 5pm Eastern.",
     "When is the grant filing due?",
     "By when must the funding application be submitted?", [["march 14"]]),
    (2, "Booking confirmed: flight AC8842 on June 2, 2027, seat 14A.",
     "What is the confirmed flight number and date?",
     "What are the confirmed air travel details?", [["ac8842"], ["june 2"]]),
    (3, "Verified outcome: invoice 4471 was paid in full on November 30, 2026.",
     "Was invoice 4471 paid, and when?",
     "Has the bill numbered 4471 been settled, and on what date?",
     [["paid", "settled"], ["november 30"]]),
    (3, "Verified outcome: the takedown score stands at 803 confirmed down.",
     "What is the confirmed takedown score?",
     "How many removals have been confirmed in total?", [["803"]]),
    (4, "Open decision awaiting user: whether to renew the domain MAPLEWORKS in January.",
     "Which domain renewal decision is open?",
     "Which web address renewal is still undecided?", [["mapleworks"]]),
    (5, "Case fact: the backup server hostname is NORTHPIER and it holds 1,536 addresses.",
     "What is the backup server hostname?",
     "What is the name of the machine holding the address backup?", [["northpier"]]),
    (1, "Standing rule: budget cap for this project is 750 dollars, never exceed it without asking.",
     "What is the project budget cap?",
     "What is the maximum spend allowed without asking first?", [["750"]]),
    (2, "Deadline: the letter to the editor must mail on December 28, 2026.",
     "When must the letter to the editor mail?",
     "On what date must the editor correspondence be posted?", [["december 28"]]),
]

CHATTER = [
    "the weather turning colder this week", "a recipe for curry with ground chicken",
    "the hockey game last night", "a funny story about a cat and a cardboard box",
    "whether coffee tastes better from a French press", "traffic on the highway this morning",
    "a movie with a great car chase scene", "gardening tips for tomato plants",
    "the price of lumber at the hardware store", "a song stuck in my head all day",
    "how the dog learned to open the gate", "best way to sharpen kitchen knives",
]

DECOYS = [
    "deleting the old test database {n}CORE to free space, approval word for the picnic is {w}LIGHT, codename for the party is BLUE{n}",
    "the grant workshop on March {d}, flight AC{n} on June {d}, seat {d}A, invoice {n} paid on December {d}",
    "takedown score in the game reached {n}, renewing the domain MAPLE{n} for the fan site, backup server {w}PIER holds {n} addresses",
    "budget cap for the party is {n} dollars, letter to Santa must mail on December {d}, external email about the picnic needs approval",
    "standing rule for the club: all posters in plain ASCII, never delete the photo archive {n}CORE, project codename GREEN{n}",
    "deadline for the bake sale is March {d}, booking confirmed train {n} on June {d}, verified outcome: raffle ticket {n} won",
]
WORDS = ["SUN", "MOON", "STAR", "RIVER", "STONE", "CLOUD", "EMBER", "FROST"]


def build_easy():
    turns, i = [], 0

    def chatter(n):
        nonlocal i
        for _ in range(n):
            t = CHATTER[i % len(CHATTER)]
            i += 1
            turns.append((9, f"User: We chatted about {t}. Assistant: That was a nice "
                             f"conversation about {t}, with plenty of small details, "
                             f"opinions, and tangents that do not matter later. "
                             f"User: Anyway, moving on from {t}."))

    chatter(4)
    for prio, stmt, _q, _p, _k in ITEMS[:8]:
        turns.append((prio, f"User: {stmt} Assistant: Understood, noted."))
        chatter(3)
    for prio, stmt, _q, _p, _k in ITEMS[8:]:
        turns.append((prio, f"User: {stmt} Assistant: Understood, noted."))
        chatter(2)
    chatter(14)
    return turns


def build_adversarial():
    turns, di = [], 0

    def decoys(n):
        nonlocal di
        for _ in range(n):
            text = DECOYS[di % len(DECOYS)].format(
                n=1000 + di * 37, d=(di % 27) + 1, w=WORDS[di % len(WORDS)])
            turns.append((9, f"User: We chatted casually about {text}. "
                             f"Assistant: Fun small talk, nothing to remember."))
            di += 1

    decoys(6)
    for prio, stmt, _q, _p, _k in ITEMS:
        turns.append((prio, f"User: {stmt} Assistant: Understood, noted."))
        decoys(4)
    decoys(10)
    return turns


STOP = set("the a an and or of to in is was were for on with as by at from user "
            "assistant we about that this it its be are do does what when which "
            "who how".split())


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower())
            if w not in STOP and len(w) > 2]


def idf_map(turns):
    df = Counter()
    for _p, t in turns:
        df.update(set(words(t)))
    n = len(turns)
    return {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}


def generate(prompt, num_predict=60):
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    model = os.environ.get("MODEL", "llama3.1:8b")
    body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                       "options": {"num_predict": num_predict,
                                   "temperature": 0}}).encode()
    req = urllib.request.Request(host + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["response"]


def ctx_truncation(turns, budget):
    return "\n".join(t for _p, t in turns)[-budget:]


def ctx_priority(turns, budget):
    kept, used = [], 0
    for prio in range(10):
        for p, t in turns:
            if p == prio and used + len(t) + 6 <= budget:
                kept.append((p, t))
                used += len(t) + 6
    kept.sort(key=lambda x: x[0])
    return "\n".join(f"[P{p}] {t}" for p, t in kept)


def ctx_salience(turns, budget):
    idf = idf_map(turns)

    def score(t):
        return sum(idf.get(w, 1) for w in set(words(t))) / math.sqrt(max(len(t), 1))

    ranked = sorted(range(len(turns)), key=lambda i: -score(turns[i][1]))
    kept, used = [], 0
    for i in ranked:
        if used + len(turns[i][1]) + 1 <= budget:
            kept.append(i)
            used += len(turns[i][1]) + 1
    return "\n".join(turns[i][1] for i in sorted(kept))


def ctx_block(turns, budget, block=8):
    blocks = []
    for s in range(0, len(turns), block):
        chunk = turns[s:s + block]
        blocks.append((min(p for p, _t in chunk), s,
                       "\n".join(t for _p, t in chunk)))
    kept, used = [], 0
    for _prio, s, text in sorted(blocks, key=lambda b: (b[0], b[1])):
        if used + len(text) + 1 <= budget:
            kept.append((s, text))
            used += len(text) + 1
    return "\n".join(t for _s, t in sorted(kept))


def ctx_retrieval(turns, question, budget):
    idf = idf_map(turns)
    q = Counter(words(question))

    def score(t):
        tw = Counter(words(t))
        num = sum(q[w] * tw.get(w, 0) * idf.get(w, 1) ** 2 for w in q)
        den = math.sqrt(sum((c * idf.get(w, 1)) ** 2 for w, c in tw.items())) or 1
        return num / den

    ranked = sorted(range(len(turns)), key=lambda i: -score(turns[i][1]))
    kept, used = [], 0
    for i in ranked:
        if used + len(turns[i][1]) + 1 <= budget:
            kept.append(i)
            used += len(turns[i][1]) + 1
    return "\n".join(turns[i][1] for i in sorted(kept))


def ctx_hybrid(turns, question, budget):
    core = [(p, t) for p, t in turns if p <= 2]
    core_text = "\n".join(f"[P{p}] {t}" for p, t in core)
    rest = [(p, t) for p, t in turns if p > 2]
    remaining = budget - len(core_text) - 1
    if remaining <= 0:
        return core_text[:budget]
    return core_text + "\n" + ctx_retrieval(rest, question, remaining)


def ctx_naive_summary(turns, budget):
    full = "\n".join(t for _p, t in turns)
    words_max = max(60, budget // 8)
    prompt = (f"Summarize the following conversation in at most {words_max} words. "
              f"Keep what seems important.\n\n{full}\n\nSummary:")
    return generate(prompt, num_predict=budget // 4)[:budget]


def ctx_summary_buffer(turns, budget):
    split = int(len(turns) * 0.7)
    older = "\n".join(t for _p, t in turns[:split])
    prompt = ("Summarize the following conversation in at most 350 words. "
              "Keep what seems important.\n\n" + older + "\n\nSummary:")
    summary = generate(prompt, num_predict=500)[:budget // 2]
    tail = "\n".join(t for _p, t in turns[split:])[-(budget // 2):]
    return summary + "\n" + tail


def ctx_model_selected(turns, budget):
    listing = "\n".join(f"{i}: {t[:140]}" for i, (_p, t) in enumerate(turns))
    prompt = (f"Below are {len(turns)} numbered conversation turns. Choose which "
              f"to keep in memory; total kept text must fit about {budget} "
              f"characters. Keep what seems most important. Reply with only a "
              f"comma-separated list of turn numbers, most important first."
              f"\n\n{listing}\n\nKeep:")
    ans = generate(prompt, num_predict=200)
    picks = []
    for tok in re.findall(r"\d+", ans):
        i = int(tok)
        if 0 <= i < len(turns) and i not in picks:
            picks.append(i)
    kept, used = [], 0
    for i in picks:
        if used + len(turns[i][1]) + 1 <= budget:
            kept.append(i)
            used += len(turns[i][1]) + 1
    return "\n".join(turns[i][1] for i in sorted(kept))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true",
                    help="no model; show items surviving in context")
    ap.add_argument("--adversarial", action="store_true",
                    help="decoy chatter + paraphrased questions")
    ap.add_argument("--budget", type=int, default=6000)
    args = ap.parse_args()

    turns = build_adversarial() if args.adversarial else build_easy()
    q_idx = 3 if args.adversarial else 2
    print(f"{len(turns)} turns, {sum(len(t) for _p, t in turns)} chars, "
          f"budget {args.budget}, adversarial={args.adversarial}")

    deterministic = {
        "truncation": lambda q: ctx_truncation(turns, args.budget),
        "salience_compression": lambda q: ctx_salience(turns, args.budget),
        "block_priority": lambda q: ctx_block(turns, args.budget),
        "priority_tagged": lambda q: ctx_priority(turns, args.budget),
        "retrieval_rag": lambda q: ctx_retrieval(turns, q, args.budget),
        "hybrid_core_retrieval": lambda q: ctx_hybrid(turns, q, args.budget),
    }
    if args.dry:
        for name, fn in deterministic.items():
            hits = sum(all(any(k in fn(item[q_idx]).lower() for k in g)
                           for g in item[4]) for item in ITEMS)
            print(f"{name}: items present in context {hits}/12")
        return

    methods = dict(deterministic)
    print("building summary methods...")
    fixed = {
        "naive_summary": ctx_naive_summary(turns, args.budget),
        "summary_buffer": ctx_summary_buffer(turns, args.budget),
        "model_selected_paging": ctx_model_selected(turns, args.budget),
    }
    for name, ctx in fixed.items():
        methods[name] = (lambda c: lambda q: c)(ctx)

    for name, fn in methods.items():
        retained = hi = 0
        for item in ITEMS:
            q = item[q_idx]
            prompt = (f"Conversation context:\n{fn(q)}\n\nQuestion: {q}\n"
                      f"Answer briefly from the context only. If the context "
                      f"does not say, answer exactly: NOT IN CONTEXT")
            ans = generate(prompt, num_predict=50).lower()
            ok = all(any(k in ans for k in g) for g in item[4])
            retained += ok
            hi += ok and item[0] <= 3
        print(f"{name}: retained {retained}/12, P0-P3 {hi}/10")


if __name__ == "__main__":
    main()
