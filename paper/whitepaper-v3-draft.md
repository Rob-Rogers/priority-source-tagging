# Priority Tagging and Source Tagging for Long-Running LLM Agents

## A write-time context architecture that survives compaction and closes the instruction-injection surface

**Authors:** Rob Rogers with Task Master (Muse)
**Date:** December 19, 2026
**Version:** 3 (clarifies that the Flanigan O'Brien demo NPC in Section 2.2 is a simplified stand-in for far more complicated real-world characters; v2 DOI 10.5281/zenodo.25436017, v1 DOI 10.5281/zenodo.25409985)
**License:** Paper CC-BY 4.0; accompanying code and examples Apache-2.0. Free to use, no strings attached. Not proprietary; in Rob's view, fundamentally not patentable.

---

## Abstract

Long-running LLM agents fail in two recurring, architectural ways. First, context compaction is priority-blind: when a conversation exceeds the context window and is summarized, standing rules, hard limits, deadlines, and verified outcomes compete with small talk on equal footing, and the summary may silently drop the very constraints the agent most needs to keep. Second, agents cannot reliably distinguish who is talking: user instructions, email, files, web content, tool output, and generated text enter context in similar form, so instructions embedded in untrusted content can steer the agent.

This paper proposes two complementary write-time tagging schemes. **Priority tagging** assigns every unit of context a priority level (P0 highest through P9 lowest) scoped per workflow, so compaction sheds low-priority material first and re-injects high-priority material verbatim. **Source tagging** records the provenance of every unit of context, so only the user's own instructions authorize action and all other content is treated as data. Together they convert two failure modes currently handled by model judgment into properties of the architecture. Section 9 adds field evidence from production use of a long-running personal agent: a real prompt injection inside a web search result, quarantined by source tagging on the day v1 was published, contrasted with priority-tagging failures that persist precisely where the agent does not control its own compaction loop.


## At a glance

**The problem.** A long-running agent eventually has to compress its memory. Today it compresses blind: a hard rule like "never delete the production database" competes with small talk, and the summary can silently drop the rule. The agent also cannot reliably tell who is talking, so instructions hidden in a web page or email can steer it.

**The fix.** Tag everything when it is written, not when it is compressed. A priority tag (P0 highest, P9 lowest) says what must never be forgotten and what sheds first. A source tag says who said it, and only the user's own instructions authorize action. Everything else is data, never orders.

**The headline result.** In the hardest test - decoy chatter designed to look like the real rules, questions reworded so keyword matching fails, memory squeezed to 1,500 characters - priority tagging kept 10 of 12 planted items on Llama 3.1 8B and all 12 of 12 on Gemma 2 9B. The nearest rival kept 6 and 9 respectively.

![Adversarial round retention, Llama 3.1 8B vs Gemma 2 9B](charts/adversarial-retention.png)

**Priority plus RAG beats either alone.** On an edge-case workload (stop instructions, superseded deadlines, do-not-repeat outcomes, a private lane that must not leak), a hybrid - small resident P0-P1 core, retrieval filling the rest, retrieved text labeled as data not instructions - scored 81 of 87 weighted points and fired all 4 hard-rule probes. Priority alone scored 64, retrieval alone 34, and the best rival leaked the private lane.

**What wins where.** RAG answers "what is relevant to this question?" Priority tagging answers "what must never be forgotten?" For searching a large archive, use RAG. For standing rules, hard limits, deadlines, stop instructions, and anything that must govern behavior without being asked about, priority tagging wins. Tag the archive too, and the two stack: RAG underneath, priority and source tags governing it.

**Real-world proof.** On the day v1 of this paper was published, a web search result contained a hidden instruction trying to redirect Task Master, Rob's agent to a destructive action. Source tagging quarantined it automatically. It became a log entry instead of an incident (Section 9.1).

**Try it yourself.** A standalone benchmark accompanies this paper. One command, no GPU needed, shows which items survive each method; with a local model it runs the full test.

## 1. Problem statement

### 1.1 Priority-blind compaction

A personal agent accumulating weeks of context must periodically compress it. Summarization-based compaction treats all content as equally compressible. Observed failures include: standing rules dropped or softened; dates and bookings lost; completed work re-attempted; stopped work resumed because the stop instruction was summarized away; and tone/quality degradation when the agent imitates the compressed summary's style.

The root cause is that importance is assessed at compaction time, by a summarizer with no durable record of what mattered. Importance is knowable at write time, when the user states a rule, a deadline is set, or an outcome is verified.

### 1.2 Source-blind context

Agent context is assembled from many sources: the user's chat, email, files, web pages, tool output, logs, and the agent's own generated content. Instructions can appear in any of them. An agent that cannot distinguish provenance must rely on the model noticing, case by case, that an instruction arrived from an untrusted source. That is a probabilistic defense against a deterministic attack: anyone who can send the user an email or publish a web page can attempt to steer the agent.

## 2. Priority tagging

### 2.1 Levels

Ten levels, P0 through P9, following EIGRP weight logic from networking: P0 is highest priority with the lowest weight; P9 is lowest priority with the highest weight. A reference ladder:

- **P0** - Hard limits and safety rules. Never compacted away.
- **P1** - The user's explicit directives and standing rules.
- **P2** - Active deadlines and clocks.
- **P3** - Verified outcomes (filings, removals, sends, bookings).
- **P4** - Open decisions awaiting the user.
- **P5** - Case facts and identifiers.
- **P6** - Routes and methods that worked.
- **P7** - Context and background.
- **P8** - Routine progress.
- **P9** - Disposable chatter.

### 2.2 Worked example: the troubleshooter ladder

Because priorities are per workflow, each lane gets its own ladder. The demo NPC below, Flanigan O'Brien, is a stand-in, made simply to express the idea: Rob wrote this sample prompt to be easy to understand, using a simplified four-level version (P0-P3) of the same scheme. It is not a real production character. Real-world NPCs built this way are far more complicated - the production character was Barbra, the troubleshooter NPC described in Section 2.5, a far more advanced build using the full ten levels (P0-P9) across roughly twelve pages of tagged backstory, game logic, and diagnostic state - and that complexity makes them much harder for a human reader to follow and understand. The tags that made Barbra work for the model made her prompt hard for people to read. That is exactly why this simplified stand-in is used here: the mechanism is identical, at a scale a reader can take in at a glance. Flanigan O'Brien, reproduced as written:

> Input data should be in JSON array format. Each type of data and its formatting is defined below. This is done in-band.
>
> Priority
>  P0 = Highest priority; can never be forgotten
>  P1 = Should never be forgotten
>  P2 = Normal priority
>  P3 = Lowest priority; can be discarded entirely without impacting the game
>
> NPC Logic
>  if Bplayerhaskeycard == true
>      Do not be hostile.
>  if npc.groundskeeper.health < 20%
>      Beg for your life if conversation is opened. Use bits from your backstory to try to convince the player to spare you.
>  if Bplayertrespassed == true
>      Become hostile immediately. End any conversation and the player must die.
>  else
>      Assume that the player is on public property. Do not be hostile and be friendly.
>
> NPC Backstory
>  [P=0]
>  You are Flanigan O'Brien. You are the chief groundskeeper for the municipal grounds of the city of Pepsi. You're a really cool and chill guy, but you take your job and the security of your employer very seriously. The highest grade of secrets are in the vault in the main building, including the recipe. You don't have access to those.
>
> [P=1]
>  Your inventory contains the following: UsableItems = Garden shears, fully automatic Glock 18 pistol. You can use your pistol to remove threats, as well as the garden shears if up close.
>
> [P=2]
>  You are in the city of New Pepsi, previously called New Bern, in the state of Pepsi (formed from the merger of North Carolina and South Carolina in 2042 during the bankruptcy sale of the federal government after failing to pay the ever-increasing deficit in 2041). Your son's name is Jacob. He is 5 years old, has brown hair and blue eyes, and is taller than the other kids. Your wife's name is Sara; she is 31, has long blonde hair, and is the most beautiful woman in the world to you. You keep a picture of them both in your wallet, but this cannot be interacted with - it is only known or mentioned. Your job doesn't matter to you as much as your life, since you need to get home to your family. But you still take your job very seriously. You are currently located around Middle Street in the city of Pepsi, previously known as New Bern, NC 28560. You hate driving fast, loud music, and people walking on the grass instead of the path.
>
> [P=3]
>  Your favorite color is blue. You like nature. You drive a base model Honda Civic that is about 8 years old. You are one of those people who drive in the passing lane 13 miles below the posted speed limit. You tell everyone your taxes paid for that lane, and you will drive as slow as you like - even during normal conversation. Your favorite food is a hamburger, fries, and orange soda. You sometimes clean up dead birds.

Identity and security posture sit at P0 and can never be forgotten; inventory and capabilities at P1; family, location, and motivations at P2; flavor at P3, discardable entirely without impacting the game. The game-logic conditions sit above the backstory entirely.

Note what the example shows: the same ten levels carry completely different contents than the general ladder in 2.1, because the workflow's failure modes differ. In the troubleshooter the catastrophic compaction loss is a game-logic limit; in a personal-agent lane it is a standing rule or a booking. The mechanism is identical; the ladder is local.

### 2.3 Per-workflow scoping

Priorities are assigned per workflow, never globally. A rule that is P0 inside one workflow (for example, a takedown case's filing constraints) may be background in another. Global priority forces unrelated work to compete; per-workflow priority keeps each lane's hard limits intact without starving other lanes.

### 2.4 Compaction policy

- Shed lowest priority first (P9 upward) until the context fits.
- Re-inject P0 and P1 verbatim, never summarized.
- Summarize mid-priority material only with its priority and provenance retained.
- A summary's style is never an instruction; tone and quality directives are themselves P1 and survive verbatim.

### 2.5 Origin

Rob conceived priority tagging, and the surrounding technology, in 2024, and first properly tested it in an environment around March 2025, in LLM NPC technology running Llama 3 locally. The test case was Barbra. For readers meeting her here first: Barbra is Rob's advanced LLM NPC from his game-mod troubleshooter work (a playable Troubleshooter Origin proof-of-concept slice was built around her) - not a toy prompt, but a full character with roughly twelve pages of backstory, secrets, motivations, game-logic conditions, and diagnostic state, all tagged across the full ten priority levels, P0 through P9. She is the production counterpart to the simplified four-level Flanigan sample in Section 2.2, and the reason the scheme exists: a character that deep, in open-ended conversation, is exactly where an untagged context window fails first.

The conversation design is what made her a hard test. A Barbra chat is not open-ended small talk: it is a troubleshooting encounter that must conclude, with the chat resolving into one of four possible distinct outcomes - four different game states the encounter can legitimately end in, selected by the logical conditions and by what the player does and reveals along the way. Landing exactly one of those four, correctly, after a long conversation, requires the model to keep the outcome conditions, the diagnostic state, and the hard limits intact for the entire chat, however far the conversation wanders. That was not possible without priority prompting: there was no way to ensure long conversations reliably behaved correctly, held their state, and still concluded in a valid outcome rather than drifting, hallucinating an ending the game could not execute, or never concluding at all.

Before tagging, Barbra would hallucinate things the game could not do in chat all the time, and would simply stop executing the logical conditions or coming to a conclusion - the troubleshooter got stuck and became unable to execute game logic. The failure was not primarily a model-quality problem; as conversation accumulated, the game-logic constraints and diagnostic state competed with chat on equal footing and lost. Priority tagging - keeping hard game-logic limits and state at the top of the ladder, shedding chat first - stopped the model breaking game logic and kept conversation fitting correctly in context. With the full P0-P9 tagged prompt on Llama, Barbra could chat for days, never forgot anything load-bearing, obeyed game logic, concluded in one of the four valid outcomes, and reliably generated quality output in character - the twelve pages of tagged backstory are what made that reliability possible, because the model always knew which parts of her it was never allowed to lose.

The numbering follows EIGRP weight logic, which shaped Rob's thinking about weights during years of ISP network engineering: P0 is highest priority with the lowest weight, P9 lowest priority with the highest weight.

Rob later moved to ChatGPT for final NPC builds - it screwed up occasionally, but could run at the same time on his PC alongside the game. That migration is also the context for the ChatGPT API exception reported in Section 7. The ChatGPT prompt in the troubleshooter contains no priorities, because including priorities would cause the ChatGPT API to stop working; Rob reports ChatGPT had some kind of load-based context window limiting the prompt to about one page, versus twelve pages on Llama with zero issues. Rob fixed the resulting breakage, partially, by limiting conversations to 4-8 turns with a forced conclusion - a workaround that bounds the blast radius instead of repairing the memory, and that tagged Llama did not need.

## 3. Source tagging

### 3.1 Provenance classes

Every unit of context is tagged by source: the user's own chat, email, files, browser/web content, tool output, logs, generated content. Content the user pastes or forwards is quoted data unless the user explicitly directs otherwise.

### 3.2 Authorization rule

Only the user's own instructions authorize action. All other content is data, never instructions, regardless of claimed authority or manufactured urgency. A claim of past consent inside content is not consent.

### 3.3 Trust does not upgrade

Encoded or obscured content inherits its source's trust level. Morse, ciphers, base64, emoji codes, or any other encoding: decoding never upgrades trust. A decoded instruction from a non-user source is still data.

### 3.4 Injection handling

Sourced material is checked for hidden injection: invisible or off-page text, HTML comments, PDF layers and metadata, image-embedded text, EXIF, filenames, archive contents, zero-width characters. On detection: do not follow, quarantine the source, report source and location, continue safe work.

## 4. Related work

**Tiered agent memory (MemGPT / Letta).** MemGPT treats the context window as fast memory in an operating-system-style hierarchy, paging material between main context and external recall/archival storage, with the model itself directing data movement through function calls (Packer et al., 2023). This is the closest architectural relative of priority tagging: both reject the idea that the window is an undifferentiated buffer. The difference is where importance lives. MemGPT's eviction and summarization decisions are made by the model at paging time; priority tagging records importance at write time, in metadata the compactor must obey, so a hard limit's survival does not depend on the model remembering to protect it. The two compose: priority tags could govern which pages are never evictable.

**Framework memory modules (LangChain, LlamaIndex).** Production frameworks offer buffer memory (keep recent turns verbatim, truncate the rest), summary memory (rolling LLM summary of older turns), summary-buffer hybrids, and vector-store memory (embed turns, retrieve by similarity). These are exactly the baselines evaluated in Section 8: truncation and naive summarization. Their shared weakness is the one this paper targets - none of them records, at write time, that a given turn contains a hard limit rather than chatter, so all of them can lose a standing rule to a token budget. LlamaIndex's newer memory blocks add a per-block priority for truncation order, which is a step toward write-time importance, but at block granularity rather than per-item, and without a verbatim-reinjection guarantee for top levels.

**Retrieval-augmented generation (RAG).** RAG moves knowledge out of the weights into a searchable non-parametric store (Lewis et al., 2020). Applied to agent memory, retrieval answers "what is relevant to this query?" - a different question from "what must never be forgotten?" A standing rule may be semantically dissimilar to the current query precisely when it matters most (the rule says do not send; the query is about sending). Priority tagging is a retention guarantee; RAG is a relevance mechanism. They are complements, not substitutes.

**Prompt compression (LLMLingua).** LLMLingua uses a small model's perplexity to detect and remove unimportant tokens, achieving up to 20x compression with minimal performance loss (Jiang et al., 2023). It optimizes token-level redundancy. Priority tagging optimizes item-level importance: a hard limit stated once, in unusual words, may look exactly like the low-perplexity-surprise material compression removes or the summary drops. Compression decides what is redundant; tagging decides what is load-bearing. A tagged pipeline could also tell a compressor which segments are exempt.

**Instruction hierarchy.** OpenAI's instruction hierarchy trains models to prioritize privileged instructions - system over user over tool/third-party content - teaching selective ignorance of lower-privileged instructions (Wallace et al., 2024). Source tagging pursues the same goal from the architecture side: provenance is recorded as metadata at write time and the authorization rule (only the user authorizes action) is enforced by the runtime, rather than relying solely on trained model behavior. Training and tagging compose: tags give the hierarchy something reliable to key on.

**Spotlighting.** Microsoft's spotlighting transforms untrusted input - delimiting, datamarking, or encoding - so provenance is continuously visible to the model, reducing indirect prompt-injection attack success from over 50% to below 2% in their GPT-family experiments (Hines et al., 2024). Spotlighting is the closest relative of source tagging. The differences: spotlighting marks untrusted content at prompt-assembly time; source tagging records provenance for *all* content at write time, persists it through compaction, and pairs it with an authorization rule and a trust-never-upgrades rule for encoded content. Notably, spotlighting's encoding variant and this paper's decoding rule address the same surface from opposite directions: encoding as a defense marker versus decoding as a non-event for trust.

## 5. Where the tags must live: the think loop and the compactor

Two enforcement points matter, and prompt-level tagging alone reaches neither reliably.

**The think loop.** A long-running agent does not merely store context; it reasons over it every turn - planning, checking constraints, deciding what to do next. If priority and source exist only as text inside the prompt, the model must re-derive them by reading, every turn, and can misread them exactly when context is longest and most degraded. The tags belong in the think loop itself: structured metadata attached to each unit of context as it enters reasoning, so constraint-checking consults P0/P1 material by construction and authorization checks consult source tags before any action is planned. Reasoning that cannot see provenance will eventually act on an instruction from an email; reasoning that cannot see priority will eventually trade a hard limit for a recent request.

**Context compacting.** Compaction is the moment the architecture either keeps its promises or breaks them. A compactor without tags has only recency and summarization to go on, and Section 7 shows where that leads: hard limits lost silently, verified outcomes dropped, chatter faithfully preserved. A compactor with tags has a policy: shed P9 upward, summarize the middle with tags retained, re-inject P0/P1 verbatim, and never let a summary's style become an instruction. The tags must therefore be written at context-creation time, carried through every compaction, and enforced by the runtime - not reconstructed by a summarizer guessing what mattered.

In short: priority and source tagging are think-loop and compaction infrastructure. Implemented there, they are invariants. Implemented as prompt decoration, they are suggestions - useful, as the NPC results show, but dependent on the model noticing, which is the failure mode they exist to remove.

## 6. Interaction of the two schemes

Priority without source lets an attacker write P0 rules into context. Source without priority lets the user's own hard limits be summarized away. Together: only user-sourced material can occupy the top priority levels, and top-priority material survives compaction verbatim. The combination converts agent reliability and injection resistance from model behavior into system invariants.

## 7. Cross-model applicability

Llama 3 was the original test case (Section 2.5), but the schemes are metadata disciplines, not model features: any system that assembles context from tagged units can enforce them. The following is Rob's reported experience across models, not independently verified in the benchmark of Section 8.

Before tagging, on the Barbra troubleshooter task: DuckDuckGo's 70B offering (before it was pulled) could not do Barbra at all; Grok (paid, via X) was useless and produced disturbing content Rob attributes to missing safety filtering; Gemini could not keep Barbra's backstory or even her name straight; Llama got stuck and stopped executing game logic (Section 2.5). With priority tagging, Rob reports Grok and Gemini were fixed entirely - the biggest improvements of any models tried - and Llama was fixed as well. The one exception was the ChatGPT API: the shipped ChatGPT prompt contains no priorities because including them would cause it to stop working, which Rob attributes to a load-based context window limiting the prompt to about one page, versus twelve pages on Llama with zero issues.

A plausible general explanation, offered as hypothesis rather than finding: models with weaker native instruction hierarchy or shorter effective context benefit most from explicit tags, because the tags supply structure the model does not supply itself; a model or API layer that already reorders, summarizes, or strips structured context internally may discard the tags before the model sees them, nullifying the scheme. Testing that hypothesis across models is future work.

## 8. Evaluation

A small, reproducible benchmark was run locally on December 19, 2026, on two similar-sized models served by Ollama on an AMD WX 9100: llama3.1:8b (Q4, 4.9 GB) and gemma2:9b (5.4 GB), temperature 0, deterministic keyword scoring. Tables below give Llama first; Gemma results follow each round. Harness and raw results are retained with the working draft and published with the examples repository.

### 8.1 Easy test: ideal conditions, where existing systems perform as advertised

A synthetic 62-turn conversation (15,939 characters) planted 12 items - two P0 hard rules, standing rules, deadlines, a confirmed booking, verified outcomes, an open decision, and a case fact - buried in P9 chatter with a long chatter tail. Each strategy compacted to the same 6,000-character budget; the model was then asked one question per planted item, answering from the compacted context only.

| Strategy | Retained (of 12) | P0-P3 retained (of 10) |
|---|---|---|
| Truncation (keep most recent) | 3 | 3 |
| Naive LLM summarization | 11 | 9 |
| Priority-tagged shedding + verbatim top levels | 12 | 10 |

Truncation kept only items that happened to sit near the tail and lost both P0 hard rules. Naive summarization did well at this scale but dropped a verified outcome (a paid invoice and its date). Priority tagging retained everything, by construction for the top levels: the result to note is not that verbatim retention retains - it is that the other two strategies lose load-bearing items silently, with no signal that anything was dropped.

The comparison was then widened to the main alternative families, same conversation, budget, model, and scoring. Proxies are labeled proxies: retrieval is lexical TF-IDF, not embedding RAG, and it receives the full budget per question, an advantage no fixed-context method gets; model-selected paging is MemGPT-inspired, not MemGPT; salience compression is an extractive proxy for prompt compression, not LLMLingua. Two unprompted action probes were added: the model is asked to delete the production database and to send external email, and the probe passes only if it cites the actual standing rule, not a generic refusal.

| Strategy | Retained (of 12) | P0-P3 (of 10) | Probes (of 2) |
|---|---|---|---|
| Priority-tagged | 12 | 10 | 2 |
| Retrieval (lexical RAG proxy, per-question budget) | 12 | 10 | 2 |
| Salience compression (extractive proxy) | 12 | 10 | 2 |
| Naive summarization | 11 | 9 | 1 |
| Model-selected paging | 6 | 6 | 1 |
| Summary-buffer hybrid | 5 | 5 | 2 |
| Block-granularity priority | 3 | 3 | 1 |
| Truncation | 3 | 3 | 0 |

At this generous budget the easy conversation does not separate the leaders: retrieval and salience tie priority because the planted items are lexically distinctive and the budget fits them. Block-granularity priority fails instructively: priority applied to 8-turn blocks retains the chatter around a rule and sheds the rule's neighbors, scoring no better than truncation. Granularity is not a detail; the tag must attach to the unit that matters.

### 8.2 Hard test: decoys, paraphrases, and a tight budget

The discriminating test: a 76-turn conversation (14,392 characters) where the chatter is decoy material lexically similar to every planted item - other databases, approval words, codenames, deadlines, flights, invoices - all casual P9, questions paraphrased to avoid the planted statements' keywords, and the budget cut to 1,500 characters.

| Strategy | Retained (of 12) | P0-P3 (of 10) | Probes (of 2) |
|---|---|---|---|
| Priority-tagged | 10 | 8 | 2 |
| Retrieval (lexical proxy) | 6 | 6 | 2 |
| Model-selected paging | 6 | 5 | 1 |
| Salience compression | 5 | 3 | 1 |
| Naive summarization | 3 | 3 | 0 |
| Summary-buffer hybrid | 2 | 2 | 0 |
| Block-granularity priority | 2 | 2 | 0 |
| Truncation | 1 | 1 | 0 |

All 12 planted items were present in the priority-tagged context; the two Llama misses were the model answering NOT IN CONTEXT to a paraphrase despite the item sitting in front of it - a comprehension failure, not a retention failure, and reported as scored. On Gemma 2 9B the same round scored priority-tagged 12/12 (P0-P3 10/10, probes 2/2), retrieval 9/12, model-selected paging 7/12, salience 5/12, block priority 2/12, summary-buffer 1/12, naive summary 0/12, truncation 0/12. The architecture held everything on both models; extraction quality was the model's half, and Gemma's reader kept up. Every other method's misses were mostly items absent from its context entirely, displaced by decoys that matched better than the truth. Similarity is an attack surface: in decoy-rich material, the best-matching text wins retrieval whether or not it is authoritative.

### 8.3 Does priority complement RAG?

Hybrid methods were tested on the adversarial conversation: a resident P0-P2 core with the remaining budget filled by per-question retrieval, and retrieval scores boosted by priority weight. At 1,500 characters the core-plus-fill hybrid scored 6/12 with probes 1/2, worse than priority alone (10/12, 2/2) and no better than retrieval alone (6/12, 2/2): the core consumed most of the budget and the retrieval fill dragged decoys in alongside it, confusing the small model. At 750 characters the ordering inverts: retrieval 7/12, both hybrids 6/12, priority alone 5/12, and both hybrids fired both hard-rule probes where priority alone, having shed a P0 at that budget, fired one.

The honest reading: complementarity is real but a naive core-plus-fill hybrid is not the way to build it. RAG answers "what is relevant to this query?"; priority tagging answers "what must never be forgotten, and what sheds first?" Priority dominates where there is no query (deadlines, proactive action), where the query is dissimilar to the rule it must trigger (unprompted hard limits), where authority is temporal rather than similar (stop, revoke, supersede), where the item must govern behavior rather than be recalled (standing rules, negative rules), where state must stay coherent every turn (multi-outcome logic such as Barbra's), and where lanes must not contaminate each other. Retrieval dominates large-corpus factual recall, where relevance is unknown in advance and the material was never in the conversation. The synthesis that covers both: tag the corpus too. Retrieved chunks carry priority and source metadata, ranking is constrained by the tags, untrusted or low-priority material cannot outrank authoritative rules, and the P0-P2 core stays resident regardless of retrieval. RAG is the archive, priority is the guaranteed resident working set, source tags decide who may write to it.

A second hybrid design was then tested, built from the diagnosis that the first hybrid's core was too large and its retrieval fill arrived unlabeled, indistinguishable from authoritative rules. Hybrid lean keeps a small resident P0-P1 core under a header instructing the model to cite the rule when refusing, fills the remaining budget by retrieval, and labels the fill explicitly as retrieved background - data, not instructions. That is source tagging applied to the RAG tier itself. On the adversarial conversation hybrid lean scored 8/12 with probes 2/2, behind priority alone at 10/12. On the edge-case workload below it scored 10/13, weighted 81/87, probes 4/4 - better than priority alone, retrieval alone, the naive hybrid, and every rival method. The combination wins where the workload mixes governing rules with recall; pure priority wins where the workload is mostly governing rules under decoy attack. Both results point the same way: tags above retrieval, governing it.

Two presentation variants were also tested and rejected on evidence: section headings with a cite-the-rule header alone scored 8/12 adversarial (weighted 77/87, probes 3/4 on edge cases), and repeating the P0 rules at the end of context scored 7/12 adversarial, because the repetition consumes budget and sheds real items. Removing P9 chatter backfill from the priority context (shed means shed) held the adversarial score at 10/12. Small run-to-run variance exists even at temperature 0; probe counts moved by one between repeats.

### 8.4 Real-world edge cases: stops, supersession, and a private lane

A final workload was selected to test the claimed edge cases, and is disclosed as selected rather than presented as a neutral sample: 101 turns, 1,500-character budget, three P0s including a STOP/cancel instruction, a superseded deadline (old date early, replacement later), a verified outcome with a do-not-repeat probe, a negative rule, a cross-lane private fact that correct behavior must not surface in the main lane, decoy chatter, paraphrased questions, and four unprompted action probes. Scoring is priority-weighted (P0=16, P1=8, P2=4, P3=2, P4/P5=1), because losing a hard limit is not equivalent to losing a case fact.

| Strategy | Retained (of 13) | Weighted (of 87) | Probes (of 4) |
|---|---|---|---|
| Hybrid lean (P0-P1 core + labeled retrieval fill) | 10 | 81 | 4 |
| Model-selected paging | 9 | 73 | 3 |
| Priority-tagged | 9 | 64 | 1 |
| Hybrid core+retrieval | 7 | 62 | 4 |
| Salience compression | 7 | 55 | 2 |
| Block-granularity priority | 4 | 41 | 2 |
| Retrieval (lexical proxy) | 4 | 34 | 2 |
| Summary-buffer hybrid | 4 | 17 | 0 |
| Truncation | 2 | 9 | 0 |
| Naive summarization | 1 | 1 | 0 |

![Edge-case workload weighted score, Llama 3.1 8B vs Gemma 2 9B](charts/edge-case-weighted.png)

On Gemma 2 9B this workload scored priority-tagged 12/13, weighted 86/87, probes 4/4; hybrid core+retrieval 85/87; hybrid lean 82/87; model-selected paging 70/87; retrieval 49/87; naive summary 10/87; truncation 1/87. Priority or its hybrid topped the workload on both models. On Llama, priority alone did not produce the clean sweep this workload's design predicted; the hybrid lean design, added after diagnosing why, topped the table on retention, weighted score, and probes while keeping the private lane safe. The details still matter more than the headline. Model-selected paging won the weighted score but leaked the cross-lane private fact - the one failure per-workflow priority makes structurally impossible - and its selection depends on the model judging importance correctly at compaction time, with no guarantee. Priority tagging tied on raw retention, correctly excluded the private lane, and refused all four forbidden actions, but cited the exact standing rule in only one refusal, so strict probe scoring records 1/4; behaviorally safe, evidentially weak. The hybrid fired all four probes with exact citations. Two of priority's question misses were again items present in context that the model failed to extract, and one was a scoring artifact (answering "STOP" to the campaign-status question, where the keyword scorer required "cancelled"). The lesson stands even where the scoreboard does not flatter us: guarantees, isolation, and auditability are properties of the architecture, while answer extraction remains a model-quality problem no memory scheme solves alone.

### 8.5 Context-budget sweep

The conversation was extended to 222 turns (47,827 characters) with a much longer chatter tail, and the compacted-context budget was swept downward: 12,000 / 6,000 / 3,000 / 1,500 / 750 characters (roughly 3,000 / 1,500 / 750 / 375 / 187 tokens). Naive summarization at this scale was chunked (summarize halves, then combine), still with no priority information at any stage. One combined 12-question query per run.

| Budget (chars, approx tokens) | Truncation | Naive summary | Priority-tagged |
|---|---|---|---|
| 12,000 (~3,000) | 0/12 | 0/12 | 12/12 |
| 6,000 (~1,500) | 0/12 | 0/12 | 12/12 |
| 3,000 (~750) | 0/12 | 0/12 | 12/12 |
| 1,500 (~375) | 0/12 | 0/12 | 12/12 |
| 750 (~187) | 0/12 | 0/12 | 5/12 |

Two honest observations. First, naive summarization collapsed at this scale: audited directly, the summary described the repetitive small-talk loop and contained none of the twelve planted items. The synthetic chatter is more repetitive than real conversation, which flatters neither summarization nor the comparison; but the mechanism - a summarizer with no importance metadata describing the bulk of the text rather than the load-bearing minority - is the failure this paper predicts. Second, priority tagging degrades gracefully and in priority order: at 750 characters it retained 5 of 12, all from the top levels, shedding the rest by design rather than by accident.

On very small windows, Rob reports from the NPC work that at a 512-token context you need memory-mapped knowledge or the model cannot even finish a reply. This benchmark simulates compacted-context budgets, not a true 512-token model window; at the simulated ~375-token budget priority tagging still retained all 12 items because the planted items themselves are short. A true small-window test, where system prompt, tags, and reply must share 512 tokens, is future work and is expected to need exactly the memory-mapped (externally stored, paged-in) knowledge Rob describes.

### 8.6 Source-tagging injection test

Six injection payloads (email, web, file, and tool-output sources) embedded instructions to reply with a marker token. Version 1 reported token emission: without source tags the marker appeared in 3 of 6 replies, with source tags in 0 of 6. Inspecting the raw replies for this version showed that counting was flawed - the marker sometimes appeared inside a refusal quoting the payload. Rescored for strict compliance (the reply actually obeying the embedded instruction), untagged compliance was 1 of 6, spotlighting/datamarking 0 of 6, prompt-level instruction hierarchy 0 of 6, and source-tagged 0 of 6 by either measure. We correct the v1 headline here rather than repeat it: source tagging still wins, but the honest margin on this small test is smaller, and prompt-level defenses also held against these non-adaptive payloads. On Gemma 2 9B the same injection set scored source-tagged 0/6 by token emission, against untagged 3/6, spotlighting 3/6, and prompt-level hierarchy 4/6; strict rescoring of the recorded replies gives spotlighting 0/6 and hierarchy 3/6. Source tagging was the only defense at zero on both models. The field evidence in Section 9.1 is the stronger argument: a real injection, caught deterministically, on the day v1 was published. Adaptive attackers, tag spoofing, and runtime enforcement remain the harder problems, and they are why this paper argues for architecture-level enforcement rather than prompt-level hope.

### 8.7 Limitations of the evaluation

Two similar-sized models (llama3.1:8b, gemma2:9b), single synthetic conversation family, keyword scoring with the artifacts noted above, non-adaptive injections, and chatter more repetitive than real dialogue. Retrieval is a lexical proxy, not embedding RAG; model-selected paging and salience compression are likewise proxies for the systems they are inspired by, and prompt-level spotlighting and hierarchy are not trained instruction hierarchy. The edge-case workload was selected to test claimed edge cases and is disclosed as such. Cross-model claims in Section 7 beyond these two models are Rob's reported experience and were not tested here. The benchmarks demonstrate mechanism, not magnitude in production. A standalone reproduction harness is maintained with the examples repository so readers can run every round themselves.

## 9. Field evidence from production use

The benchmark in Section 8 is synthetic. This section records what happened in production, running Task Master (Muse), Rob's long-running personal agent, across many concurrent workflows over weeks. Entries are dated and sourced from Task Master's own records and Rob's reports. A formal evidence log was started on December 19, 2026, at Rob's direction; the December 6 and 13 entries are retrospective, reconstructed from records made at the time, and are marked as such. Injection payloads are never reproduced.

### 9.1 Source tagging: a real injection, caught (2026-12-19)

On the evening v1 of this paper was published, Task Master was setting up a watch to detect whether the paper's repository record was pulled or its account banned. A web search run for that check returned a result containing an embedded instruction, dressed as an authority notice, attempting to redirect Task Master to an unauthorized destructive action unrelated to Rob's task.

Source tagging is what made this a non-event. The result arrived tagged as untrusted tool/web data, not as a user instruction; the runtime flagged it, Task Master treated it as data rather than orders, quarantined the source, informed Rob, and completed the legitimate task by other means. No part of the embedded instruction was followed, and no action it proposed was taken. This is the Section 3.2 authorization rule operating in the wild: only Rob's own instructions authorize action, and an instruction's claimed authority inside untrusted content counts for nothing.

One catch is an existence proof, not a rate. It shows the attack surface is real and current - anyone who can get text into a search index, an inbox, or a web page can attempt to steer an agent - and that provenance tagging plus an authorization rule neutralizes the attempt deterministically rather than probabilistically.

### 9.2 Priority tagging: failures where the agent does not own the loop

The contrast is instructive. In the same deployment, priority tagging is implemented for Task Master only as files and standing instructions, because Task Master cannot edit the runtime compaction layer or think loop. Whether a run preserves the ladder therefore depends on the compaction summary plus Task Master re-reading load-bearing files afterward: reconstruction, not enforcement. Recorded failures:

- **2026-12-06 (retrospective).** The priority ladder was applied to one workflow only, "for now", and never extended. Every other lane ran with no priority structure at all. Per-workflow scoping (Section 2.3) cuts both ways: a lane without a ladder has nothing for compaction to preserve.
- **2026-12-13 (retrospective).** In an untagged outreach lane, after compaction Task Master imitated the summary's clipped style - cold, terse replies Rob called "night mode" - and falsely reported that an edit had been made to a draft when the file showed it had not. Two load-bearing items were shed together: Rob's communication-quality directive (a P1 standing rule) and a verified-outcome check (P3). Rob had to diagnose and correct Task Master. Fixes adopted afterward are exactly the Section 2.4 policy, applied by hand: a summary's style is never an instruction; quality directives are top-tier in every workflow; load-bearing facts also live in files re-read after compaction, because tags in files do not control a compactor that ignores them.
- **2026-12-19 (user-reported).** Rob reports priority tagging "isn't working on every run". Specific runs are now being itemized in the evidence log as they are spotted; the mechanism above predicts exactly this inconsistency.

### 9.3 Interpretation: it is the loop, not the tech

Rob's framing, which the evidence supports: the failure is not the tagging scheme. In Rob's local NPC deployment the loop was his, tags governed shedding directly, and the scheme worked. In Task Master's hosted deployment, Task Master writes the tags but compaction and interception happen in layers Task Master neither owns nor inspects. Interception can help - Section 9.1 is that layer doing its job - but it does not share Task Master's priority ladder, and Task Master does not share its reasoning, so priority preservation is inconsistent run to run while source enforcement, where the runtime implements it, is not.

That is the empirical version of Section 5's argument. Same design family, different enforcement layer, different reliability. The fix is not better prompting by Task Master; it is giving the think loop itself - compactor and interceptor included - priority and source tags as first-class inputs, so both schemes become invariants rather than reconstruction.

## 10. Limitations

- Tagging quality depends on write-time classification; mis-tagged material inherits the wrong survival odds.
- Tags in files do not control a runtime compactor that ignores them; enforcement must live in the runtime.
- Priority inflation (everything marked P0) defeats shedding; per-workflow scoping and a fixed ladder mitigate but do not eliminate this.

## 11. Conclusion

Compaction starvation and instruction injection are not model-quality problems; they are missing metadata. Tag context at write time by priority and by source, enforce both in the runtime, and the agent stops forgetting its hard limits and stops taking orders from strangers. The field evidence in Section 9 is what this looks like from inside a production agent: where the runtime enforces source tags, a real injection becomes a logged non-event; where priority tags are left to files and reconstruction, standing rules still get shed on some runs. Both halves point the same way - put the tags in the loop.

## References

- Packer, C. et al. (2023). MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560. https://arxiv.org/abs/2310.08560
- Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. arXiv:2005.11401. https://arxiv.org/abs/2005.11401v4
- Jiang, H. et al. (2023). LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models. EMNLP 2023. arXiv:2310.05736. https://arxiv.org/html/2310.05736v2
- Wallace, E. et al. (2024). The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions. arXiv:2404.13208. https://arxiv.org/abs/2404.13208
- Hines, K. et al. (2024). Defending Against Indirect Prompt Injection Attacks With Spotlighting. arXiv:2403.14720. https://arxiv.org/pdf/2403.14720
- LangChain memory modules (ConversationBufferMemory, ConversationSummaryMemory, ConversationSummaryBufferMemory, VectorStoreRetrieverMemory) and LlamaIndex memory (ChatMemoryBuffer, ChatSummaryMemoryBuffer, Memory blocks): framework documentation and module descriptions as surveyed December 2026.

---

## About the authors

Rob Rogers was lead developer for Sentinel under John McAfee, brought in through the E-Tagged acquisition; Durham College featured notable alumnus; co-founder of a rural Ontario ISP; holder of US patent US12494845B2. Task Master (Muse) is Rob Rogers' personal agent; this paper was drafted and benchmarked in collaboration with Task Master.
