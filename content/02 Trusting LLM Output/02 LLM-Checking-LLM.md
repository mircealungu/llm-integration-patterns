# LLM-Checking-LLM

*Check the output of an LLM with a second LLM call that asks a narrow question about it.*

## Context

An LLM generates content that will be used or stored, and its output can be wrong. A narrow question about the result (is a sentence grammatical? does a summary stay faithful to its source? does an example use a word in the intended sense?) can be answered on its own, without redoing the whole generation. No deterministic check can answer it, and there are too many outputs for a person to review each one.

## Problem

How can an unreliable generator's mistakes be caught, when a second generator would be just as unreliable?

## Problem in Zeeguu {#llm-check-problem}

Zeeguu's vocabulary exercises drill a word inside an example sentence paired with the translation the learner is studying. When the learner's own reading does not supply a suitable sentence, an LLM generates one at their level. Even so, a generated sentence can use the word in a sense that does not match the target translation.

For example, the Danish word *selv* can mean *even* (as in *selv børn kan det*, "even children can do it"). Asked for a sentence teaching that sense, the generator wrote *Selv om det regner, går vi en tur* ("even though it's raining, we're going for a walk"), where *selv* is part of *selv om* (*even though*) rather than *even* on its own.[^check-selv] Other subtle mistakes slip through the same way: an ungrammatical sentence, or one that requires another form of the translation (*means* where the target is *mean*).

[^check-selv]: Generated in October 2025; a year later it sits in the generation prompt as a counterexample alongside a rule forbidding use of the word inside a larger expression.

> [!draft]- Previous Problem in Zeeguu and Solution in Zeeguu (German *Bank*, the sweep script)
> The vocabulary exercises need an example sentence for each word a learner studies, and an LLM writes them at the learner's level. That is an open-ended task: the sentence must sound natural, suit the level, and use the word. A generated sentence can still be wrong in one specific way: it may use the word in a *different* sense than the one being taught. For the German *Bank* (translated as *bank*), a generated sentence might use *Bank* in its other sense, *bench*. A learner who practices with that sentence learns the wrong meaning.
>
> A second, batched LLM call asks one narrow question of each generated example sentence for a given word learned by the learner: does it use the word in the intended [meaning](../zeeguu/#the-learner-model)? The check receives the word, the intended translation and the sentence, and returns only the IDs of the sentences that fail. Those sentences are dropped, and the exercise uses other sentences when they are available. If a word does not have any sentences left, it's dropped itself. This is easy to do in this particular case study. And it works because answering that single question is far narrower than writing a good sentence from scratch.

## Forces

- **A second LLM call is also fallible, and it is not free.** Another call can still return wrong verdicts, while adding tokens and latency. *(pushes toward relying on a single call)*
- **Some checks are too general for a deterministic test.** No rule can tell whether a word is used in the intended sense: that takes understanding the sentence. *(pushes toward a model checking the output)*
- **Human review does not scale to every generated output.** Having a person inspect every generated item is too slow and expensive for an application that produces content continuously. *(pushes toward automated verification)*
- **Human users are not expected to catch mistakes.** While users will see every output, they are not in a position to assess its correctness, nor they can be trusted to do so reliably. *(pushes toward automated verification)*

## Solution

Use one LLM call to generate a result, then a separate, differently prompted LLM call to ask one narrow question about it (illustrated below).[^check-separate] The checker's prompt holds only what the question needs (the item and the question about it) and asks for a short verdict.

This resolves the apparent paradox. A narrow question (*Is it grammatical?* or *Does it use the intended meaning?*) has a small, well-defined answer space and a clear pass criterion, which is easier for an LLM than open-ended generation. [Saunders et al.](https://arxiv.org/abs/2206.05802) measured this asymmetry: models judge whether an answer is right more reliably than they produce a right answer.


[^check-separate]: A separate call with its own prompt, not necessarily a different model.

![[llm-checking-llm-diagram.svg]]
*A second LLM call asks one narrow question about the output of the first. An output that passes is used; what happens to one that fails is a separate choice: drop it or regenerate it.*

A failed check still needs a retry policy, which this pattern leaves open: drop the result, or regenerate it with *Reject and Reprompt*. Dropping is cheapest and fits where individual items are expendable. Regenerating with the reason the check gave, within a bounded number of attempts, is *Reject and Reprompt*, whose loop works with any checker, including an LLM.

## Solution in Zeeguu

Before a generated sentence is used in an exercise, a second LLM call asks one narrow question: does this translation fit the word in this sentence? The checker receives the word, the translation, and the sentence, and evaluates three points in service of that question: whether the sentence is grammatical, whether the translation fits naturally in place of the word (in the required grammatical form), and whether it reflects the word itself rather than a larger expression around it. The *Selv om* sentence from <!-- site-skip -->`Section~\ref{llm-check-problem}`{=latex}<!-- /site-skip --><!-- paper-skip -->[Problem in Zeeguu](#llm-check-problem)<!-- /paper-skip --> fails on the third point. A sentence that fails is dropped, and the exercise uses other sentences that are available.[^check-example] The check catches errors the generator made because answering whether one translation fits one sentence is far narrower than writing a good sentence from scratch.

[^check-example]: `UserWordValidationService.validate_and_fix` and `_try_another_sentence` in `zeeguu/core/llm_services/validation_service.py`, recording failed examples in `ExampleSentenceMisfit` (`zeeguu/core/model/example_sentence_misfit.py`), in the `zeeguu/api` repository.

## Consequences

### Benefits

- **Semantic errors are caught without human review.** A narrow verification call catches mistakes no deterministic check can detect, such as a word used in the wrong sense. Generation and checking can sit behind a single internal function, so the rest of the application never sees the checker.

### Liabilities

- **Every item pays an extra LLM call.** Checking adds another call's tokens and latency to every generated output; if the errors are rare or minor, the check can cost more than it saves.

### Caveats

- **No guarantees.** LLM-checking-LLM lowers the error rate rather than eliminating errors. The checker is itself an LLM and returns its own false verdicts, so what passes is still best-effort.

## War Story: A Check Not Worth Its Cost

A check that works may still cost more than it saves. Zeeguu ran a second call over every [simplified article](../zeeguu/#article-simplification): it read each simplified title and body and returned grammar corrections, which were applied to the text.[^check-grammar] Between December 2025 and April 2026, roughly 96% of title corrections and 72% of body corrections changed two characters or fewer: small slips, not broken sentences. The check worked, but every simplified version paid an extra call for changes few readers would notice, so the grammar check is now disabled by default. Sometimes the errors a checker catches do not matter enough to justify the extra call, even when verification is cheaper than generation; teams have to measure the actual impact to know.

[^check-grammar]: `GrammarCorrectionService` in the `zeeguu/api` repository.

## Known Uses

- **[LLM-as-a-judge](https://arxiv.org/abs/2306.05685)** (Zheng et al., NeurIPS 2023) uses a separate strong LLM to score another model's open-ended outputs, now a standard evaluation technique.
- **[Self-Refine](https://arxiv.org/abs/2303.17651)** (Madaan et al., NeurIPS 2023) uses the same model with separate feedback and refinement prompts to critique and revise its own output, pairing this pattern's separate verification prompt with a refinement loop (*Reject and Reprompt*).
- **[G-Eval](https://arxiv.org/abs/2303.16634)** (Liu et al., 2023), shipped in evaluation frameworks such as **[DeepEval](https://deepeval.com/docs/metrics-llm-evals)**, uses a separate chain-of-thought (step-by-step reasoning) judge call to grade generated output.

## Related Patterns

*Treat LLM Output as Untrusted Input* handles what deterministic code can verify, such as format, language, or whether a target word appears. This pattern asks a second model what code cannot decide, such as whether the word carries the intended sense. The cheap check in code runs first. A failed check can feed *Reject and Reprompt*. Whatever happens on a failure, the verdict itself, pass or fail, can be stored with the output by *LLM Content Validation Tracking*, so later code knows what was checked.

This is different from generating more answers (as in an ensemble) or elaborating one (as in chain-of-thought), because the extra call checks a result rather than producing one. It also differs from intrinsic self-correction: asking a model to revise its own reasoning with no external signal rarely improves accuracy and can make it worse ([Huang et al.](https://arxiv.org/abs/2310.01798), [Stechly et al.](https://arxiv.org/abs/2402.08115)). The check works because it asks a *different* question in a *separate* call, much as checking a proposed answer is often easier than finding one.

> [!draft]- Notes after the focus group
> - LLM as a judge -- is this the same? 
> - be cynical prompting for an LLM when judging a paper, e.g. 
