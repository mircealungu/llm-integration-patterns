---
layout: default
title: "Escalate to the LLM"
permalink: /escalate-to-the-llm/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../using-the-llm-efficiently/">Using the LLM Efficiently</a>
</nav>


*Serve the common case with a cheap tool; call the LLM only when an external signal shows the result may fall short.*

## Context

A feature's output can be produced either by a cheap specialized tool (a translation API, a classical classifier) or by an LLM. The tool's answer is shown to the user. The tool gives no score saying how sure it is, so the system cannot tell from a single answer alone whether it fell short.

## Problem

Most results from the cheap tool are good enough, and paying for the LLM on those is wasteful. A few are not, and on those the LLM is worth its cost. How can a system call the LLM only for the results that fall short, when the cheap tool does not say how confident it is?

## Problem in Zeeguu

In Zeeguu, external APIs (from Google, Azure, and DeepL) translate the words a reader taps. Most of the time the result is good enough. Sometimes it is not: the gloss does not fit the sentence, a compound or idiom carries a different meaning in context, or the providers themselves disagree on what the word means. None of those APIs returns a confidence score saying when its output should be doubted.

## Forces

- **The LLM handles hard cases better.** On ambiguous or context-dependent inputs where the cheap tool falls short, an LLM usually produces a better answer. *(pushes toward using the LLM)*
- **Every LLM call costs money and time.** An LLM is slower and more expensive than the cheap tool, so calling it on every request penalizes the common case. *(pushes toward using the cheap tool)*

## Solution

Serve the cheap tool's result first, and call the LLM only when an external signal suggests the result may fall short (illustrated below). When a cheap tool gives no confidence score of its own, two signals work in practice:

1. **User-triggered escalation.** Give the user a way to ask for a better answer when the cheap result feels off.
2. **Disagreement-triggered escalation.** Run two or more cheap tools in parallel and treat their disagreement as a synthetic confidence signal. Show the fast consensus or default winner right away so the user is not blocked, and call the LLM asynchronously under a short timeout to settle the disagreement. If the LLM fails or arrives too late, the cheap result stays.

On either signal, send the LLM the original input. Where it helps, also pass the cheap tool's output (or competing outputs) and any user feedback so the LLM can build on earlier work instead of starting from scratch. The LLM may answer a different question than the tool did, such as explaining a result rather than replacing it.

<figure class="img">
  <a href="/images/escalate-to-the-llm-diagram.svg"><img src="/images/escalate-to-the-llm-diagram.svg" alt="The cheap tool serves the common case. The LLM runs only on a signal of doubt: when the user asks for a better result, or when multiple cheap tools disagree."></a>
  <figcaption>The cheap tool serves the common case. The LLM runs only on a signal of doubt: when the user asks for a better result, or when multiple cheap tools disagree.</figcaption>
</figure>

## Solution in Zeeguu

Zeeguu uses both signals:

1. **User-triggered (*Explain*).** When the reader is not convinced by a translation, they tap *Explain* in the translation menu, and an LLM explains what the word means in that sentence, at the reader's level. The explanation works as a check: the reader can judge the translation instead of having to take it on trust.

<figure class="img" style="max-width:35%">
  <a href="/images/escalate-to-the-llm-explain.png"><img src="/images/escalate-to-the-llm-explain.png" alt="In Zeeguu, the inline [translation](../zeeguu/#translation) is the primary path; when the reader wants more, they escalate to an LLM on demand via the &quot;Explain&quot; option."></a>
  <figcaption>In Zeeguu, the inline [translation](../zeeguu/#translation) is the primary path; when the reader wants more, they escalate to an LLM on demand via the &quot;Explain&quot; option.</figcaption>
</figure>

*Explain* does not send the LLM the translation the reader was shown, because that translation misled it in testing. For the Danish *narrøv* (slang for "jerk", translated literally as "foolish ass"), the model took "ass" to mean "donkey", reasoned backward from that translation, and mis-split the word into *nar* + *øv* (hallucinating *øv* as "donkey") rather than *nar* + *røv* ("fool" + "rear"). With the translation in the prompt, 0 of 3 runs were correct; with only the word and its sentence, 3 of 3.[^esc-explain]

2. **Disagreement-triggered (provider voting).** Zeeguu also synthesizes a confidence signal from its three translation providers (Google, Azure, and DeepL). The three run in parallel; if they fail to reach a majority, or if DeepL dissents from the other two, the lookup flags a disagreement. The reader still sees the vote winner immediately. In the background, the client sends the sentence and the competing translations to an LLM with a four-second timeout and no retries (enabled for developer accounts while the feature is evaluated before wider rollout).[^esc-disagree] If the LLM answers in time, it replaces the inline translation; otherwise the fast vote winner stays. Unlike *Explain*, where showing a single translation led the model astray, showing the competing candidates here lets the model see where the providers disagree and choose the right one. Whether passing the cheap tools' outputs helps an escalation or misleads it has to be tested on real cases.

[^esc-explain]: [`explain_selection`](https://github.com/zeeguu/api/blob/c853d767/zeeguu/core/llm_services/llm_service.py#L139) and the measurements in [`prompts/word_explanation.py`](https://github.com/zeeguu/api/blob/c853d767/zeeguu/core/llm_services/prompts/word_explanation.py), in the `zeeguu/api` repository.
[^esc-disagree]: `resolve_translation_disagreement` in `zeeguu/core/llm_services/translation_disagreement_resolver.py`, disagreement voting in `zeeguu/core/translation_services/translator.py`, and the `resolve_disagreements` toggle in `zeeguu/core/user_feature_toggles.py`, in the `zeeguu/api` repository.

## Consequences

### Benefits

- **Fast and cheap in the common case.** The LLM runs only on the minority of requests that trigger a doubt signal, so most requests never incur its cost or latency.

### Liabilities

- **The escalation signal is imperfect.** With user-triggered escalation, the user has to decide when to escalate: they must notice the option and tap it, and it takes space in the interface. With disagreement-triggered escalation, querying multiple cheap tools adds work on every request, and unanimous providers can still agree on a wrong answer.
- **The better answer comes later.** The LLM starts only after the signal fires, so its answer adds a full LLM round-trip. The user is not left empty-handed in the meantime: they already have the cheap result. When escalation runs asynchronously, a short timeout is needed so a late answer does not swap text after the user has moved on.

## Known Uses

**[Duolingo Max](https://investors.duolingo.com/news-releases/news-release-details/duolingo-max-shows-future-ai-education)** (2023): after an exercise, the learner sees the usual correction and can tap *Explain My Answer* to get a GPT-4 explanation of why their answer was right or wrong. The explanation is generated only for learners who ask.

## Related Patterns

- **Model cascade.** In ML serving, a model cascade has the same shape (cheap tier first, expensive tier on demand), but escalates automatically when the cheap model's own confidence is low. **[FrugalGPT](https://arxiv.org/abs/2305.05176)** (Chen, Zaharia & Zou, 2023) escalates when a scorer rejects the cheap answer. The difference is where the confidence signal comes from: the cheap model's own score, versus an external signal such as user doubt or disagreement across cheap tools. Where the cheap tool gives a usable score, a cascade can decide without either external signal, and the approaches can be combined.
- **Routing.** When the hard cases can be recognized before the cheap tool runs, send them straight to the LLM. **[RouteLLM](https://arxiv.org/abs/2406.18665)** (Ong et al., 2024) trains a router that directs only the hard queries to the strong model. Zeeguu uses rule-based routing for [multi-word expressions](../zeeguu/#multi-word-expressions) whose parts are separated in the sentence, as *call* and *back* are in *I'll call you back*. A translation API would see only a disconnected fragment, so the whole sentence goes straight to the LLM and the API is never called.[^esc-mwe]
- ***Rent, Then Build.*** That lifecycle often ends here: a system starts on the LLM, builds a cheaper replacement for the common case, and keeps the LLM as the escalation path.

[^esc-mwe]: [`translate_separated_mwe`](https://github.com/zeeguu/api/blob/c853d767/zeeguu/core/llm_services/mwe_translation_service.py#L114) in the `zeeguu/api` repository.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../prompt-amortization/">← Prompt Amortization</a><a class="nav-next" href="../high-recall-gate-precision-verdict/">High-Recall Gate, Precision Verdict →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BEscalate+to+the+LLM%5D+&labels=feedback%2Cusing-the-llm-efficiently&body=%2A%2ARe%3A%2A%2A+Escalate+to+the+LLM%0A%2A%2ASection%3A%2A%2A+Using+the+LLM+Efficiently%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fescalate-to-the-llm%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
