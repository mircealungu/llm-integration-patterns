---
layout: default
title: "What Makes These Patterns LLM-Specific?"
permalink: /what-makes-these-patterns-llm-specific/
---


[← All patterns](../#the-patterns)


Several of these patterns echo established distributed-systems wisdom: batching (as in [Prompt Amortization](../prompt-amortization/)), tiered service with a cheap default and a costly fallback (as in [Escalate to the LLM](../escalate-to-the-llm/)), and background precomputation (as in [Anticipatory Precomputation](../anticipatory-precomputation/)). What makes them distinctly relevant to LLM integration is the combination of forces that arise when an LLM's properties meet the demands of a live system:

* **Cost structure**: per-token pricing with high fixed prompt overhead, unlike flat-rate API calls (drives [Prompt Amortization](../prompt-amortization/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **Multi-second latency**: responses take seconds rather than the milliseconds an interactive interface expects (drives [Anticipatory Precomputation](../anticipatory-precomputation/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **Non-determinism and imprecision**: the same input can yield a different, malformed, or subtly wrong output, so correctness must be enforced around the model (drives [Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/), [LLM-Checking-LLM](../llm-checking-llm/), [LLM Content Validation Tracking](../llm-content-validation-tracking/), and [Reject and Reprompt](../reject-and-reprompt/)).
* **Asymmetry between generation and verification**: answering one narrow question about an output is easier than producing it (drives [LLM-Checking-LLM](../llm-checking-llm/)).
* **General-purpose capability**: the same component can serve as prototype, primary, or fallback (drives [Rent, Then Build](../rent-then-build/) and [Escalate to the LLM](../escalate-to-the-llm/)).
* **Fast-moving, vendor-controlled models**: providers release, update, and retire models on their own schedule while stored outputs live for years, and each model interprets the same natural-language prompt differently (drives [Build on Generators, Not Models](../build-on-generators-not-models/) and [Track Output Provenance](../track-output-provenance/)).
* **Wide quality-cost-latency spread**: unlike traditional APIs, LLM calls vary by orders of magnitude in price, speed, and capability (drives the efficiency patterns).

Some parts of these patterns will matter less to application developers as providers, frameworks, and libraries absorb them: enforced JSON schemas on frontier models[^llm-spec-json] already reduce syntax-repair code in [Treat LLM Output as Untrusted Input](../treat-llm-output-as-untrusted-input/) (though domain and safety checks remain), and prompt caching eases part of [Prompt Amortization](../prompt-amortization/). Even then, those solutions do not disappear; they simply move from application code into shared infrastructure, much as connection pooling remained a pattern long after libraries started shipping it. More broadly, the patterns remain relevant for as long as the component on the other side of the call is slow, expensive, and non-deterministic. Those pressures come from the nature of the boundary, not from quirks of today's APIs; the same problems would arise even if a human sat behind the interface.

For the same reason, these patterns also appear beyond traditional applications, including in agentic systems such as coding agents. Using a second model to review tool permissions or proposed commands is [LLM-Checking-LLM](../llm-checking-llm/); feeding a test or compiler error back into the next turn is [Reject and Reprompt](../reject-and-reprompt/); reserving a stronger model for harder steps echoes [Escalate to the LLM](../escalate-to-the-llm/); and turning repeatable steps of a prompt-driven skill into a deterministic script mirrors [Rent, Then Build](../rent-then-build/). Other patterns in the catalog may matter even more as agent-generated artifacts accumulate: [Track Output Provenance](../track-output-provenance/), for example, points to the growing challenge of knowing which generator or agent session produced a piece of code when a defect surfaces months later.

[^llm-spec-json]: Even so, an application serving live users should not rely blindly on a provider's schema guarantee: APIs change, and backup or cheaper models may not enforce schemas the same way, so boundary checks remain good practice.



## Relationship to LLM Gateways

Several of these patterns ([Fail-Fast Provider Chain](../fail-fast-provider-chain/), [Centralized Model Selection](../centralized-model-selection/), and hot-path caching) are being commoditized into LLM-gateway infrastructure (LiteLLM, Portkey, Cloudflare AI Gateway). This does not invalidate them as patterns; it relocates their *implementation* from application code into shared infrastructure. A pattern documents a recurring solution whether it is hand-rolled or shipped by a gateway, and knowing the pattern is precisely what lets one judge whether a given gateway implements it well (e.g. most gateways do *not* provide [Multiplexed Dispatch](../multiplexed-dispatch/) with alternative-caching). Connection pooling remained a pattern long after every ORM started shipping one.

The recurring shape across all of these is that the gateway supplies a *mechanism* while the pattern owns the *intent, the domain join, and the decision the mechanism drives*. This is sharpest in [Per-User Consumption Budget](../per-user-consumption-budget/), where the gateway can throttle and cap but only the application knows which resource to bound and what the user should get when the budget is exhausted.



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this section](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BWhat+Makes+These+Patterns+LLM-Specific%3F%5D+&labels=feedback&body=%2A%2ARe%3A%2A%2A+What+Makes+These+Patterns+LLM-Specific%3F%0A%2A%2ASection%3A%2A%2A+What+Makes+These+Patterns+LLM-Specific%3F%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fwhat-makes-these-patterns-llm-specific%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
