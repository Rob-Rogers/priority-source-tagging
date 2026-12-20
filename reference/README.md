# Reference implementation

A small, stdlib-only Python implementation of the architecture in
"Priority Tagging, Source Tagging, and Context Tagging for
Long-Running LLM Agents" (Rogers with Task Master, 2026),
DOI [10.5281/zenodo.25462005](https://doi.org/10.5281/zenodo.25462005).
Apache-2.0, same as the rest of the code in this repo.

It implements, in miniature:

- **Write-time tagging** - every unit of context gets a priority
  (P0 highest through P9 lowest), a source, and context tags: lane,
  type, lifecycle, canonical pointer, representation.
- **Idle chatter pinned at P9** - the lowest priority in every
  workflow, shed first, never summarized, never backfilled. Load-
  bearing content said casually (a preference, a rule) is re-tagged
  at its real type; only the surrounding chatter stays P9.
- **A tagged store and context assembler** - residency is computed
  from tags each turn: global P0/P1 core verbatim, active lane in its
  tagged representations, inactive lanes paged out to an index,
  duplicates collapsed to one canonical copy.
- **A compactor with an audit log** - the paper's Section 4.3 order
  of operations, summarization last. P0/P1 and pinned units are never
  shed; if the core alone exceeds budget, that surfaces for user
  review (anti-inflation) instead of shedding silently.
- **Source gating** - untrusted content cannot write P0/P1 tags,
  retire user material, or claim canonical status. A claimed tag
  inside content is content, not metadata.

## Run it

```sh
python3 context_tagging.py            # generic use case (paper Section 4.8)
python3 context_tagging.py --selftest # 14 checks, no dependencies
python3 context_tagging.py --budget 300
```

The demo runs the paper's generic use case: an operations manager's
agent with a product-launch lane active and travel/renovation lanes
paged out. A moved deadline tombstones the old date, a completed
booking tombstones against double-booking, logs pointerize to a
digest, duplicated status restatements collapse to one canonical
copy, and idle chatter never assembles at all.

## Adopting it

`Unit`, `tag_text`, and `Store` are the seams. In production you
would swap the rough token estimate for a real tokenizer, add a
small classifier behind `tag_text` for the residue the deterministic
rules miss, persist the store, and enforce the tags in the runtime
assembler and compactor rather than in prompt text - which is the
paper's central ask (Section 6).
