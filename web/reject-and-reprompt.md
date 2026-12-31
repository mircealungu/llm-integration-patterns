---
layout: default
title: "Reject and Reprompt"
permalink: /reject-and-reprompt/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../trusting-llm-output/">Trusting LLM Output</a>
</nav>


*Regenerate a rejected output instead of repairing it, and tell the model what was wrong. Record a refusal instead of retrying it.*

## Context

A downstream check inspects each LLM output: either deterministic code ([Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/)) or a second model ([LLM-Checking-LLM](../llm-checking-llm/)). Code can fix some of the defects the check finds. The check rejects the rest, and the only way to a correct result is to generate the output again.

## Problem

How can a second attempt do better than the output the check rejected, and when should the system not try again at all?

## Problem in Zeeguu

Zeeguu generates [audio lessons](../zeeguu/#audio-lessons): dialogues in the language being learned, with a teacher who explains in the learner's own language. The model writes each lesson as a script that labels every line with its voice, and text-to-speech reads it out. An excerpt from a lesson that teaches *sobre* (*about*):

```text
Teacher: In the following conversation, you will hear the word: [0.2 seconds]
TeacherL2: sobre [0.5 seconds]
Teacher: With the meaning [0.2 seconds]
Teacher: about. [1 seconds]

Man: ¿Qué piensas sobre este libro? [1 seconds]
Woman: Es muy bueno. Es un libro sobre animales. [1 seconds]
Man: ¿Sobre animales? Me gusta ese tema. [1 seconds]

Teacher: How would you say, what do you think about this book? [5 seconds]
Man: ¿Qué piensas sobre este libro? [3 seconds]
```

`TeacherL2` is the teacher speaking the language being learned, and the brackets are pauses. The prompt leaves the model room to write natural dialogue. It names the language, but cannot enforce it. In August 2026 a learner's daily lesson arrived with the whole script, dialogue included, in English instead of the language being learned. Nothing had checked it, and no code could have turned it into the right language.

That same month, five other lessons went wrong differently: the model did not write a dialogue at all.

## Forces

- **Every retry costs another call.** Each new attempt adds a generation and its latency, and an output that keeps failing can use up many calls. *(pushes toward giving up after the first rejection)*
- **Repeating the same prompt often repeats the same error.** Asking again with an unchanged prompt draws from the same distribution as the first attempt, so the second output is about as likely to fail. *(pushes toward supplying new context before retrying)*
- **Most single-constraint failures are recoverable.** When an output misses one constraint, the model is still capable of producing a valid result on another try. *(pushes toward retrying)*
- **Some rejected replies are valid refusals.** When the input itself is wrong or inappropriate, the model may decline rather than drift, and retrying pushes against a valid objection. *(pushes toward stopping on refusal)*

## Solution

Check each output after the LLM returns it. When the check rejects an output, regenerate it with a prompt that also says what was wrong, so the model knows what to avoid. The check can be a cheap deterministic rule or another LLM; the retry loop works the same either way.

Bound the number of attempts. If all attempts fail, log the failure and skip the item when the application can do without it, or surface the error otherwise.

A refusal is different. It is a reply that is not a valid output at all: the model declines or objects to the request, such as by pointing out a bad input. Because a refusal arrives as text, the check must distinguish it from a flawed output (for example, by requiring structural markers that a refusal lacks). Do not retry a refusal, even with an added note: the model will decline again, and it may be right to do so. Record the refusal alongside the version of the prompt that triggered it ([Track Output Provenance](../track-output-provenance/)), so the system skips that input until the prompt changes and maintainers can read why the model declined (illustrated below).

<figure class="img">
  <a href="/images/reject-and-reprompt-diagram.svg"><img src="/images/reject-and-reprompt-diagram.svg" alt="A check sits downstream of the LLM. The system does not repair a rejected output. It adds what was wrong to the prompt and generates again. After a bounded number of tries the system gives up. If the model refused, the system records it and skips that input until the prompt changes."></a>
  <figcaption>A check sits downstream of the LLM. The system does not repair a rejected output. It adds what was wrong to the prompt and generates again. After a bounded number of tries the system gives up. If the model refused, the system records it and skips that input until the prompt changes.</figcaption>
</figure>

## Solution in Zeeguu

A language detector checks every generated audio lesson script. When it finds lines in the wrong language, the system appends a note to the prompt and generates the script again: *"Your previous attempt used the wrong language: [the lines in the wrong language]. Write it again. The Man, Woman and TeacherL2 lines MUST be in Spanish. The Teacher lines MUST be in English."* After three attempts the lesson fails for that night. Lessons are generated by a nightly job ([Anticipatory Precomputation](../anticipatory-precomputation/)), so a failed lesson is tried again on the next run.

For single-word lessons, once the language check passes, a second loop asks an LLM whether the script teaches its target word correctly. If not, the system appends the checker's findings to the prompt and regenerates the script.[^rr-loops]

A refusal can arrive looking like output. Audio lesson scripts are free text, so a refusal is still valid text. The five lessons held a one-line refusal or a correction of the request instead of a dialogue. Text-to-speech had no dialogue lines to voice, so the lessons were silent. The check now requires lines in the target-language voices (`Man`, `Woman`, or `TeacherL2`), not only `Teacher` lines. A reply without them is not a script. A dialogue in the wrong language still goes to the language loop.

In all five replies the model was right. Twice it pointed out that Zeeguu had supplied a wrong translation (*amenaza* means *threat*, not *hot*). Three times it rightly declined inappropriate words. Now a reply that is not a script ends the attempt. The system records it with the prompt version and generates no lesson for that word until the prompt changes or someone fixes the translation.[^rr-notascript]

The same wrong-language retry loop also wraps [article simplification](../zeeguu/#article-simplification) and CEFR difficulty assessment: a shared helper (`generate_in_language`) checks each generated field's language and retries once with a note naming the mismatched fields before raising an exception.[^rr-lang]

[^rr-loops]: `generate_script_in_languages` and `generate_lesson_script` in `zeeguu/core/audio_lessons/script_generator.py` in the `zeeguu/api` repository.
[^rr-notascript]: `NotAScript` and `_is_a_script` in [`zeeguu/core/audio_lessons/script_generator.py`](https://github.com/zeeguu/api/blob/c853d767/zeeguu/core/audio_lessons/script_generator.py), added in commit `8f8743f`, and `AudioLessonRefusal`, in the `zeeguu/api` repository.
[^rr-lang]: `generate_in_language` in `zeeguu/core/language/generate_in_language.py`, called by `simplification_service.py`, `simplification_and_classification.py`, and `article_translation_service.py`, in the `zeeguu/api` repository.

## Consequences

### Benefits

- **The second attempt knows what went wrong.** Naming the failure usually works better than repeating the original instruction. The rest of the system only ever sees outputs that passed the check.

### Liabilities

- **The loop hides how often the model fails.** Retries that succeed look like normal successes, so a model or prompt change that raises first-attempt failures shows up only as extra calls and added latency (which is why attempts must be bounded). Track first-attempt rejection rates per task, not only final failures.
- **Refusals must be told apart from bad outputs.** A loop that retries a refusal pushes the model to produce what it declined to produce.

## War Story: The Retry That Argued With a Refusal

The first fix for the silent lessons was a retry. When a reply came back as prose instead of a dialogue, the system appended a note to the prompt and asked again: "*Do not explain, apologize, or comment on the request. Reply with the script only.*" The note treated a refusal as a formatting slip and tried to force the model past it. One of the words was related to child abuse, and the retry pressed the model to write the lesson it had declined. The model refused again, and it was right to. The current system respects the refusal and records it, so that the maintainers can see why the model declined.

## Known Uses

- **[G-Research](https://www.gresearch.com/news/building-a-code-review-tool-the-llm-patterns-that-actually-work/)**'s code-review tool sends structurally invalid output back to the model for one repair pass before discarding it.
- **[Self-Refine](https://arxiv.org/abs/2303.17651)** (Madaan et al., NeurIPS 2023) feeds structured critique from a separate verification prompt back into a refinement loop.
- *Libraries.* **[Instructor](https://python.useinstructor.com/)** packages this loop with a Pydantic schema validator, feeding validation errors back into the prompt on retry.

## Related Patterns

This pattern does not define the check itself; it only defines what to do when a check fails. The check can be deterministic code ([Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/), which also fixes known formatting slips without a second call) or a second model ([LLM-Checking-LLM](../llm-checking-llm/), for judgment calls that code cannot make). Both name this loop as one way to act on a failed check.

[LLM Content Validation Tracking](../llm-content-validation-tracking/) records the checks run on stored content. The refusal record does a different job: it keeps the system from attempting the work again. It matters most under [Anticipatory Precomputation](../anticipatory-precomputation/), where a scheduled job would otherwise rediscover the same refusal on every run.



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../targeted-user-feedback/">← Targeted User Feedback</a><a class="nav-next" href="../build-on-generators-not-models/">Build on Generators, Not Models →</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BReject+and+Reprompt%5D+&labels=feedback%2Ctrusting-llm-output&body=%2A%2ARe%3A%2A%2A+Reject+and+Reprompt%0A%2A%2ASection%3A%2A%2A+Trusting+LLM+Output%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Freject-and-reprompt%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
