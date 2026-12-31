---
layout: default
title: "Zeeguu"
permalink: /zeeguu/
---


[← Home](../)


Zeeguu is an open-source language-learning platform built around the idea that learners benefit most from engaging with [comprehensible](https://sdkrashen.com/content/books/principles_and_practice.pdf) and [authentic](https://doi.org/10.1017/S0261444807004144) content in their target language. Rather than relying on artificial textbook passages and exercises, Zeeguu helps learners find real articles (news, blog posts, and other web content) tailored to both their *level* and their *interests*. Then, based on the words they do not understand, it generates personalized vocabulary exercises and audio lessons.

The platform crawls news and blog feeds (1) and recommends articles in the learner's target language based on their proficiency level (2) and reading preferences, making it **easy to find material that is both engaging and appropriately challenging**. If a text is personally compelling but too difficult, Zeeguu simplifies it (3) to the learner's level using LLMs.

When learners encounter unfamiliar words or phrases in the article reader (4), they can tap to get instant contextual translations (5) from several providers without interrupting their reading. When a translation feels off or needs more nuance, the learner can ask an LLM to explain the word in context on demand (the "Explain" option described below).

The system logs every translation request to build a **detailed model of the learner's vocabulary knowledge** (6), tracking which words they know, which ones they struggle with, and how well they retain past vocabulary.

From this evolving learner model, Zeeguu **generates interactive vocabulary exercises (7) and audio lessons (8)** that focus on the words that matter most to each learner, rather than following a generic curriculum. Where possible, exercises reuse the sentence in which the learner first encountered the word, on the assumption that a compelling source text yields more engaging examples.

In essence, Zeeguu unifies reading, translation, learner modeling, and practice into a coherent pipeline, with the learner's own reading interests as the primary driver.

Zeeguu also supports teacher accounts: a teacher can assign texts to a class and follow each student's reading and exercises. Because a teacher's judgment is more authoritative than an individual learner's, their reports and corrections act as a higher-trust signal across the platform.

<figure class="img">
  <a href="/images/zeeguu-overview.svg"><img src="/images/zeeguu-overview.svg" alt="How Zeeguu connects reading, translation, learner modeling, and practice for learners and teachers. Markers (1) to (8) correspond to the pieces introduced below; components marked in orange involve an LLM."></a>
  <figcaption>How Zeeguu connects reading, translation, learner modeling, and practice for learners and teachers. Markers (1) to (8) correspond to the pieces introduced below; components marked in orange involve an LLM.</figcaption>
</figure>

## The Pieces

A handful of Zeeguu-specific concepts recur across the patterns. They are collected here once, following the markers (1) to (8) in the figure above, so a pattern can point back to a single definition rather than re-explaining them.

### Crawling

Zeeguu builds its article recommendations by crawling news sites and blogs several times a day. This steady feed of freshly crawled articles is where most ahead-of-time LLM work happens (difficulty assessment and simplification), off any learner's critical path. Learners can also import their own content on demand, sending any web page to Zeeguu through a browser extension on desktop or the system share sheet on mobile.

### CEFR Language Levels {#cefr-levels}

A learner's proficiency, like the difficulty of an article, is measured on the six-level CEFR scale (Common European Framework of Reference), from A1 (beginner) to C2 (mastery). Zeeguu uses this scale in two directions: to estimate how hard an article is, and to simplify an article down to a learner's level.

### Article Simplification

When an article is compelling but too hard, Zeeguu rewrites it with an LLM to easier CEFR levels, producing one simplified version per level below the original. Simplification runs both on demand, when a learner opens an unsimplified article, and ahead of time, over crawled articles likely to appeal to learners.

### Multi-Word Expressions

A multi-word expression is a group of words whose meaning is not the sum of its parts, for example *break the ice*. Zeeguu's article reader detects and highlights them so a learner can translate the phrase as a unit rather than word by word. Detection runs on a dependency parse ([Stanza](https://arxiv.org/abs/2003.07082), an open-source NLP parser). An LLM is called for one narrower case: translating an expression whose parts are separated in the sentence.

<figure class="img" style="max-width:35%">
  <a href="/images/multi-word-expressions.png"><img src="/images/multi-word-expressions.png" alt="Zeeguu&#x27;s reader marks two multi-word expressions whose parts are separated in the sentence: können … ausprobieren (can try out) and bietet … an (offers). Both parts of an expression share one color and one translation. Stanza finds the expressions; an LLM translates them."></a>
  <figcaption>Zeeguu&#x27;s reader marks two multi-word expressions whose parts are separated in the sentence: können … ausprobieren (can try out) and bietet … an (offers). Both parts of an expression share one color and one translation. Stanza finds the expressions; an LLM translates them.</figcaption>
</figure>

### Translation

While reading, a learner gets an instant contextual translation from multiple parallel APIs. The winning result appears above the word, and any disagreement across providers is flagged. Opening the menu shows alternatives alongside an "Explain" option that escalates to an LLM to clarify how the word functions in that sentence, an extra, costlier step reserved for when the gloss alone is not convincing.

### Meanings and the Learner Model {#the-learner-model}

Although we colloquially say that learners study words, what they actually learn are *meanings*: the same written word can carry several different translations depending on context. Zeeguu distinguishes the two by defining a *meaning* as a word paired with one particular translation of it. Each meaning is linked to the original context in which it was seen, and can also be associated with other example sentences that use the same translation. Every translation a learner requests is logged as a meaning, building a model of which meanings they know and which they struggle with. Meanings are classified by frequency, CEFR level, and phrase type (single word, collocation, idiom, or expression), and drive which exercises and lessons the learner sees.

### Vocabulary Exercises

Exercises are built from the words a learner has looked up. Where possible, they reuse example sentences from the learner's own reading; otherwise, an LLM generates and validates replacement sentences. Original sentences are not always usable: some are too long, and others cannot stand alone (for example, "That changed everything," whose pronoun refers back to an earlier paragraph).

### Audio Lessons

Zeeguu generates personalized audio lessons: an LLM writes short scripts (either one-word segments built around the words a learner is studying or dialogues on a chosen topic), and text-to-speech synthesizes the audio. Both steps are slow and costly, so lessons are precomputed for recently active learners. Once a learner chooses a topic (such as European history) or a situation (such as talking to an elderly neighbor on the stairway), Zeeguu generates a new lesson each day as long as the learner finished the previous one.

## Reach

As of 2026, Zeeguu serves over 300 monthly active users across 11 languages (Danish, Dutch, English, French, German, Greek, Italian, Portuguese, Romanian, Spanish, and Swedish), with peaks exceeding 400 during the academic year.[^1] It is publicly available to try: the web app is at [zeeguu.org](https://zeeguu.org) with the invite code `zeeguu-beta`, and the mobile apps can be downloaded from the iOS and Android app stores.

[^1]: Monthly active users are defined as users with any learning activity (exercises, reading, browsing, audio lessons, or translations) in a given month. Live statistics are available at: https://api.zeeguu.org/stats/monthly_active_users



---
[← Home](../)

[💬 Open an issue about this case study](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BZeeguu%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+Zeeguu%0A%2A%2ASection%3A%2A%2A+Case+Studies%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fzeeguu%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
