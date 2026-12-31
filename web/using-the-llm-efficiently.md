---
layout: default
title: "Using the LLM Efficiently"
permalink: /using-the-llm-efficiently/
---


[← All patterns](../#the-patterns)


Because every LLM call is slow and costs money, a central question in any integration is how to avoid calling the model, or how to get more work out of each call that does happen. The patterns in this section cut cost and keep latency off the user's path. One batches items so a large prompt is paid once; another falls back to the LLM only when a cheaper tool falls short; the third precomputes likely-needed results before users ask for them.

- [Prompt Amortization](../prompt-amortization/) <span style="color:#c8a415">★</span>
- [Escalate to the LLM](../escalate-to-the-llm/) <span style="color:#c8a415">★</span>
- [High-Recall Gate, Precision Verdict](../high-recall-gate-precision-verdict/)
- [Anticipatory Precomputation](../anticipatory-precomputation/) <span style="color:#c8a415">★</span>
- [Slow-Path Inference](../slow-path-inference/)
- [Hot-Path Result Caching](../hot-path-result-caching/)
- [Multiplexed Dispatch](../multiplexed-dispatch/)
- [Fail-Fast Provider Chain](../fail-fast-provider-chain/)
- [Per-User Consumption Budget](../per-user-consumption-budget/)



---
[← All patterns](../#the-patterns)

[💬 Open an issue about this category](https://github.com/mircealungu/llm-integration-patterns/issues/new?title=%5BUsing+the+LLM+Efficiently%5D+&labels=feedback%2Cusing-the-llm-efficiently&body=%2A%2ARe%3A%2A%2A+Using+the+LLM+Efficiently%0A%2A%2ASection%3A%2A%2A+Using+the+LLM+Efficiently%0A%2A%2APage%3A%2A%2A+https%3A%2F%2Fllm-patterns.mircealungu.com%2Fusing-the-llm-efficiently%2F%0A%0A%3C%21--+Your+feedback%2C+example%2C+or+counter-example+goes+here.+--%3E)
