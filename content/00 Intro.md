# Design Patterns for Integrating LLMs into User-Facing Applications

<!-- paper-skip -->

*Status: working draft, Jul 2026*
*See also: the [PDF version](/paper.pdf), a selection of these patterns submitted to PLoP 2026.*

### What is this?

A living catalog of the recurring patterns that come up when integrating LLMs into real, user-facing software, grounded in the Zeeguu language-learning platform and developed in the open as a working paper. Contributions are welcome: an **instance** (a note that a pattern also appears in another system) or a **case study** (a rich example from a new domain, which earns its own page alongside Zeeguu). Contributors receive named credit.

<!-- /paper-skip -->

### The Idea

While there is growing literature on building products whose central function *is* the model, such as chatbots, agents, and retrieval-augmented generation (RAG) pipelines (often called *LLM-native*), and on using LLMs for code generation, there is surprisingly little guidance on the **software engineering challenges of integrating LLMs as components into existing interactive applications**, where users already have expectations of speed, consistency and reliability.

We expect this integration to become the common case: over time, more and more existing user-facing applications will adopt LLMs not as standalone chatbots but as components working behind the scenes to improve existing features and to make new ones possible. This is why we present a set of patterns that highlight the challenges and opportunities such integrations raise.

Indeed, LLMs have a unique combination of properties: 

- **expensive**: billed per token, including the fixed prompt sent with each call;   
- **slow**: responses take seconds, not the milliseconds an interactive interface expects;   
- **non-deterministic**: the same input can return a different answer;  
- **rapidly evolving**: models are released and retired on the vendor's schedule, every few months;  
- **imprecise**: they make mistakes, from a malformed response to a confident but wrong answer; and   
- **general-purpose**: they can attempt almost any task expressed in text. 

Most of these properties clash with what a live, user-facing system expects: users need answers that are fast and trustworthy, at a cost the application can carry, in a form the surrounding code can use. Competing pressures of this kind are what the pattern literature calls **forces**, and every pattern in this paper is an account of which forces it resolves and at what cost.

Since early 2025, we have been integrating LLMs into [Zeeguu](https://zeeguu.org), an open-source platform for personalized language learning that helps users learn foreign languages by enabling them to read authentic online content (real articles, not textbook exercises). Through this work, we have identified a set of design patterns for LLM integration, several of them corroborated by documented use in other systems. Because these pressures come from the LLM itself and from the ordinary demands of a live application, not from anything specific to language learning, we expect them, and the patterns that resolve them, to recur wherever LLMs are integrated into user-facing systems.

The remainder of the paper is organized as follows. Section 2 describes how the patterns were identified and how the resulting claims were checked. Section 3 introduces Zeeguu, the platform that grounds every example. The catalog then follows in three themes, using the LLM efficiently (Section 4), trusting its output (Section 5), and managing change over time (Section 6), where each pattern is given in the same format: context, problem, forces, solution, consequences, known uses and related patterns. For each pattern, Zeeguu illustrates both the problem and the solution, and several patterns also include a cautionary war story after the consequences. Section 7 asks what makes these patterns specific to LLMs, and the paper closes with related work, limitations, and conclusions.

### How the Patterns Fit Together

The patterns are not independent. Most of them sit along the path of one LLM task, from the request that reaches the model to the stored output that a user reads and flags.

<!-- paper-skip -->
![[pattern-map.svg]]
*How the patterns fit around one LLM task. A model and its prompt form one generator, versioned as one. Their output may be checked, is cleaned up, and is stored with a stamp and a validation state, which a user's flag can lower. A monitor compares what was stored with what should exist. The cost patterns sit around this pipeline, not in it: they decide what reaches the model, in what batches, ahead of time or on demand, and what will one day replace it. Names in bold are in the PLoP paper. Dashed boxes are candidate patterns.*
<!-- /paper-skip -->
<!-- site-skip -->
![[pattern-map-core.svg]]
*How the patterns fit around one LLM task. A model and its prompt form one generator, versioned as one. Its output may be checked before it is stored with a stamp and a validation state, which a user's flag can lower. The efficiency and lifecycle patterns wrap around this pipeline rather than sitting inside it: they govern what reaches the generator, how items are batched, whether work runs ahead of time or on demand, and when a cheaper component takes over.*
<!-- /site-skip -->
