---
layout: default
title: "Methodology"
permalink: /methodology/
---


[← All patterns](../#the-patterns)


The patterns were mined from one production system, which supplies all the running examples, and then checked against other systems and the literature. This section states how they were found, so that a reader can judge what the evidence supports.

**The corpus.** Zeeguu (Section 3) has been in continuous operation since 2017 and serves several hundred monthly active users across eleven languages. Between January 2025 and December 2026 we added LLM-backed functionality across roughly a dozen of its features. The patterns below draw on eleven of them across four areas of the platform (detailed in Section 3): article processing (difficulty assessment and summarization, simplification, and grammatical correction of simplified text), reading assistance (translating separated multi-word expressions, explaining translations on demand and resolving provider disagreements, validating translations, and tagging idioms and meaning frequency), audio lessons (script generation and validation), and vocabulary exercises (example-sentence generation and validation). Those features, and the code and commit history behind them, are the raw material.

**Where the patterns came from.** We did not set out to mine patterns. The design decisions came first, made under ordinary delivery pressure as each feature was built. Only after a year and a half of this did we ask which of those decisions had been reusable: which solutions we had reached for more than once, and which we would reach for again in a different system. As the commit timeline below illustrates, the catalog emerged gradually over sixteen months of production work rather than being designed upfront; the conditions below are what we then required of each pattern.

<figure class="img">
  <a href="/images/pattern-timeline.svg"><img src="/images/pattern-timeline.svg" alt="First appearance of each of the ten patterns in the `zeeguu/api` commit history (July 2025 to October 2026), grouped by theme. Each dot marks a pattern&#x27;s first commit, illustrating that the catalog emerged gradually over sixteen months of production work rather than being designed upfront."></a>
  <figcaption>First appearance of each of the ten patterns in the `zeeguu/api` commit history (July 2025 to October 2026), grouped by theme. Each dot marks a pattern&#x27;s first commit, illustrating that the catalog emerged gradually over sixteen months of production work rather than being designed upfront.</figcaption>
</figure>

**What earned a place here.** Inclusion followed one strict internal rule and one external evidence check. Inside Zeeguu, a solution had to appear in at least two features that reached it independently rather than through copy-paste reuse; each pattern names those instances in the public codebase so a reader can verify them. Outside Zeeguu, we searched other production systems, practitioner reports, and published work for the same solution, and each pattern states the closest evidence we found (or notes openly when none was found). Enforcing the internal reuse rule and evidence check narrowed the catalog: several candidate solutions did not make the cut.

**The evidence base for known uses.** While several underlying techniques appear in peer-reviewed papers, accounts of production deployments come from grey literature: engineering blog posts, provider documentation, and open-source tools. Because the practice is roughly three years old and largely industrial, peer-reviewed research has not yet caught up on application-level integration (Section 9). [Garousi et al. (2019)](https://doi.org/10.1016/j.infsof.2018.09.006) argue for admitting grey literature in software engineering on exactly these counts: formal scholarship is sparse, practitioners hold the knowledge, and the field moves faster than the publication cycle. Each known use cites its source directly so a reader can distinguish academic studies from tooling documentation or practitioner reports.

**What this is not.** This paper is neither a systematic literature review nor a controlled study. It reflects one team's experience building one system in one domain. Our claim is that the pressures a pattern resolves come from two domain-independent sources: the LLM's own cost, latency, and unreliability, and what a live application owes its users. Whether these patterns hold elsewhere is an empirical question we return to in Section 10, and ultimately one for readers to judge against their own systems.



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this section](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BMethodology%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+Methodology%0A%2A%2ASection%3A%2A%2A+Methodology%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fmethodology%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
