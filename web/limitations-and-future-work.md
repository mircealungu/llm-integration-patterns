---
layout: default
title: "Limitations and Future Work"
permalink: /limitations-and-future-work/
---


[← All patterns](../#the-patterns)


The patterns in this catalog have been extracted from a single production system, Zeeguu, in the language-learning domain. We have argued throughout that these forces arise from the LLM's own properties (per-token cost, multi-second latency, non-determinism, imprecision, a rapidly shifting provider landscape, and general-purpose capability) meeting the demands of a live application, neither of which is specific to language learning, and that the patterns should therefore generalize to other interactive applications that surface LLM-generated text to end users. Whether this is borne out in practice is an empirical question we cannot fully answer from a single case study. The most direct way to validate or refute the catalog is to gather complementary examples (and counter-examples) from practitioners working in other domains. A PLoP writers' workshop is one venue for exactly this kind of community refinement; mining open-source repositories for additional instances of these patterns (and patterns we missed) is a natural follow-up.

A further threat is to the premise rather than to the patterns. We expect LLMs to sit behind existing features more and more often, but general AI assistants could instead become the primary interface users turn to for everything, reducing applications to tools those assistants call. On that reading, this paper describes a transitional form; we do not expect that shift soon, and even if it arrives, many of these same patterns would still apply inside the assistant's own orchestration layer.

Another limitation is that the catalog reports patterns we have found useful but does not yet quantify their impact systematically. Cost and latency improvements are reported informally for some patterns; a more rigorous deployment-level evaluation (measuring, for example, how much of Zeeguu's LLM bill is attributable to which patterns, or how much user-perceived latency anticipatory precomputation removes) is future work.

A further direction is to treat the catalog as the seed of a *pattern language* rather than a flat list. The patterns are not independent: they compose ([Anticipatory Precomputation](../anticipatory-precomputation/) feeds [Prompt Amortization](../prompt-amortization/); [Track Output Provenance](../track-output-provenance/) records how an artifact was made and [LLM Content Validation Tracking](../llm-content-validation-tracking/) whether it has since been confirmed) and they evolve over a system's lifetime (an LLM may begin as a [Rent, Then Build](../rent-then-build/) stand-in, hand off to a specialized tool, and remain as the [Escalate to the LLM](../escalate-to-the-llm/) fallback). Documenting these interactions, sequences, and tensions, so a designer can navigate from one pattern to the next, is a contribution beyond the individual patterns.

These choices are not made once. A system's pattern mix is actively revised as it scales and the provider landscape shifts: Zeeguu began by simplifying an article to several levels in a single call, split that into per-level calls after evaluation, and later added an evaluated backup generator with a separate prompt. A longitudinal account of how and why a system's chosen patterns change over time would deepen the lifecycle dimension that this single-snapshot catalog can only sketch.

Finally, we expect the catalog to be incomplete[^catalog]: further patterns will likely surface only through engagement with practitioners working at different scales, in different domains, and with different LLM providers.

[^catalog]: The patterns in this paper are a selection from a larger, evolving catalog maintained online at https://mircealungu.github.io/llm-integration-patterns/


Some proto-patterns already in progress are collected under *Candidate Patterns*.



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this section](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BLimitations+and+Future+Work%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+Limitations+and+Future+Work%0A%2A%2ASection%3A%2A%2A+Limitations+and+Future+Work%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Flimitations-and-future-work%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
