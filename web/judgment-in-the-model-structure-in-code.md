---
layout: default
title: "Judgment in the Model, Structure in Code"
permalink: /judgment-in-the-model-structure-in-code/
---


<nav class="pattern-nav">
  <a href="../#the-patterns">← All patterns</a> <span class="crumb-sep">‹</span> <a href="../candidate/">Candidate</a>
</nav>


<!-- Alternative name: Reclaim Determinism. -->

*Let the model write only what needs judgment, as a short marked-up skeleton, and let code expand the structure around it.*

## Context

An LLM task produces an artifact that mixes two kinds of content. Some of it needs judgment: natural dialogue, an explanation, a choice of what to say. The rest is structure: repetitions, timing, ordering, selection of items from stored data, a target length, a fixed format. The task was first built with one prompt that asks for everything, and it works well enough to ship. Running it shows which parts are which.

## Problem

Which parts of an LLM task should stay with the model, and how can the rest be taken back without losing what the model does well?

## Problem in Zeeguu

Zeeguu's [audio lessons](../zeeguu/#audio-lessons) for absolute beginners (level A0) teach a few words a day in a dialogue, Pimsleur style. Until November 2026 the model wrote the whole script: each new word said slowly, then twice at normal speed, each answer twice, a pause after every line, and a rehearsal of earlier lessons to fill the length the learner chose.

The model followed those numbers only roughly. Asked for at least 218 lines (20 minutes), it wrote 136 and 148 for two learners; asked for 30 minutes, it wrote 24, using 12,700 characters of output.[^eval] Learner feedback ("too fast", "too much repetition") changed the numbers in the prompt, so whether a lesson actually got slower depended on how closely the model obeyed them. The model also chose which earlier dialogues to rehearse, so the spacing of reviews was whatever it happened to pick.

## Forces

- **One prompt is the fastest way to a working feature.** Asking the model for the whole artifact needs no design of what to split off (pushes toward leaving everything in the prompt).
- **The model follows numbers loosely.** Counts, durations and lengths in a prompt come back approximately, and the error grows with the size of the artifact (pushes toward not asking the model for them).
- **Structure costs output.** Every repetition the model writes is paid for in tokens and time, and makes long outputs slower and more likely to be cut off (pushes toward writing less).
- **Some structure depends on data the model should not see.** Which earlier lesson is due for review depends on stored history and a schedule; putting that history in the prompt costs tokens and still leaves the choice to the model (pushes toward deciding it elsewhere).
- **A format the model must follow can break.** Every marker the model writes is a place where it can write the wrong one, and code that guesses what it meant grows with every new mistake (pushes toward a format small enough to check strictly).

## Solution

Split the task by kind of work. The model writes only the parts that need judgment, once each, marked up with a small fixed set of tags that say what each part is. Code expands the skeleton: it adds repetitions, timing and format, selects and places material from stored data, and reaches the target length. A skeleton that breaks the format is refused, and the model is asked again with the reason ([Reject and Reprompt](../reject-and-reprompt/)); code does not try to guess what a wrong tag meant.

Store both forms: the skeleton the model wrote, and the expansion that is used. The skeleton shows what the model did apart from what the code did, and the artifact can be expanded again, without the model, when the expansion rules change.

## Solution in Zeeguu

The lesson prompt now asks for each line once, marked with one of a few tags, and the speakers as roles, `Learner:` and `Other:`.[^v5] An excerpt of a Bulgarian lesson from production, as stored (code has already given each role its voice, from the learner's stored gender):[^prod]

```text
Teacher: Now the word for yes.
Man: Да [drill]
Teacher: How do you say yes?
Man: Да [answer]

Teacher: The neighbor asks if you are the new neighbor. Say yes, and say that you are Ivan.
Woman: Вие ли сте новият съсед?
Man: Да, аз съм Иван. [answer]
```

`[drill]` marks a new word, `[answer]` the learner's answer (the line before it is the prompt, the only line followed by time to answer), `[understand]` a line the learner only has to understand, and `[dialogue]` and `[review]`, each on a line of its own, where the whole dialogue and the review are placed. Words of the learned language inside the Teacher's English are in «chevrons», so code can switch them to the learned language's voice. Code expands all of it with the learner's own settings: a new word once slowly and then at normal speed, the answer twice, pauses from the learner's pace, and a time to answer that grows with the answer (pace × (2 s + 1.2 s per word), between 2 and 12 s).[^script] A pause the model writes anyway is dropped, and so is text that is no one's line; an unknown tag, a line without a speaker, or a «chevron» span with a word the learner has not met in this lesson or earlier ones is refused and the lesson rewritten.

The review of earlier lessons left the prompt altogether. Each `[answer]` is stored as a challenge: the prompt (a Teacher question, or a Teacher setup and the other person's line) and the answer. When the next lesson is written, code picks the challenges most overdue (due a day after their lesson was heard, the interval doubling with each review the learner heard), in the voice the learner now has, adds them until the lesson reaches the learner's length, and places them where the model wrote `[review]`.[^review] The model never sees earlier lessons. Lessons written before challenges existed were turned into challenges once, by a script: each learner line that answers the other person became one. On 25 Nov 2026, 79 earlier lessons gave 175 challenges.

In an evaluation on two learners' real histories, the model wrote 2,700 to 4,900 characters per lesson instead of up to 12,700. With whole earlier dialogues as review material, a learner with 14 earlier lessons asked for 10, 20 and 25 minutes got 10.3, 20.6 and 22.9. With challenges alone, before the old lessons were converted, the same learner got 10.2 minutes at 10 but only 15.2 and 14.4 at 20 and 25: the review ran out of material.[^eval] Lengths with the converted challenges are still to be measured.

## Consequences

- **The structure is exact.** Pauses and repetitions are what the settings say, so feedback changes the next lesson as intended.
- **Output shrinks.** The model writes each line once, which cuts cost and time and leaves room under the output limit.
- **Decisions that depend on data move to where the data is.** Review spacing reads stored history in code; the prompt no longer carries it.
- **The skeleton is a format to maintain.** Its tags are a small language: the prompt, the expander and the parser have to agree on it, and a new tag touches all three.
- **Stored data has to be converted.** Output the model wrote before the split has no tags. Either code keeps a second path for it, or it is converted once. Zeeguu first reviewed old lessons as whole dialogues next to the new challenges, which put an `if` on every path; converting them removed the path.
- **The model learns the format from the prompt, and copies its wording.** In the evaluation the model invented tags from the prompt's own phrasing ("[plain]", "[no marker]"), and misplaced a tag the prompt described in three different ways until it was removed.
- **What the model is told still matters.** Moving structure to code does not remove the prompt from review: a placeholder left in the format example (a literal `<other>` for the second speaker) would have been copied into lessons.

## War Story

The first version of the expander accepted the model's mistakes and repaired them: an `[ask]` tag on the learner's answer was dropped, an `[ask]` on a line of its own was attached to the question before it. Each repair was written after an evaluation run showed the mistake. The prompt was then changed so it no longer asked for `[ask]` at all; the model stopped writing it, and the three repairs fixed a habit the prompt no longer triggered. A code review asked what the repairs were for, and they were replaced by one rule: an unknown tag is refused and the lesson rewritten.

## Known Uses

To find. Candidates to check before citing: systems that ask the model for a structured plan or slots and render the final artifact with templates; agent frameworks where code runs the loop and the model fills in single steps; coding agents where a natural-language *skill* (prompt instructions) starts by doing a whole workflow, and repeatable steps are gradually extracted into deterministic *scripts* that the skill invokes.

## Related Patterns

- [Deterministic Postprocessing](../deterministic-postprocessing/) is the narrow case: a defect fixed in code after the fact. This pattern moves responsibilities to code by design, before the defect appears.
- [Reject and Reprompt](../reject-and-reprompt/) handles a skeleton that breaks the format.
- [Rent, Then Build](../rent-then-build/) (once "LLM as Wizard of Oz") is the lifecycle view: the one-prompt version is the wizard, and running it shows which levers are structure. Here the wizard is replaced one lever at a time, and keeps the parts that need judgment.
- [Track Output Provenance](../track-output-provenance/) applies to both stored forms: the skeleton names the prompt version that wrote it.

## Notes

- Came out of a code review of Zeeguu's A0 lessons (api#977, api#978, November 2026), where the question was whether this "pulls power away from the LLM back into the deterministic realm".
- The skeleton example above is from production (api#978 deployed 25 Nov 2026).

[^eval]: zeeguu-experiments, `audio-lessons/2026-11-20-a0-length-rehearsal` (rounds 1 to 5). Characters per lesson and estimated minutes (voice lines times 5.5 seconds) are from that evaluation, n=1 per cell.
[^v5]: `zeeguu/core/audio_lessons/prompts/a0_dialogue_lesson--pimsleur_style_situation-v5.txt` (api#988; v4 in api#978).
[^prod]: `audio_lesson_dialogue.marked_script`, lesson 595 (Bulgarian, 25 Nov 2026).
[^script]: `zeeguu/core/audio_lessons/lesson_script/` (`expand.py`, `time_to_answer.py`, `roles.py`), api#978.
[^review]: `zeeguu/core/audio_lessons/lesson_review.py` and `lesson_script/challenges.py`; challenges stored in `audio_challenge`, reviews in `audio_lesson_review`; old lessons converted by `tools/backfill_a0_challenges.py` (api#978).



---
<div class="pattern-footer-nav"><a class="nav-prev" href="../regression-set-per-llm-task/">← Regression Set per LLM Task</a></div>

[💬 Open an issue about this pattern](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BJudgment+in+the+Model%2C+Structure+in+Code%5D+&labels=feedback%2Ccandidate&body=%2A%2ARe%3A%2A%2A+Judgment+in+the+Model%2C+Structure+in+Code%0A%2A%2ASection%3A%2A%2A+Candidate+Patterns%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fjudgment-in-the-model-structure-in-code%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
