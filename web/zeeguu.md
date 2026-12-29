---
layout: default
title: "Zeeguu"
permalink: /zeeguu/
---


[← Home](../)


Zeeguu is an open-source language learning platform built around the idea that learners benefit most from engaging with [comprehensible](https://sdkrashen.com/content/books/principles_and_practice.pdf) and [authentic](https://doi.org/10.1017/S0261444807004144) content in their target language. Rather than relying on artificial textbook texts and exercises, Zeeguu helps users find real articles (news, blog posts, and other web content) tailored to both their *level* and their *interests*. Then, based on the words they do not understand, it generates personalized vocabulary exercises and audio lessons. 

The platform recommends articles in the learner's target language based on their proficiency and reading preferences, making it **easy to find material that is both engaging and appropriately challenging**. If a text is personally compelling but too difficult, Zeeguu simplifies it to the learner's level using LLMs. 

When users encounter unfamiliar words or phrases while reading, they can get contextual translations on the fly from several translation providers, so the reading experience remains fluid and uninterrupted. When a translation feels off or needs more nuance, the reader can ask an LLM to explain the word in context on demand (the "Explain" option described below). 

Every translation a user requests is logged by the system, which over time builds a **detailed model of the learner's vocabulary knowledge**, tracking which words they know, which ones they struggle with, and how well they have retained previously encountered vocabulary.

Based on this evolving learner model, Zeeguu **generates interactive vocabulary exercises and audio lessons** that focus on the words that matter most for each individual learner, rather than following a generic curriculum. The exercises use the context in which the word was originally encountered, based on the assumption that if the original text was compelling to the learner, examples drawn from it will be too. 

In essence, Zeeguu unifies reading, translation, learner modeling, and practice into a coherent pipeline, with the learner's own reading interests as the primary driver.

Zeeguu also supports teacher accounts: a teacher can assign texts to a class and follow each student's reading and exercises. Because a teacher's judgment is more authoritative than an individual learner's, their reports and corrections act as a higher-trust signal across the platform. 

## The Pieces

A handful of Zeeguu-specific concepts recur across the patterns. They are collected here once, so a pattern can point back to a single definition rather than re-explaining them.

### CEFR Levels

The Common European Framework of Reference grades language proficiency on an ordered six-level scale, from A1 (beginner) to C2 (mastery). Zeeguu uses it in two directions: to estimate how hard an article is, and to simplify an article down to the level of a given learner.

### Article Simplification

When an article is compelling but too hard, Zeeguu rewrites it with an LLM to easier CEFR levels, producing one simplified version per level below the original. It runs both on demand, when a reader opens an article that has not been simplified yet, and ahead of time, over the crawled feed for some articles deemed likely to appeal to readers.

### Crawling

Zeeguu builds its article recommendations by crawling news sites and blogs multiple times per day; this steady feed of freshly crawled articles is where most ahead-of-time LLM work happens (CEFR assessment, simplification), off any reader's critical path. On demand, readers push their own content in: a browser extension sends any article to Zeeguu for study, and on mobile the system share sheet sends any web page to be made interactive and studied within the application.

### Multi-Word Expressions

A multi-word expression is a group of words whose meaning is not the sum of its parts, for example *break the ice*. Zeeguu detects them so a learner can translate the phrase as a unit rather than word by word. Detection runs on a dependency parse ([Stanza](https://arxiv.org/abs/2003.07082), an open-source NLP parser). An LLM is called for one narrower case: translating an expression whose parts are separated in the sentence.

<figure class="img" style="max-width:35%">
  <a href="/images/multi-word-expressions.png"><img src="/images/multi-word-expressions.png" alt="Zeeguu&#x27;s reader marks two multi-word expressions whose parts are apart in the sentence: können … ausprobieren (can try out) and bietet … an (offers). Both parts of an expression share one color and one translation. Stanza finds the expressions; an LLM translates them."></a>
  <figcaption>Zeeguu&#x27;s reader marks two multi-word expressions whose parts are apart in the sentence: können … ausprobieren (can try out) and bietet … an (offers). Both parts of an expression share one color and one translation. Stanza finds the expressions; an LLM translates them.</figcaption>
</figure>

### Meanings and the Learner Model {#the-learner-model}

A *meaning* is a word paired with one particular translation of it. A meaning is linked to the original context in which it was seen, but can also be associated with other example sentences in which the word carries that same translation. Every translation a learner requests is logged as a meaning, building a model of which meanings they know and which they struggle with, since one word can have several meanings. Meanings are classified (by frequency, CEFR level, and phrase type: single word, collocation, idiom, or expression) and drive which exercises and lessons the learner sees. Vocabulary training trains *meanings*, not words. 

### Translation

While reading, a learner gets an instant contextual translation that is generated with the help of multiple parallel translation APIs. The winning translation is inserted above the word (and if the providers disagree, the disagreement is flagged). Opening the translation menu offers alternative translations along with an "Explain" option that escalates to an LLM to explain what the word means in that sentence. This is one extra, more expensive step, offered on demand when the translation alone is not convincing. 

### Audio Lessons

Zeeguu generates personalized audio lessons: an LLM writes short scripts (either one-word segments built around the words a learner is studying or dialogues on a chosen topic), and text-to-speech synthesizes the audio. Both steps are slow and costly, so lessons are precomputed for recently active learners. Once a learner chooses a topic (such as European history) or a situation (such as talking to an elderly neighbor on the stairway), a new lesson is generated each day, conditional on the learner having listened to the previous day's lesson. 

### Vocabulary Exercises

Exercises are built from the words a learner has looked up. They use example sentences drawn from the learner's own reading where possible, and LLM-generated, then LLM-validated, sentences otherwise. Original context is used only where possible, because not all contexts in which a learner encountered a word suit an exercise: some are too long, and others do not make sense outside their original context (such as a sentence like "That changed everything" whose pronoun refers back to an earlier paragraph).

## Reach

Zeeguu currently serves over 300 monthly active users across 11 languages (Danish, Dutch, English, French, German, Greek, Italian, Portuguese, Romanian, Spanish, and Swedish), with peaks exceeding 400 during the academic year.[^1] It is publicly available to try: the web app is at [zeeguu.org](https://zeeguu.org) with the invite code `zeeguu-beta`, and the mobile apps can be downloaded from the iOS and Android app stores.

[^1]: Monthly active users are defined as users with any learning activity (exercises, reading, browsing, audio lessons, or translations) in a given month. Live statistics are available at: https://api.zeeguu.org/stats/monthly_active_users



---
[← Home](../)

[💬 Open an issue about this case study](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BZeeguu%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+Zeeguu%0A%2A%2ASection%3A%2A%2A+Case+Studies%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fzeeguu%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
