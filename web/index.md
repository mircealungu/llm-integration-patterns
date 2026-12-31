---
layout: default
title: "Design Patterns for Integrating LLMs into User-Facing Applications"
description: "Lessons from a language-learning platform"
subtitle: "Lessons from a language-learning platform"
permalink: /
---


*Status: working draft, Jul 2026*
*See also: the [PDF version](/paper.pdf), a selection of these patterns submitted to PLoP 2026.*

### What is this?

A living catalog of the recurring patterns that come up when integrating LLMs into real, user-facing software, grounded in the Zeeguu language-learning platform and developed in the open as a working paper. Contributions are welcome: an **instance** (a note that a pattern also appears in another system) or a **case study** (a rich example from a new domain, which earns its own page alongside Zeeguu). Contributors receive named credit.



### The Idea

While there is growing literature on building products whose central function *is* the model, such as chatbots, agents, and retrieval-augmented generation (RAG) pipelines (often called *LLM-native*), and on using LLMs for code generation, there is surprisingly little guidance on the **software engineering challenges of integrating LLMs as components into existing interactive applications**, where users already have expectations of speed, consistency, and reliability.

We expect this style of integration to become the common case: interactive applications will increasingly adopt LLMs not as standalone chatbots, but as behind-the-scenes components that enhance existing features and make new ones possible. This paper presents a catalog of design patterns that capture recurring solutions to the engineering tensions such integrations raise.

Integrating an LLM is difficult because, as a software component, it combines six awkward traits. An LLM is:

- **expensive**: billed per token, including the fixed prompt sent with each call;   
- **slow**: responses take seconds, not the milliseconds an interactive interface expects;   
- **non-deterministic**: the same input can return a different answer;  
- **rapidly evolving**: models are released and retired on the vendor's schedule, every few months;  
- **imprecise**: they make mistakes, from a malformed response to a confident but wrong answer; and   
- **general-purpose**: they can attempt almost any task expressed in text. 

Most of these properties clash with what a live, user-facing system expects: users need answers that are fast and trustworthy, at a cost the application can carry, in a form the surrounding code can use. Competing pressures of this kind are what the pattern literature calls **forces**, and every pattern in this paper is an account of which forces it resolves and at what cost.

Since early 2025, we have been integrating LLMs into [Zeeguu](https://zeeguu.org), an open-source platform that helps people learn foreign languages by reading authentic online articles rather than textbook exercises. Through this work, we identified ten design patterns for LLM integration, most corroborated by documented use in other systems. Because the underlying pressures come from the LLM itself and from the ordinary demands of a live application rather than from language learning, both those pressures and the patterns that resolve them should recur wherever LLMs are embedded in user-facing software.

The remainder of the paper is organized as follows. Section 2 describes how the patterns were identified and how the resulting claims were checked. Section 3 introduces Zeeguu, the platform that grounds every example, and Section 4 gives a visual overview of how the patterns fit together. The catalog follows in three themes: using the LLM efficiently (Section 5), trusting its output (Section 6), and managing change over time (Section 7). Each pattern uses the same template: context, problem, forces, solution, consequences, known uses, and related patterns. For each pattern, Zeeguu illustrates both the problem and the solution, and several patterns also include a cautionary war story after the consequences. Section 8 asks what makes these patterns specific to LLMs, and the paper closes with related work, limitations, and conclusions.

### How the Patterns Fit Together

The patterns are not independent. Most of them sit along the path of one LLM task, from the request that reaches the model to the stored output that a user reads and flags.


<figure class="img">
  <object type="image/svg+xml" data="/images/pattern-map.svg" aria-label="How the patterns fit around one LLM task. A model and its prompt form one generator, versioned as one. Their output may be checked, is cleaned up, and is stored with a stamp and a validation state, which a user&#x27;s flag can lower. A monitor compares what was stored with what should exist. The cost patterns sit around this pipeline, not in it: they decide what reaches the model, in what batches, ahead of time or on demand, and what will one day replace it. Names in bold are in the PLoP paper. Dashed boxes are candidate patterns." style="aspect-ratio:1.771"><img src="/images/pattern-map.svg" alt="How the patterns fit around one LLM task. A model and its prompt form one generator, versioned as one. Their output may be checked, is cleaned up, and is stored with a stamp and a validation state, which a user&#x27;s flag can lower. A monitor compares what was stored with what should exist. The cost patterns sit around this pipeline, not in it: they decide what reaches the model, in what batches, ahead of time or on demand, and what will one day replace it. Names in bold are in the PLoP paper. Dashed boxes are candidate patterns."></object>
  <figcaption>How the patterns fit around one LLM task. A model and its prompt form one generator, versioned as one. Their output may be checked, is cleaned up, and is stored with a stamp and a validation state, which a user&#x27;s flag can lower. A monitor compares what was stored with what should exist. The cost patterns sit around this pipeline, not in it: they decide what reaches the model, in what batches, ahead of time or on demand, and what will one day replace it. Names in bold are in the PLoP paper. Dashed boxes are candidate patterns.</figcaption>
</figure>

## Case Studies

- [Zeeguu](zeeguu/)

## The Patterns

<span style="color:#c8a415">★</span> *marks the patterns in the [PLoP 2026 workshop paper](/paper.pdf); the rest are part of the extended online catalog.*

### [Using the LLM Efficiently](using-the-llm-efficiently/)
- [Prompt Amortization](prompt-amortization/) <span style="color:#c8a415">★</span>
- [Escalate to the LLM](escalate-to-the-llm/) <span style="color:#c8a415">★</span>
- [High-Recall Gate, Precision Verdict](high-recall-gate-precision-verdict/)
- [Anticipatory Precomputation](anticipatory-precomputation/) <span style="color:#c8a415">★</span>
- [Slow-Path Inference](slow-path-inference/)
- [Hot-Path Result Caching](hot-path-result-caching/)
- [Multiplexed Dispatch](multiplexed-dispatch/)
- [Fail-Fast Provider Chain](fail-fast-provider-chain/)
- [Per-User Consumption Budget](per-user-consumption-budget/)

### [Trusting LLM Output](trusting-llm-output/)
- [Treat LLM Output as Untrusted Input](treat-llm-output-as-untrusted-input/) <span style="color:#c8a415">★</span>
- [LLM-Checking-LLM](llm-checking-llm/) <span style="color:#c8a415">★</span>
- [LLM Content Validation Tracking](llm-content-validation-tracking/) <span style="color:#c8a415">★</span>
- [Deterministic Postprocessing](deterministic-postprocessing/)
- [Targeted User Feedback](targeted-user-feedback/)
- [Reject and Reprompt](reject-and-reprompt/) <span style="color:#c8a415">★</span>

### [Managing Change Over Time](managing-change-over-time/)
- [Build on Generators, Not Models](build-on-generators-not-models/) <span style="color:#c8a415">★</span>
- [Track Output Provenance](track-output-provenance/) <span style="color:#c8a415">★</span>
- [Rent, Then Build](rent-then-build/) <span style="color:#c8a415">★</span>
- [Centralized Model Selection](centralized-model-selection/)

### [Candidate](candidate/)
- [Temperature as Task Selector](temperature-as-task-selector/)
- [Prompt Injection Containment](prompt-injection-containment/)
- [Soft Invalidation of LLM Artifacts](soft-invalidation-of-llm-artifacts/)
- [Check What Should Exist](check-what-should-exist/)
- [Task Fusion](task-fusion/)
- [Regression Set per LLM Task](regression-set-per-llm-task/)
- [Judgment in the Model, Structure in Code](judgment-in-the-model-structure-in-code/)

## More

- [Methodology](methodology/)
- [Related Work](related-work/)
- [What Makes These Patterns LLM-Specific?](what-makes-these-patterns-llm-specific/)
- [Limitations and Future Work](limitations-and-future-work/)
- [Conclusion](conclusion/)
- [Acknowledgments](acknowledgments/)



---
[💬 Open an issue about this paper](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5Bthe+paper%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+the+paper%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
