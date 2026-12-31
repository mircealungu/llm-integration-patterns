---
layout: default
title: "Track Output Provenance"
redirect_from: /llm-output-provenance/
permalink: /track-output-provenance/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../managing-change-over-time/">Managing Change Over Time</a>
</nav>


*Tag every stored LLM artifact with the model and prompt that made it.*

## Context

LLM-generated artifacts are written to persistent storage and reused for a long time, while the models and prompts that produce them keep improving. The prompts live in the code, next to the calls that use them. The prompt and the model change independently of each other, and a change to either can have a large effect on output quality.

## Problem

When a prompt or model improves, how can exactly the stale artifacts be found and regenerated, without reprocessing the entire store?

## Problem in Zeeguu

When a learner saves a word, Zeeguu stores the exact form encountered in the article, such as the German *Rabatten* (discounts). Zeeguu then generates and stores LLM example sentences for that word so every learner sees the same ones.

The prompt, version `v3`, told the model to use the word exactly in that form, even where the sentence needed another one. So one stored sentence offered *hohe Rabatten* (high discounts), where German grammar needs *hohe Rabatte*. In October 2026 a new version of the prompt, `v4`, fixed this for new sentences.[^prov-v4] But the store already held more than a hundred thousand sentences from several prompts and models. Regenerating all of them was out of the question; the maintainers needed to know which ones came from `v3`.

## Forces

- **Regenerating the entire store is wasteful.** When a prompt or model changes, throwing away every stored output and generating it again costs a call per item, including outputs produced by unaffected prompts or models. Some outputs have already been shown to users, so overwriting them changes content users expect to stay stable. *(pushes toward selective regeneration)*
- **The timestamp seems enough.** Every row records when it was created, and the code history says which prompt was deployed when. Recording more for every output costs schema changes and discipline on every write path. *(pushes toward recording nothing more)*
- **The request logs exist already.** An LLM gateway or the provider's dashboard records every call with its prompt and model. Storing the same facts again next to every output looks like duplication. *(pushes toward relying on the logs)*
- **The deployed configuration is not always what ran.** A backup generator, called when the main one fails, can answer from another provider, and two prompts can be live at once during an experiment. *(pushes toward recording what actually ran for each output)*
- **Prompts change by small edits.** Rewording a line in place is quick, and naming every edit as a new version feels like ceremony. *(pushes toward editing prompts in place)*

## Solution

Store with every LLM-generated artifact a record of the generator ([Build on Generators, Not Models](../build-on-generators-not-models/)) that actually produced it: the model, the prompt version (along with any behavior-affecting request settings), and when it was created. This record is the artifact's *stamp*. Keep each generator once in a shared generator table, and have every artifact point at its row. Request logs cannot replace the stamp: they are kept apart from the outputs, so a database query for stale outputs cannot see them.

Give each prompt a version name, and bump it whenever its text changes so the generator gets a new identity. Recording a hash of the prompt text, or failing a test or build when the text changes under the same version name, makes this hard to forget. Otherwise two different generators share the same stamp, and queries built on it return the wrong rows.

Regeneration then becomes a query: everything from a single flawed generator, everything sharing an outdated prompt version, or everything from a retired model. The same stamp structure and lookup pattern work across every kind of stored artifact.

## Solution in Zeeguu

Zeeguu keeps a table of generators, each a model name and a prompt version (illustrated below). Example sentences, article preview summaries, and audio lessons all reference that table, recording both model and prompt version.[^prov-entity] A single query found every sentence written by `v3`. Unused sentences were deleted so replacements are generated with `v4` when a learner next needs them; sentences already in use stayed.

<figure class="img">
  <a href="/images/llm-output-provenance-diagram.svg"><img src="/images/llm-output-provenance-diagram.svg" alt="Provenance as Zeeguu stores it. Each example sentence keeps its own timestamp and points at a shared `ai_generator` row naming the model and prompt version that produced it. All sentences from prompt `v3` (red) are found by a query on that table, and the stamp also tells DeepSeek and Claude apart on the same day."></a>
  <figcaption>Provenance as Zeeguu stores it. Each example sentence keeps its own timestamp and points at a shared `ai_generator` row naming the model and prompt version that produced it. All sentences from prompt `v3` (red) are found by a query on that table, and the stamp also tells DeepSeek and Claude apart on the same day.</figcaption>
</figure>

For the `v3` to `v4` switch alone, filtering by creation date would have worked, because `v4` replaced `v3` on a single day. Relying on timestamps and deployment history is tempting when it avoids an extra table, yet it breaks down as soon as backup models or multiple generators run during the same period. For over a year, Zeeguu's `v3` sentences were written by both DeepSeek and Claude, and the *Rabatten* sentence came from DeepSeek; only the stamp tells them apart.

Not every artifact is stamped this well. Full simplified article bodies record the model but not the prompt version, so a change to the simplification prompt cannot be traced in those stored articles.

[^prov-entity]: `AIGenerator` (`model_name`, `prompt_version`) in `zeeguu/core/model/ai_generator.py`, and the tables that reference it, in the `zeeguu/api` repository.
[^prov-v4]: The `v4` prompt: `zeeguu/core/llm_services/prompts/example_generation.py`, commit `b8bd9eb0`, in the `zeeguu/api` repository.

## Consequences

### Benefits

- **Selective regeneration becomes a query.** Re-run everything a given generator, prompt, or model produced and leave the rest. The same record supports audits and side-by-side quality comparisons across generators.

### Caveats

- **The guarantee lasts only as long as the discipline.** Every write path must stamp, including new kinds of artifacts added later, and every prompt edit must change the version. When a stamp drifts from what actually produced an artifact, queries built on it quietly return the wrong rows.

## War Story: The Nine Hundred Lessons

The audio lessons carried a label, but not a versioned generator stamp. Each word lesson teaches one word. A teacher voice asks the learner to say something in German:

```text
Teacher: How would you say you need at least ten minutes? [5 seconds]
```

In English, the second "you" is ambiguous (it can refer to the learner or to someone they are addressing), so a learner who only hears the audio cannot tell which of these to say:

- *Ich brauche mindestens zehn Minuten* (I need at least ten minutes)
- *Du brauchst mindestens zehn Minuten* (you need at least ten minutes)

In May 2026 the prompt was fixed. But about nine hundred stored lessons already had questions like this one (illustrated below).

<figure class="img">
  <a href="/images/llm-output-provenance-problem.svg"><img src="/images/llm-output-provenance-problem.svg" alt="How Zeeguu stored audio lessons before versioned generator stamps. Every lesson carried the same frozen label (`claude-v1`), whatever prompt had written it. The lessons with the ambiguous question (red) could only be found by their text."></a>
  <figcaption>How Zeeguu stored audio lessons before versioned generator stamps. Every lesson carried the same frozen label (`claude-v1`), whatever prompt had written it. The lessons with the ambiguous question (red) could only be found by their text.</figcaption>
</figure>

Every lesson carried the same label, `claude-v1`, and the prompt file had been edited in place many times. Nothing said which lessons came from which prompt. The nine hundred were found only by searching the scripts' text for the ambiguous phrasing. When a label never changes as the prompt changes, it tells the team nothing.

Relying on developers to remember to bump the version was not enough, so Zeeguu automated the check: a script hashes every versioned prompt and fails continuous integration (CI) if the text changes while the version name stays the same.[^prov-ci] Putting the same check in the unit test suite would catch the drift even earlier, before code is pushed.

[^prov-ci]: `tools/check_prompt_versions.py` and `.github/workflows/prompt-versions.yml` in the `zeeguu/api` repository.

## Known Uses

- **[DoorDash](https://careersatdoordash.com/blog/doordash-profile-generation-llms-understanding-consumers-merchants-and-items/)** stores versioned LLM-generated profiles and "treat[s] prompts as code", and **[Etsy](https://www.etsy.com/codeascraft/understanding-etsyas-vast-inventory-with-llms)** stores Pydantic-validated LLM attribute extractions over 100M+ listings. Both store LLM artifacts at scale and version prompts, though neither post details whether each stored artifact carries a generator stamp.
- *Tooling.* **[MLflow Prompt Registry](https://mlflow.org/docs/latest/genai/prompt-registry/)** and **[LangSmith](https://docs.langchain.com/langsmith/prompt-engineering-concepts)** both version prompts and link outputs to the prompt and model that produced them, confirming the need for generator-level provenance even though these are tools rather than documented in-app deployments.

## Related Patterns

[Build on Generators, Not Models](../build-on-generators-not-models/) makes the model and prompt pair the unit a feature selects and swaps; this pattern stamps every stored output with that same unit.

[LLM Content Validation Tracking](../llm-content-validation-tracking/) records whether an artifact has been confirmed. Provenance records how it was made. Together they say which artifacts to trust and which to regenerate. Joining the two also lets a system aggregate trust and rejection rates by generator, automatically detecting when one generator (or a silent provider update) proves less trustworthy than another.

[Rent, Then Build](../rent-then-build/) trains a cheaper replacement on labels an LLM produced. Provenance lets it leave out the labels from a generator later found to be noisy or biased.

[Reject and Reprompt](../reject-and-reprompt/) records a refusal with the generator that produced it, so the system does not ask again until the generator changes. That record relies on the same generator versioning.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../build-on-generators-not-models/">← Build on Generators, Not Models</a><a class="nav-next" href="../rent-then-build/">Rent, Then Build →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BTrack+Output+Provenance%5D+&labels=feedback%2Cmanaging-change-over-time&body=%2A%2ARe%3A%2A%2A+Track+Output+Provenance%0A%2A%2ASection%3A%2A%2A+Managing+Change+Over+Time%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Ftrack-output-provenance%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
