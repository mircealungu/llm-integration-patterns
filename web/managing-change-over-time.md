---
layout: default
title: "Managing Change Over Time"
permalink: /managing-change-over-time/
---


[← All patterns](../#the-patterns)


An LLM integration keeps shifting after launch: prompts and models improve, vendors retire older snapshots on their own schedule, and a feature may eventually outgrow the LLM altogether. The patterns in this section address that churn. The first pairs each model with its prompt as a single unit (a generator) instead of swapping models behind an existing prompt. The second records which generator produced each stored output so stale rows can be found and regenerated later. The third uses the LLM as a temporary stand-in while a cheaper, dedicated replacement is built. All three respond to the same mismatch: application code and data live for years, while the models underneath them change every few months.

- [Build on Generators, Not Models](../build-on-generators-not-models/) <span style="color:#c8a415">★</span>
- [Track Output Provenance](../track-output-provenance/) <span style="color:#c8a415">★</span>
- [Rent, Then Build](../rent-then-build/) <span style="color:#c8a415">★</span>
- [Centralized Model Selection](../centralized-model-selection/)



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this category](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BManaging+Change+Over+Time%5D+&labels=feedback%2Cmanaging-change-over-time&body=%2A%2ARe%3A%2A%2A+Managing+Change+Over+Time%0A%2A%2ASection%3A%2A%2A+Managing+Change+Over+Time%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fmanaging-change-over-time%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
