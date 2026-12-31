# LLM Content Validation Tracking

*Tag every stored LLM output with its validation state.*

## Context

An application stores LLM-generated data alongside records that people wrote or checked, and downstream features read both. Some of the generated data has been checked, some has not, and once stored the two look the same.

## Problem

How can trusted and untrusted LLM-generated data be told apart after it lands in the database, so each feature relies only on data verified to the level it requires?

## Problem in Zeeguu

Zeeguu has an LLM [rewrite each article](../zeeguu/#article-simplification) it offers at easier reading [levels](../zeeguu/#cefr-levels), and stores every version for the next reader who asks for that level. Most versions are fine, but some are not: the LLM sometimes writes a version in the wrong language, and readers find others confusing or broken. Once stored, a bad version looks like a good one, and it is served to every reader at that level.

## Forces

- **Checking before storing keeps the database clean.** If only output that passed a check is stored, everything in it can be trusted as it is. *(pushes toward checking before storing)*
- **Not every error can be caught before storing.** A cheap check can run on every output, but thorough verification by another model or a person is too expensive to run on everything. And some errors only a reader notices, such as a text that is correct but confusing. *(pushes toward catching errors after storing)*

## Solution

Maintain an explicit, queryable validation state for all LLM-generated content in the data model. Never let LLM-generated content silently become trusted data. Every query that reads this content filters on the states its use can tolerate. The validation state may be a simple flag, a counter of uses without complaint, a continuous confidence score updated as signals arrive, or several ordered levels (for example: rejected, alongside an ordered scale of unverified → auto-verified → accepted → confirmed). In the schema, this state can live either as columns on each generated table (avoiding joins on hot reads) or in a sparse side table keyed by artifact type and ID, creating a row only on the first signal (keeping updates, user reports, and auditing uniform without altering large content tables).

The state records how far an item has been checked, not that it is right. A confirmed item can still be wrong, so a later signal must be able to lower its validation state (illustrated below).

![[llm-content-validation-tracking-diagram.svg]]
*Every stored LLM-generated record carries a validation state, raised or lowered by checks and by what users report. Each use reads only the states it can tolerate: a low-stakes use accepts any level, a high-stakes one only confirmed records.*

## Solution in Zeeguu

Zeeguu started with the simplest form of this pattern on simplified article versions: a `broken` flag together with the reason it was set.[^cvt-broken] Most versions in the wrong language were caught before storage by a language check that asked the LLM to write the version again (*Reject and Reprompt*). For versions already stored, an audit script flagged any that slipped through, and reader reports marked a version broken after two learner reports or a single teacher report (because a teacher's judgment carries higher trust). A broken version was no longer offered, and the next reader who asked for that level received a freshly generated one.

That flag only took trust away and lived separately from other generated artifacts such as example sentences. Zeeguu later introduced a shared, sparse side table (`content_trust`) keyed by artifact type and ID so every kind of generated content uses the same trust pipeline without altering large content tables.[^cvt-trust] A row is created only on the first signal, so untouched items need no storage and default to `unverified`. Each row keeps both an ordered state (`unverified` → `auto_verified` → `accepted` → `confirmed`, alongside `rejected`) and an additive log-odds score updated by automated checks, distinct-user clean uses (reading or practicing an item without reporting it), teacher confirmations, and user reports. Teacher signals carry higher weight than learner signals, and each user counts once per signal type so a single learner practicing one sentence twenty times counts as one clean use. Exercises exclude rejected sentences and rank the remaining ones within the learner's level by trust score; to avoid starving newly generated sentences, 10% of picks put the least-practiced candidates first.

[^cvt-broken]: `Article.broken`, `UserArticleBrokenReport`, `available_simplified_versions`, `generate_in_language`, and `tools/audit_stored_article_languages.py` in the `zeeguu/api` repository.
[^cvt-trust]: `ContentTrust`, `ContentTrustUserSignal`, `UserContentBrokenReport`, `ContentTrustService` (`zeeguu/core/llm_services/content_trust_service.py`), and `examples_to_show_query` (`zeeguu/core/exercises/example_contexts.py`, `EXPLORATION_RATE = 0.1`) in the `zeeguu/api` repository.

## Consequences

### Benefits

- **Each feature decides how much checking it needs.** High-stakes features read only outputs confirmed by an automated check or a human reviewer. Low-stakes features can also serve unverified output, while still excluding anything rejected.

### Liabilities

- **The data model carries extra state to maintain and query.** Every check and signal must update the state, and every reader must filter on it (adding a join if the state lives in a side table). Any query that omits the filter will serve rejected output.

### Caveats

- **Favoring validated content can starve new outputs.** When trust relies on user exposure (uses without complaint), always serving already-validated items prevents newly generated ones from ever being seen and promoted. Systems that rely on implicit user validation need to reserve some traffic for unverified content (an exploration-exploitation tradeoff).

## Known Uses

The documented uses are data-labeling tools. We found no first-hand account of an application that tracks the trust state of its own LLM output, which is one reason we consider this pattern still emerging.

- **[Argilla](https://docs.argilla.io/latest/how_to_guides/annotate/)**, an open-source platform for annotating and reviewing model-generated data, gives every record an explicit status: a model suggestion starts as *pending*, becomes a *draft* and then *submitted* as someone works on it, and ends up *validated* or *discarded*. A suggestion is never treated as correct until a human has moved it to *validated*.
- **[Label Studio](https://docs.humansignal.com/guide/ground_truths)**, another annotation tool, flags each item as ground truth or not and records whether it has been reviewed, so human-verified "gold" data stays clearly separate from unreviewed model predictions.
- **[Snorkel](https://arxiv.org/abs/1711.10160)** (Ratner et al., VLDB 2017) attaches probabilistic confidence to programmatically generated labels rather than treating them as ground truth: a confidence score rather than fixed states.

The three tools show the range of options for how finely trust is recorded: a lifecycle with several states (Argilla), a yes/no "gold" flag (Label Studio), and a probability score (Snorkel).

## Related Patterns

*Track Output Provenance* records how an artifact was made; this pattern records whether it has been confirmed. Together they answer both questions about a stored artifact. *LLM-Checking-LLM* is one way to check an output, and its verdict is what this pattern stores.

> [!draft]- Notes after the focus group
> - you need somebody that speaks two languages

> [!draft]- War Story taken out 2026-10-24 (the pairs are translator output, not LLM output)
> ## War Story: The State on the Wrong Row
>
> A state helps only if every use reads it where it is kept. Zeeguu stores each word and its translation once, as a shared pair, plus a copy for every learner studying it. Whether the translation is right is stored on the pair; whether a learner should study the word is stored on that learner's copy. When the check found a pair wrong, it marked the pair invalid and the checking learner's copy unfit. But the audio lessons chose words by the copies, not the pair, and other learners' copies of the same pair still looked fit. On 2026-10-18, 352 live audio lessons were built on pairs already marked invalid.[^cvt-352] The fix was to have the lesson selector read the verdict on the pair itself.
>
> [^cvt-352]: The comment above `NOT_INVALID` in `zeeguu/core/audio_lessons/word_selector.py` in the `zeeguu/api` repository.

