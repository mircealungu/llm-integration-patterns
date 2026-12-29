---
layout: default
title: "Methodology"
permalink: /methodology/
---


[← All patterns](../#the-patterns)


The patterns were mined from one production system, which supplies all the running examples, and then checked against other systems and the literature. This section states how they were found, so that a reader can judge what the evidence supports.

**The corpus.** Zeeguu (Section 3) has been in continuous operation since 2017 and currently serves several hundred monthly active users across eleven languages. Between January 2025 and December 2026 we added LLM-backed functionality across roughly a dozen of its features. The patterns below draw on eleven: article simplification, CEFR difficulty assessment and summarization, grammatical correction of simplified text, separated multi-word expression translation, on-demand translation explanation and disagreement resolution, translation validation, meaning-frequency and idiom tagging, audio-lesson scripting, audio-lesson script validation, exercise sentence generation, and exercise sentence validation. Those features, and the code and commit history behind them, are the raw material.

**Where the patterns came from.** We did not set out to mine patterns. The design decisions came first, made under ordinary delivery pressure as each feature was built. Only after a year and a half of this did we ask which of those decisions had been reusable: which solutions we had reached for more than once, and which we would reach for again in a different system. The patterns presented here are our answer to that question, and the conditions below are what we then required of each.

**What earned a place here.** Each pattern had to meet two criteria. Inside Zeeguu, a solution had to appear in at least two features that reached it independently, rather than one copying the other; those instances are named with each pattern, and the source is public, so a reader can check them. Outside Zeeguu, we looked for the same solution in another system, a practitioner report, or published work, and each pattern states the closest evidence we found and how close it is. Applying those criteria narrowed the catalog: several solutions we originally planned to include did not make the cut.

**The evidence base for known uses.** While several underlying techniques appear in peer-reviewed papers, accounts of production deployments come from grey literature: engineering blog posts, provider documentation, and open-source tools. This is deliberate, and at this point unavoidable. The practice is roughly three years old and largely industrial, and the formal literature has not caught up on application-level integration (Section 8). [Garousi et al. (2019)](https://doi.org/10.1016/j.infsof.2018.09.006) argue for admitting grey literature in software engineering on exactly these counts: the topic is sparse in formal literature, practitioners hold the knowledge, and the field moves faster than the publication cycle. Each known use cites its source directly so a reader can weigh whether it comes from formal literature, tooling, or a practitioner report.

**What this is not.** This paper is neither a systematic literature review nor a controlled study. It reflects one team's experience building one system in one domain. The claim we make is that the pressures a pattern resolves come from the LLM's own cost, latency and unreliability, and from what a live application owes its users, neither of which is specific to language learning. Whether the patterns hold elsewhere is an empirical question, and Section 9 returns to it.



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this section](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BMethodology%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+Methodology%0A%2A%2ASection%3A%2A%2A+Methodology%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fmethodology%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
