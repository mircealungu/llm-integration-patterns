---
layout: default
title: "Treat LLM Output as Untrusted Input"
redirect_from: /defensive-output-parsing/
permalink: /treat-llm-output-as-untrusted-input/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../trusting-llm-output/">Trusting LLM Output</a>
</nav>


*Validate every LLM response at the boundary as if it came from an untrusted user: check its format, completeness, and invariants in code, fail closed, and never treat a valid parse as proof of correctness.*

## Context

An application calls an LLM and feeds the reply into downstream code, persistent storage, or user-facing interfaces. Validating external input is standard engineering practice: no web form goes unchecked. Yet teams easily forget to treat LLM responses the same way, because they arrive through the application's own code and prompts and look like internal data.

Even when a provider enforces a structured schema,[^dop-providers] LLM output crosses an untrusted boundary. A vendor's model update can alter reply behavior without any change to application code, a reply can cut off at the token limit, or the model can emit plausible-looking content that violates domain rules, carries unsafe markup, or is wrong in meaning.

[^dop-providers]: OpenAI has enforced a requested [JSON schema](https://developers.openai.com/api/docs/guides/structured-outputs) since August 2024 and Anthropic [since November 2025](https://platform.claude.com/docs/en/build-with-claude/structured-outputs). [DeepSeek's JSON Output](https://api-docs.deepseek.com/guides/json_mode) guarantees valid JSON but not a schema.

## Problem

Treating an LLM response as trusted internal data fails across three layers. Syntactically, a malformed or truncated reply crashes downstream code or triggers silent default fallbacks (such as treating an unreadable verdict as valid). Structurally and safely, a reply that parses cleanly can still violate domain invariants (such as an example sentence that omits the target word, a nonexistent ID, or unsafe markup). Semantically, even a well-formed reply that passes every code check can still be factually or contextually wrong. How can an application consume LLM output safely without letting malformed, unsafe, or unverified replies corrupt downstream state?

## Problem in Zeeguu

Before a learner practices a saved word in vocabulary exercises, Zeeguu asks an LLM to check whether the machine translation saved with it is right. Originally, the prompt asked for a single pipe-separated line starting with either `VALID` (if the translation was fine) or `FIX` (followed by the corrected word and translation), along with a few classification fields such as frequency and [CEFR level](../zeeguu/#cefr-levels). For example, an approved word and a fix correcting the French *campagne* from "campaign" to "countryside" looked like this:

```text
VALID|common|A1|single_word||
FIX|campagne|countryside|common|A2|single_word|||
```

In October 2026, Zeeguu upgraded the validator from Sonnet 4.5 to Sonnet 5.5 without changing the prompt. Instead of starting straight with `VALID` or `FIX`, the new model began writing out its reasoning first. Because the call was capped at 200 tokens, it often ran out of tokens before ever printing the verdict line: on 22 of 50 production cases, the reply cut off early. When Zeeguu's parser found neither `VALID` nor `FIX`, its fallback rule assumed the translation was valid. All 22 truncated replies were therefore silently approved, even though almost all of them were wrong translations that needed fixing.[^dop-834]

[^dop-834]: Pull request [#834](https://github.com/zeeguu/api/pull/834) in the `zeeguu/api` repository, with the measurement on the 50 cases.

## Forces

- **Trusting the output is easy.** Most responses look clean, and providers increasingly enforce JSON schemas, so passing replies straight into application code usually works during development. *(pushes toward trusting the response)*
- **LLM replies fail in ways schemas cannot prevent.** Models wrap answers in prose, cut off at token caps, refuse requests, violate domain invariants, and produce plausible-looking errors in meaning. *(pushes toward validating every response at the boundary)*
- **Deterministic code cannot verify everything.** Code can check syntax, bounds, language, and references against known inputs, but cannot judge whether a free-text answer is semantically accurate; treating a passing parse as trustworthy lets semantic errors enter trusted state. *(pushes toward separating code checks from semantic verification)*
- **Discarding slightly messy replies wastes paid calls.** A reply wrapped in a markdown code fence or stray prose still holds a valid answer, so rejecting every imperfect reply throws away work the application already paid for. *(pushes toward salvaging minor formatting slips)*

## Solution

Place an explicit validation boundary around every LLM call and treat every reply as untrusted input. Always:

- **Parse inside a guard and fail closed.** Run parsing and checks inside a `try`/`except` guard, and degrade to a fallback instead of raising an uncaught exception. The fallback must fail closed, never silently count as a pass: skip the item, retry, or ask a backup generator if there is one, and use a default only when that default is genuinely safe.
- **Enforce every invariant code can verify.** Even when a provider enforces a schema, check what schemas do not guarantee: completeness (no truncation at the token limit), non-refusal, safety (escaping or sanitizing text before rendering or storing), and input-dependent invariants (such as checking that a returned index falls inside the input text, that a cited ID exists, that a sentence uses the expected language, or that a generated example actually contains the target word). Where no schema is enforced, check types, ranges, and required fields as well.
- **Never equate a valid parse with trustworthy semantics.** Passing deterministic checks proves only that a reply is safe for code to handle, not that its meaning is right. Where semantic accuracy matters, keep the output marked as unverified ([LLM Content Validation Tracking](../llm-content-validation-tracking/)) or route it through a semantic check ([LLM-Checking-LLM](../llm-checking-llm/)) rather than treating it as ground truth.
- **Make fallbacks visible.** Log every fallback with its raw response text and increment a counter. That way, a change that breaks responses shows up as a spike rather than quietly emptier results.

Where they pay off:

- **Request the format.** Where the provider can enforce a schema, ask for it: formatting errors then disappear at the source.
- **Repair only known formatting errors.** Where the provider cannot enforce a schema, strip known wrappers (such as markdown code fences) and attempt a plain parse. If the model wrapped the output in prose, extract the expected structure and parse that; reject anything else rather than guess. Start with an empty repair list and add a rule only when the fallback log shows the same error recurring. Smaller models break the format more often, so their repair list grows longer.

Put deterministic checks in code, where they are fast and easy to test, rather than piling ever-longer formatting rules into the prompt. As providers improve, less syntax-repair code is needed, but the boundary itself does not go away: schemas do not prevent truncation, refusals, violated domain invariants, or semantic errors, and a backup generator may not enforce a schema at all. Waiting for providers therefore shrinks the syntax-repair layer rather than removing the need for this pattern (illustrated below).[^dop-regress]

[^dop-regress]: Provider guarantees cannot be taken on trust either: a provider can ship a regression like any other dependency, and DeepSeek's own documentation warns that its JSON mode "may occasionally return empty content." Checks in code remain the last line of defense.

<figure class="img">
  <a href="/images/treat-llm-output-as-untrusted-input-diagram.svg"><img src="/images/treat-llm-output-as-untrusted-input-diagram.svg" alt="A provider that enforces a schema sends JSON straight to the check; output from one that does not has its syntax repaired in code first. Either way, code checks what no schema guarantees (completeness, no refusal, and valid indices), and any failure degrades to a fallback instead of raising an exception."></a>
  <figcaption>A provider that enforces a schema sends JSON straight to the check; output from one that does not has its syntax repaired in code first. Either way, code checks what no schema guarantees (completeness, no refusal, and valid indices), and any failure degrades to a fallback instead of raising an exception.</figcaption>
</figure>

## Solution in Zeeguu

The fix answers each part of that failure. The validator now requests structured output against a JSON schema, so no free text can precede the verdict. Because models fill schema fields in order, placing a `reason` field first lets the model explain its thinking inside the schema before committing to an answer. Raising the token limit from 200 to 1000 ensures that explanation never crowds out the verdict. With the schema enforced, no repair layer is needed. Because a call is billed only for the tokens the model actually writes, raising the cap costs nothing on a short reply. And a reply that still cannot be read no longer counts as a pass: the word stays unchecked and the failure is reported. On the same 50 cases, no reply was wrongly passed. Simplified, the validator reads:[^dop-validator]

```python
def validate(word, translation, sentence):
    try:
        # a JSON schema with `reason` first; room for the whole reply
        reply = ask_llm(prompt, schema=VALIDATION_SCHEMA, max_tokens=1000)
        result = parse(reply)              # an unreadable reply raises
    except Exception as error:
        report(error)                      # shows up in error tracking
        return None                        # no verdict: the word stays unchecked
    return result
```

[^dop-validator]: `validate_and_classify`, `_ask` and `_parse_response` in [`zeeguu/core/llm_services/translation_validator.py`](https://github.com/zeeguu/api/blob/c853d767/zeeguu/core/llm_services/translation_validator.py), in the `zeeguu/api` repository.

The same kind of check guards the example sentences that an LLM writes for each saved word. Before storing or showing generated sentences, code checks that the target word appears in each one and drops any sentence that omits it.[^dop-examples] Checking whether the sentence uses the word in the learner's saved sense is a question of meaning, so that goes to a second model ([LLM-Checking-LLM](../llm-checking-llm/)).

[^dop-examples]: `anchorable_examples` in [`zeeguu/core/exercises/example_contexts.py`](https://github.com/zeeguu/api/blob/85740de9/zeeguu/core/exercises/example_contexts.py), added in commit `6d0ead5f8` (October 2026), in the `zeeguu/api` repository. If the sentence cannot be split into words, the check keeps it rather than drop every example. The meaning is judged by a second LLM call; an example it does not pass goes into the `example_sentence_misfit` table and is not used again (`zeeguu/core/model/example_sentence_misfit.py`).

## Consequences

### Benefits

- **Bad replies degrade safely instead of corrupting state.** Malformed, truncated, or invariant-breaking replies are caught at the boundary and lose at most one item instead of crashing the feature or silently approving bad data.

### Liabilities

- **The fallback rate has to be watched.** Users never see a malformed response, so only the log and fallback counter reveal when a prompt or model change starts breaking responses.
- **One parser per kind of call.** Each prompt asks for its own output format, so each needs its own parser and check, kept in step with the prompt as either changes. Zeeguu has about a dozen such functions.

### Caveats

- **Repair can hide a broken reply.** The more the code repairs, the more it guesses: closing the brackets of a reply cut off at the token limit turns it into valid JSON that is silently missing its last items. Repairing only known formatting errors, and rejecting the rest, keeps the guessing small.
- **A reply can pass every check and still be wrong.** Code rejects what it knows to be impossible, such as a negative price, but not a plausible value that happens to be false. Those errors reach the user unless a model or a person checks for them.

## Known Uses

- **[G-Research](https://www.gresearch.com/news/building-a-code-review-tool-the-llm-patterns-that-actually-work/)**'s code-review tool treats LLM output as "unverified input." It strips formatting wrappers before parsing (since some providers return bare JSON while others use markdown fences) and validates every finding against an authoritative rule index, rejecting invalid ones outright. It also detects truncation via the `length` finish reason (the API's signal that a reply was cut off) and retries with a lower cap, and sends structurally invalid output back to the model for one repair pass ([Reject and Reprompt](../reject-and-reprompt/)).
- **[Honeycomb](https://www.honeycomb.io/blog/hard-stuff-nobody-talks-about-llm)**'s Query Assistant parses the LLM output, "correct[s] it (if it's correctable)," validates it, and instruments parse vs. validation errors separately before running the query.
- *Prior art.* The [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/) lists Improper Output Handling as a risk and advises developers to "treat the model as any other user, adopting a zero-trust approach, and apply proper input validation on responses coming from the model." Its primary concern is security (such as injection or XSS when LLM output reaches a database or browser); this pattern applies the same zero-trust boundary to format, completeness, and domain invariants as well.
- *Prior art.* Finding the expected structure and skipping the text around it is the LLM-output version of [island grammars](https://doi.org/10.1109/WCRE.2001.957806) (parse the fragments of interest, skip the rest) and other error-tolerant parsing long used to pull structure out of irregular input.
- *Libraries.* [Instructor](https://python.useinstructor.com/) (Pydantic validation with automatic retry) and LangChain's [`OutputFixingParser`](https://python.langchain.com/api_reference/langchain/output_parsers/langchain.output_parsers.fix.OutputFixingParser.html) package parts of this pattern for reuse.

## Related Patterns

[LLM-Checking-LLM](../llm-checking-llm/) is one way to check what code cannot decide: a second model judges semantic properties, with the cheap check in code running first. A failed check of either kind can trigger a retry, as in [Reject and Reprompt](../reject-and-reprompt/), while [LLM Content Validation Tracking](../llm-content-validation-tracking/) records whether stored outputs have passed further verification. [Build on Generators, Not Models](../build-on-generators-not-models/) matters here too: a backup generator on a different provider may not enforce the same JSON schema as the primary.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../per-user-consumption-budget/">← Per-User Consumption Budget</a><a class="nav-next" href="../llm-checking-llm/">LLM-Checking-LLM →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BTreat+LLM+Output+as+Untrusted+Input%5D+&labels=feedback%2Ctrusting-llm-output&body=%2A%2ARe%3A%2A%2A+Treat+LLM+Output+as+Untrusted+Input%0A%2A%2ASection%3A%2A%2A+Trusting+LLM+Output%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Ftreat-llm-output-as-untrusted-input%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
