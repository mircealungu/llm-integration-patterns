---
layout: default
title: "Build on Generators, Not Models"
redirect_from: /model-bound-prompt/
redirect_from: /one-wish-per-genie/
permalink: /build-on-generators-not-models/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../managing-change-over-time/">Managing Change Over Time</a>
</nav>


<!-- Alternative name: Version Model and Prompt Together. -->

*Treat a model and its prompt as one generator, and make the generator, not the model, the unit a feature selects, versions and swaps.*

## Context

A feature is implemented by sending a prompt to an LLM. The prompt was written and tuned on one model. Over time, the feature needs to run on other models too: for availability when a provider is down, for cost when a cheaper tier suffices, or when a vendor releases a newer snapshot. Because models and provider APIs look interchangeable, switching models looks as simple as pointing the same prompt at another model or endpoint.

## Problem

A prompt that works on one model may not work on another. The second model may ignore instructions, apply a rule differently, or read an edge case its own way.

How can a feature be built so that selecting or changing a model does not silently change what the feature does?

## Problem in Zeeguu

When Zeeguu [crawls](../zeeguu/#crawling) a new article, one LLM call assesses multiple aspects of it: its CEFR difficulty [level](../zeeguu/#cefr-levels), and whether it is disturbing, paywalled, or promotional. The same LLM call also writes a short preview summary for each easier level. To reject a paywalled article, the prompt let the model reply with a single bare word (`unfinished`) instead of writing the full assessment. One prompt template served both providers, Anthropic and DeepSeek, selected by a `--provider` flag in the crawl job (with round-robin as the code's default).

At the end of July 2026, after a server-side update to DeepSeek, the crawl job (`--provider deepseek`) began rejecting 90 to 100% of articles as paywalled. The maintainers read this as a DeepSeek regression and switched the crawler to Anthropic, which on the same prompt rejected only 2 to 3%. In fact, the updated DeepSeek model simply interpreted the prompt differently, taking the one-word `unfinished` shortcut on almost every article where Anthropic rarely did.[^sg-717] Running the same prompt on a different model had silently changed what the feature did, and nothing in the code flagged it.

## Forces

- **Every model reads the same prompt its own way.** Models differ in how they read ambiguous wording, in their formatting habits and in how readily they stop early: an instruction that allows a short answer ("if X, reply only with Y") is taken more eagerly by some models than by others. Even request settings such as thinking effort change how a model judges the same text. A prompt iterated on one model ends up fitted to that model without anyone deciding so. *(pushes toward pairing each model with its own prompt and settings)*
- **Models and provider APIs look interchangeable.** Frontier models are capable enough that, for simple, well-specified tasks, they often are interchangeable, making it easy to assume the same holds for more complex prompts. Because provider APIs also share the same shape (messages in, text out), switching models is a trivial change. *(pushes toward swapping the model alone and keeping the prompt template)*
- **Maintaining prompts and checking models costs effort.** Writing a separate prompt for every model multiplies the text to maintain, and evaluating each model-prompt pair on real inputs takes time and review whenever a prompt or model changes. *(pushes toward one shared prompt and untested swaps)*

## Solution

We call a model together with its prompt template a *generator*, because together they form the black box that generates text. Each generator has an identity combining its model identifier and its prompt version, so changing either produces a new generator. Model-specific request settings that affect behavior (such as thinking effort, temperature, token budget, and stop sequences) belong to the generator too, and changing them calls for a new generator as well.

Make the generator, not the model, the unit a feature selects, versions and swaps. Moving to a backup, a cheaper tier, or a newer snapshot means switching to another generator, never pointing the same prompt at another model.

<figure class="img">
  <a href="/images/build-on-generators-not-models-diagram.svg"><img src="/images/build-on-generators-not-models-diagram.svg" alt="Failover between evaluated generators: the backup shares the prompt by default and forks its own if evaluation shows divergence; with no evaluated backup, the call fails visibly."></a>
  <figcaption>Failover between evaluated generators: the backup shares the prompt by default and forks its own if evaluation shows divergence; with no evaluated backup, the call fails visibly.</figcaption>
</figure>

Admit a generator to a feature only after evaluating how its model reads its prompt on recorded production inputs. Compare the outputs themselves, not only whether they parse: how many items each generator rejects, which labels it assigns, how often it agrees with the current generator on the same inputs, and, on a sample checked by hand or rated blind by another model, how good its texts are. Even a few dozen real inputs catch gross divergence.

Multiple generators can point to the same prompt, following a copy-on-divergence rule (much like copy-on-write): share one prompt across models by default, and fork a model-specific copy only when an evaluation shows that a model reads the shared one differently. Sharing avoids maintaining duplicate wording for the common case, but it is a convenience, not a claim of equivalence: a new generator pointing to an existing prompt still requires evaluation before admission.

A failover uses only the generators admitted for that feature. A feature with only one evaluated generator has no backup: when that generator is down, the call fails visibly rather than silently running an untested substitute.

## Solution in Zeeguu

Zeeguu's crawler and simplification generators are declared in one module.[^sg-generators] Callers name a feature, and the module decides which generator serves it; when a provider cannot serve a request (an outage, a rate limit, or a reached spend limit), the next declared generator runs once, without retrying the failed provider, using its own model and prompt, and the stored output records whichever generator's model and prompt version actually answered.[^sg-run] Simplified, the registry reads:

```python
GENERATORS = {
    ASSESS_AND_SUMMARIZE: [
        Generator(model="deepseek-chat",    prompt=assess_prompt,
                  prompt_version="assess_summary_v2"),
        Generator(model="claude-haiku-5-5", prompt=assess_prompt,
                  prompt_version="assess_summary_v2"),
    ],
    LEVEL_SIMPLIFICATION: [
        Generator(model="deepseek-chat",    prompt=strict_prompt,
                  prompt_version="level_strict_v1"),
        Generator(model="claude-haiku-5-5", prompt=plain_prompt,
                  prompt_version="level_plain_v1"),
    ],
}
```

In the code, the model identifiers are imported from `models.py` (Anthropic pins a version; DeepSeek exposes only the floating `deepseek-chat` alias), and model-specific request settings (such as Haiku's thinking budget) attach to each model identifier in `claude_client.py`. Two Zeeguu features show the shared and forked cases:

- **Converging on a shared prompt (article assessment).** Rather than maintain two prompts, Zeeguu closed the bare-word `unfinished` shortcut by replacing it with required fields (`INCOMPLETE_ARTICLE: YES/NO`), letting DeepSeek and Claude Haiku share one assessment prompt.[^sg-717] Evaluating both generators on production articles caught two differences before rollout. DeepSeek applied the prompt's three-paragraph rule literally and rejected more short articles (19% vs. 2 to 3% on Anthropic); the maintainers kept the stricter behavior and lowered the monitoring alert to match.[^sg-threshold] On the same prompt, Haiku 5.5 needed low-effort thinking enabled (with thinking off, it missed disturbing articles and let twice as much junk through).[^sg-haiku-eval]
- **Forking on divergence (article simplification).** When Zeeguu runs on-demand [article simplification](../zeeguu/#article-simplification) to a learner's level, `LEVEL_SIMPLIFICATION` pairs each model with its own prompt. DeepSeek runs a *strict* prompt, which adds hard per-level limits (at A1, at most eight words per sentence) and lists the article's words that are too rare for the level. The backup is Claude Haiku with a simpler prompt that omits those extra constraints. On 66 articles in 11 languages, rated blind by another LLM, the strict prompt raised DeepSeek's simplifications from about 3.3 to 4.1 out of 5, but made Haiku's less faithful to the original.[^sg-simplify] Sending the strict prompt to the backup would have made the backup worse.

## Consequences

### Benefits

- **Divergences surface before production.** Differences are caught once, during evaluation, rather than during an outage or after an upgrade. Acceptable shifts, such as DeepSeek's stricter rejections, become known and calibrated for in advance.
- **Prompts split only when models actually diverge.** Sharing one prompt by default avoids maintaining duplicate wording across models that read it alike; only models whose evaluations diverge carry their own prompt.

### Liabilities

- **Nothing stops an untested generator from shipping.** Declaring a generator does not prove anyone ran it on real inputs. Likewise, editing a shared prompt to fix one model silently changes every other generator that uses that prompt until the team checks each one again. A brief note or link to the evaluation next to each generator records what the team actually tested.
- **Upkeep grows with the generator list.** Each additional generator adds settings and potentially a prompt to maintain and re-evaluate whenever its model changes, so a second generator is worth declaring only for features where availability or cost tiering justifies the effort. A saved sample of production inputs and a comparison script keep re-evaluation cheap.
- **A feature with no evaluated backup goes down with its provider.** Refusing to substitute an untested model protects correctness, but the feature stops working during an outage until the team evaluates and adds a second generator.

## War Story: The Outage That Started as a Prompt Bug

Zeeguu already had two providers for article assessment, yet ended up with a week-long outage. When DeepSeek rejected 90 to 100% of crawled articles at the end of July 2026, the maintainers blamed the model and removed DeepSeek from the crawl job on 2 August. Three weeks later, Anthropic hit its monthly spend limit, and assessment stopped across every language for over a week. Because a prompt bug on a new model looked like a broken provider, the team threw away a working backup before checking the prompt.

## Known Uses

- **[Slack](https://slack.engineering/slack-ai-the-path-to-multi-cloud/)** evaluates new models per feature against "internal quality and metrics bars" before adopting them and maintains a per-feature "model hierarchy for every AI feature" for fallback. Their account treats the model alone as the unit and never mentions whether different models in a feature use different prompts.
- *Prior art.* **[DSPy](https://arxiv.org/abs/2310.03714)** (Khattab et al., ICLR 2024) starts from the same premise, that hand-written prompts do not transfer cleanly across models, and compiles declarative pipelines into model-specific prompts optimized against a metric. This pattern is the lightweight architectural rule for applications that still maintain hand-authored prompts.
- *Tooling.* **[Langfuse](https://langfuse.com/docs/prompts)** lets each versioned prompt carry a JSON `config` object bundling the target model and request settings (such as temperature, token budget, and reasoning effort), confirming that prompt, model, and settings version together, though as a tool rather than a documented deployment.

Together, these corroborate the pieces of the pattern, though we found no documented production deployment outside Zeeguu that pairs each model in a feature with its own evaluated prompt.

## Related Patterns

[Track Output Provenance](../track-output-provenance/) stamps every stored output with the generator that produced it, so the unit selected and swapped here is also the unit recorded there.

[Fail-Fast Provider Chain](../fail-fast-provider-chain/) decides *when* to move to the next generator; this pattern decides *what* the next one is allowed to be.

[Centralized Model Selection](../centralized-model-selection/) keeps every model identifier in one place, keyed by the job each model does. Combined with this pattern, that central registry maps each feature to its generators instead of a single model.

[Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/) catches an answer that does not parse. A swapped model that answers a slightly different question parses fine, so only an evaluation of its decisions catches it.

[^sg-717]: The measurements are in zeeguu/api#717, which replaced the bare-word rejection with fields. On six complete Danish articles, DeepSeek answered every one with `unfinished` in under a second; with required fields, it assessed all six and rejected six truncated copies.
[^sg-threshold]: Commit `67ecda2b` ("Retune the coverage threshold to the post-#717 baseline") in the `zeeguu/api` repository: 118 of 629 Danish articles rejected on 29 August 2026 (averaging 190 words against 598), so the coverage alert was lowered to match.
[^sg-haiku-eval]: `tools/eval_haiku_models.py` and the module docstring of `zeeguu/core/llm_services/claude_client.py` (14 October 2026), in the `zeeguu/api` repository.
[^sg-simplify]: `simplify_text` in `zeeguu/core/llm_services/simplification_service.py` and the evaluation described in `zeeguu/core/llm_services/prompts/level_simplification.py`, in the `zeeguu/api` repository.
[^sg-generators]: `GENERATORS` and `Generator` in `zeeguu/core/llm_services/generators.py`, in the `zeeguu/api` repository.
[^sg-run]: `_run_generators` and `_store_level_summaries` in `zeeguu/core/llm_services/simplification_and_classification.py`, and `test_provider_failover.py`, in the `zeeguu/api` repository.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../reject-and-reprompt/">← Reject and Reprompt</a><a class="nav-next" href="../track-output-provenance/">Track Output Provenance →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BBuild+on+Generators%2C+Not+Models%5D+&labels=feedback%2Cmanaging-change-over-time&body=%2A%2ARe%3A%2A%2A+Build+on+Generators%2C+Not+Models%0A%2A%2ASection%3A%2A%2A+Managing+Change+Over+Time%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fbuild-on-generators-not-models%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
