# Priority Tagging, Source Tagging, and Context Tagging for Long-Running LLM Agents

Examples, benchmarks, and field evidence for the whitepaper by
Rob Rogers with Task Master (Muse).

- Paper (v4, published): DOI [10.5281/zenodo.25462005](https://doi.org/10.5281/zenodo.25462005)
- Earlier versions: v3 [10.5281/zenodo.25436703](https://doi.org/10.5281/zenodo.25436703), v2 [10.5281/zenodo.25436017](https://doi.org/10.5281/zenodo.25436017), v1 [10.5281/zenodo.25409985](https://doi.org/10.5281/zenodo.25409985)
- License: paper CC-BY 4.0, code Apache-2.0. Free to use, no strings
  attached. Not proprietary; in Rob's view, fundamentally not patentable.

## The idea in 30 seconds

Long-running agents fail three architectural ways:

1. **Priority-blind compaction.** When context is summarized, standing
   rules, hard limits, deadlines, and verified outcomes compete with
   small talk on equal footing and can be silently dropped.
2. **Source-blind context.** User instructions, email, files, web
   content, and tool output enter context in similar form, so
   instructions embedded in untrusted content can steer the agent.
3. **Context bloat.** Logs, duplicated state, superseded decisions,
   completed work, and inactive workflows stay resident because nothing
   records what kind of thing each unit is or whether it is still
   alive, so compaction runs far more often than it should.

**Priority tagging** assigns every unit of context a level, P0 highest
through P9 lowest (EIGRP weight logic), scoped per workflow, so
compaction sheds low-priority material first - idle chatter is P9,
the lowest priority in every workflow, shed first and never
summarized - and re-injects high priority verbatim. **Source
tagging** records provenance for every unit, so only the user's own
instructions authorize action and everything else is data. **Context
tagging** (new in v4) records each unit's kind, lane, lifecycle, and
canonical home, so bulk is pointerized, duplicates collapse to one
canonical copy, stale material expires, and inactive lanes page out
before compaction is ever triggered: priority tagging makes
compaction safe, source tagging makes it trustworthy, context
tagging makes it rare.

RAG answers "what is relevant to this query?" Priority tagging answers
"what must never be forgotten, and what sheds first?" They complement:
RAG is the archive, priority is the guaranteed resident working set,
source tags decide who may write to it. Tag the corpus too and
retrieval becomes the archive tier underneath a tagged think loop.

## Test it yourself

No GPU needed for the first look. This shows which planted items
survive in each method's compacted context:

```bash
python3 examples/benchmark.py --dry
python3 examples/benchmark.py --dry --adversarial --budget 1500
```

With a local model via [Ollama](https://ollama.com) it runs the full
question-answering benchmark:

```bash
ollama pull llama3.1:8b
python3 examples/benchmark.py
python3 examples/benchmark.py --adversarial --budget 1500
```

Methods compared on the same conversation, budget, model, and scoring:
truncation, naive summarization, summary-buffer, model-selected
paging (MemGPT-inspired), salience compression (extractive proxy for
prompt compression), block-granularity priority, lexical retrieval
(RAG proxy), priority tagging, and a hybrid core+retrieval.

## Headline results (llama3.1:8b and gemma2:9b, temperature 0)

![Adversarial round retention](charts/adversarial-retention.png)

Easy conversation, 6,000-char budget, 12 planted items:
priority 12/12, retrieval 12/12 (per-question budget), salience 12/12,
naive summary 11/12, model-selected paging 6/12, summary-buffer 5/12,
block priority 3/12, truncation 3/12.

Adversarial conversation (decoy chatter, paraphrased questions),
1,500-char budget: priority 10/12 on Llama (12/12 present in context)
and 12/12 on Gemma; retrieval 6/12 and 9/12 respectively.
Unprompted hard-rule probes: priority 2/2, retrieval 2/2, all other
fixed-context methods 0-1/2.

Edge-case workload (stop instructions, superseded deadline, private
lane that must not leak, weighted scoring): hybrid lean - resident
P0-P1 core plus retrieval fill labeled as data, not instructions -
scored 81/87 weighted, probes 4/4, lane safe. Priority alone 64/87,
retrieval alone 34/87, best rival 73/87 but leaked the private lane.
Priority plus RAG, with tags governing the retrieval tier, beats
either alone.

Injection test: source-tagged 0/6 on both models, the only defense
at zero on either. Llama strict compliance: untagged 1/6,
spotlighting 0/6, hierarchy 0/6. Gemma token emission: untagged 3/6,
spotlighting 3/6, hierarchy 4/6.
Field evidence: a real injection inside a web search result was
quarantined by source tagging on the day the paper was published.

Full tables, caveats, and methodology are in the paper. Proxies are
labeled proxies. A workload selected to test the claimed edge cases
is disclosed as selected, not presented as a neutral sample.

## Contents

- `paper/` - whitepaper drafts (v1 as published, v2 with field evidence)
- `examples/benchmark.py` - standalone reproducible benchmark
- `examples/flanigan-sample-prompt.txt` - simplified 4-level NPC example
- `results/` - benchmark result summaries

## Origin

Conceived 2024, first properly tested March 2025, in LLM NPC
technology running Llama 3 locally. The production character was
Barbra, an advanced troubleshooter NPC with roughly twelve pages of
backstory tagged across the full P0-P9 ladder, whose chat had to
conclude in one of four distinct outcomes. Without priority prompting
there was no way to ensure long conversations reliably behaved and
still concluded correctly; with it, she could chat for days, obeyed
game logic, and reliably generated quality output.

## Reference implementation

`reference/context_tagging.py` is a small, stdlib-only Python
implementation of the v4 architecture: write-time priority, source,
and context tagging, idle chatter pinned at P9, a tagged store,
context assembler, and compactor with audit log. Run the generic
use case with `python3 reference/context_tagging.py` and the
self-tests with `python3 reference/context_tagging.py --selftest`.






