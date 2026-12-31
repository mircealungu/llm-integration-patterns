---
layout: default
title: "Treat LLM Output as Untrusted Input"
redirect_from: /defensive-output-parsing/
permalink: /treat-llm-output-as-untrusted-input/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../trusting-llm-output/">Trusting LLM Output</a>
</nav>


*Check every LLM response in code before anything uses it, as if it came from a user: its format, and whatever code can tell about its content.*

## Context

An LLM is asked for output in a fixed format (JSON, or fields separated by a character such as `|`), and code reads that output. How strictly LLM providers enforce such a format varies and keeps changing.[^dop-providers] Deterministic checks can verify part of what the application needs: that the output parses, that a field holds an allowed value, and that a sentence uses the expected language or contains a given word.

Validating external input is standard practice: no web form goes unchecked. It is easy to forget to treat LLM responses the same way, because they arrive through the team's own code and prompt and look like internal data. Even so, a provider's model update can change those responses without any change to the application's code.

[^dop-providers]: OpenAI has enforced a requested [JSON schema](https://developers.openai.com/api/docs/guides/structured-outputs) since August 2024 and Anthropic [since November 2025](https://platform.claude.com/docs/en/build-with-claude/structured-outputs). [DeepSeek's JSON Output](https://api-docs.deepseek.com/guides/json_mode) guarantees valid JSON but not a schema.

## Problem

A malformed response breaks the code that reads it. It either causes a user-facing error or, worse, lets the code carry on with a wrong assumption (for example, treating an unreadable verdict as a yes). The same holds for a well-formed but unusable response, such as an LLM-generated example sentence that omits the target word. How can code use LLM output safely when some responses arrive malformed or unusable?

## Problem in Zeeguu

Before a learner practices a word they saved while reading, Zeeguu asks an LLM whether the translation they saved with it is right, and code reads the verdict out of the reply. The reply used to be a single pipe-separated line: `VALID` followed by word metadata (frequency, [CEFR level](../zeeguu/#cefr-levels) from A1 to C2, and phrase type), or `FIX` followed by the corrected word and translation. Below are two example replies (empty trailing fields are allowed); the second corrects the French word *campagne* from "campaign" to "countryside":

```text
VALID|common|A1|single_word||
FIX|campagne|countryside|common|A2|single_word|||
```

In October 2026, Zeeguu moved from Sonnet 4.5 to Sonnet 5.5. The new model behaved differently with the same prompt: it wrote its reasoning before the `VALID` or `FIX` verdict line. On 22 of 50 production cases, it hit the 200-token limit before reaching the line. The parser found neither `VALID` nor `FIX`, and its rule for an unexpected reply was to assume valid. So 22 replies were passed, and almost all of them were translations that needed fixing.[^dop-834]

[^dop-834]: Pull request [#834](https://github.com/zeeguu/api/pull/834) in the `zeeguu/api` repository, with the measurement on the 50 cases.

## Forces

- **Trusting the output is easy.** Most responses come back in the requested format, and more and more providers enforce it, so handing the response straight to the code is simple and usually works. *(pushes toward trusting the response)*
- **Models do not always follow the format.** Asked for JSON, a model may wrap it in a code fence, add a sentence first, stop halfway at the token limit, or refuse. *(pushes toward checking every response)*
- **Strict checks throw away usable replies.** A reply with a stray sentence around valid JSON may still say exactly what the code needs, and rejecting it loses a result. *(pushes toward accepting what looks close enough)*

## Solution

Check every LLM response in code before anything uses it, as the code would check input from a user. Always:

- **Parse inside a guard.** Run the parse and the checks inside a guard (a `try`/`except` around them), and when one fails, fall back instead of raising. The fallback must count as a failure, never as a pass: skip the item, retry, or ask a backup generator if there is one, and use a default only if it is the safe answer.
- **Check what code can decide about the content.** Even when a provider enforces a schema, verify what schemas do not guarantee: that the response is complete, that it is not a refusal, and that returned values make sense against the input (such as an index falling inside the input text). Where no schema is enforced, check types, ranges, and required fields as well. Go as far as deterministic code can: a language detector can catch a sentence in the wrong language, and splitting a sentence into words can catch a missing target word.
- **Make fallbacks visible.** Log every fallback with its raw response text and increment a counter. That way, a change that breaks responses shows up as a spike rather than quietly emptier results.

Where they pay off:

- **Request the format.** Where the provider can enforce a schema, ask for it: formatting errors then disappear at the source.
- **Repair only known formatting errors.** Where the provider cannot enforce a schema, strip known wrappers (such as markdown code fences) and attempt a plain parse. If the model wrapped the output in prose, extract the expected structure and parse that; reject anything else rather than guess. Start with an empty repair list and add a rule only when the fallback log shows the same error recurring. Smaller models break the format more often, so their repair list grows longer.

Put these checks in code, where they are deterministic and easy to test, rather than piling ever-longer formatting rules into the prompt. Stop where code can no longer decide: whether a sentence uses a word in the right sense is a question of meaning, and a model has to judge it ([LLM-Checking-LLM](../llm-checking-llm/)).

As providers improve, less syntax-repair code is needed, but the checks do not go away. A JSON schema does not protect against cut-off answers, refusals, or constraints a schema cannot express, and a backup generator may not enforce a schema at all. Waiting for providers therefore shrinks the repair layer rather than removing the need for this pattern (illustrated below).[^dop-regress]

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

- **A malformed response loses one result instead of crashing.** Repair and the checks recover what they can, and the fallback covers the rest: at worst, one item is missing or, as in Zeeguu, one word stays unchecked.

### Liabilities

- **The fallback rate has to be watched.** Users never see a malformed response, so only the log and fallback counter reveal when a prompt or model change starts breaking responses.
- **Repair can hide a broken reply.** The more the code repairs, the more it guesses: closing the brackets of a reply cut off at the token limit turns it into valid JSON that is silently missing its last items. Repairing only known formatting errors, and rejecting the rest, keeps the guessing small.
- **One parser per kind of call.** Each prompt asks for its own output format, so each needs its own parser and check, kept in step with the prompt as either changes. Zeeguu has about a dozen such functions.
- **A reply can pass every check and still be wrong.** Code rejects what it knows to be impossible, such as a negative price, but not a plausible value that happens to be false. Those errors reach the user unless a model or a person checks for them.

## Known Uses

- **[G-Research](https://www.gresearch.com/news/building-a-code-review-tool-the-llm-patterns-that-actually-work/)**'s code-review tool treats LLM output as "unverified input." It strips formatting wrappers before parsing (since some providers return bare JSON while others use markdown fences) and validates every finding against an authoritative rule index, rejecting invalid ones outright. It also detects truncation via the `length` finish reason (the API's signal that a reply was cut off) and retries with a lower cap, and sends structurally invalid output back to the model for one repair pass ([Reject and Reprompt](../reject-and-reprompt/)).
- **[Honeycomb](https://www.honeycomb.io/blog/hard-stuff-nobody-talks-about-llm)**'s Query Assistant parses the LLM output, "correct[s] it (if it's correctable)," validates it, and instruments parse vs. validation errors separately before running the query.
- *Prior art.* The [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/) lists Improper Output Handling as a risk and advises developers to "treat the model as any other user, adopting a zero-trust approach, and apply proper input validation on responses coming from the model." Its concern is security, such as an injection that reaches a database; this pattern's concern is whether code can use the reply at all.
- *Prior art.* Finding the expected structure and skipping the text around it is the LLM-output version of [island grammars](https://doi.org/10.1109/WCRE.2001.957806) (parse the fragments of interest, skip the rest) and other error-tolerant parsing long used to pull structure out of irregular input.
- *Libraries.* [Instructor](https://python.useinstructor.com/) (Pydantic validation with automatic retry) and LangChain's [`OutputFixingParser`](https://python.langchain.com/api_reference/langchain/output_parsers/langchain.output_parsers.fix.OutputFixingParser.html) package parts of this pattern for reuse.

## Related Patterns

[LLM-Checking-LLM](../llm-checking-llm/) is the other way to check an output: a second model judges what code cannot decide. The two combine, with the cheap check in code first. A failed check of either kind can trigger a retry, as in [Reject and Reprompt](../reject-and-reprompt/). [Build on Generators, Not Models](../build-on-generators-not-models/) matters here too: a backup generator on a different provider may not enforce the same JSON schema as the primary.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../per-user-consumption-budget/">← Per-User Consumption Budget</a><a class="nav-next" href="../llm-checking-llm/">LLM-Checking-LLM →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BTreat+LLM+Output+as+Untrusted+Input%5D+&labels=feedback%2Ctrusting-llm-output&body=%2A%2ARe%3A%2A%2A+Treat+LLM+Output+as+Untrusted+Input%0A%2A%2ASection%3A%2A%2A+Trusting+LLM+Output%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Ftreat-llm-output-as-untrusted-input%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
