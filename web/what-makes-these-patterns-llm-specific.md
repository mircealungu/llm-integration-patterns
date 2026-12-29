---
layout: default
title: "What Makes These Patterns LLM-Specific?"
permalink: /what-makes-these-patterns-llm-specific/
---


[← All patterns](../#the-patterns)


Some of these patterns echo general distributed systems wisdom: batching (as in [Prompt Amortization](../prompt-amortization/)), tiered service (a cheap tier first and a costly one on demand, as in [Escalate to the LLM](../escalate-to-the-llm/)), and the redundant dispatch of Zeeguu's parallel translation providers (not cataloged here as a pattern of its own). What makes them distinctly relevant to LLM integration is the combination of forces that arise when an LLM's properties meet the demands of a live system:

* **Cost structure**: per-token pricing with high fixed prompt overhead, unlike flat-rate API calls (drives [Prompt Amortization](../prompt-amortization/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **Multi-second latency**: responses take seconds rather than the milliseconds an interactive interface expects (drives [Anticipatory Precomputation](../anticipatory-precomputation/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **Non-determinism**: the same input can yield a different, or malformed, output, so correctness must be enforced around the model (drives [Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/), [LLM-Checking-LLM](../llm-checking-llm/), [LLM Content Validation Tracking](../llm-content-validation-tracking/), and [Reject and Reprompt](../reject-and-reprompt/)).
* **Asymmetry between generation and verification**: answering one narrow question about an output is easier than producing it (drives [LLM-Checking-LLM](../llm-checking-llm/)).
* **General-purpose capability**: the same component can serve as prototype, primary, or fallback (drives [Rent, Then Build](../rent-then-build/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **A rapidly evolving, vendor-controlled substrate**: models and prompts improve and are deprecated on the vendor's schedule, underneath long-lived data, and each model interprets the same natural-language prompt differently (drives [Build on Generators, Not Models](../build-on-generators-not-models/) and [Track Output Provenance](../track-output-provenance/)).
* **Quality-cost-latency tradeoff space**: uniquely wide compared to traditional APIs, and what the efficiency patterns navigate.

Individual mitigations shrink as providers and frameworks absorb them: provider-enforced schemas already trim the syntax-repair code in [Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/), and prompt caching eases part of [Prompt Amortization](../prompt-amortization/). The underlying patterns, however, endure for as long as the component on the other side of the call remains slow, costly, and non-deterministic. Those are structural properties of the boundary, not quirks of today's APIs; the same pressures would arise even if a human sat behind the interface.



## Relationship to LLM Gateways

Several of these patterns ([Fail-Fast Provider Chain](../fail-fast-provider-chain/), [Centralized Model Selection](../centralized-model-selection/), and hot-path caching) are being commoditized into LLM-gateway infrastructure (LiteLLM, Portkey, Cloudflare AI Gateway). This does not invalidate them as patterns; it relocates their *implementation* from application code into shared infrastructure. A pattern documents a recurring solution whether it is hand-rolled or shipped by a gateway, and knowing the pattern is precisely what lets one judge whether a given gateway implements it well (e.g. most gateways do *not* provide [Multiplexed Dispatch](../multiplexed-dispatch/) with alternative-caching). Connection pooling remained a pattern long after every ORM started shipping one.

The recurring shape across all of these is that the gateway supplies a *mechanism* while the pattern owns the *intent, the domain join, and the decision the mechanism drives*. This is sharpest in [Per-User Consumption Budget](../per-user-consumption-budget/), where the gateway can throttle and cap but only the application knows which resource to bound and what the user should get when the budget is exhausted.



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this section](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BWhat+Makes+These+Patterns+LLM-Specific%3F%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+What+Makes+These+Patterns+LLM-Specific%3F%0A%2A%2ASection%3A%2A%2A+What+Makes+These+Patterns+LLM-Specific%3F%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fwhat-makes-these-patterns-llm-specific%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
