# What Makes These Patterns LLM-Specific?

Some of these patterns echo general distributed systems wisdom: batching (as in *Prompt Amortization*), tiered service (a cheap tier first and a costly one on demand, as in *Escalate to the LLM*), and the redundant dispatch of Zeeguu's parallel translation providers (not cataloged here as a pattern of its own). What makes them distinctly relevant to LLM integration is the combination of forces that arise when an LLM's properties meet the demands of a live system:

* **Cost structure**: per-token pricing with high fixed prompt overhead, unlike flat-rate API calls (drives *Prompt Amortization* and *Escalate to the LLM*).
* **Multi-second latency**: responses take seconds rather than the milliseconds an interactive interface expects (drives *Anticipatory Precomputation* and *Escalate to the LLM*).
* **Non-determinism**: the same input can yield a different, or malformed, output, so correctness must be enforced around the model (drives *Treat LLM Output as Untrusted Input*, *LLM-Checking-LLM*, *LLM Content Validation Tracking*, and *Reject and Reprompt*).
* **Asymmetry between generation and verification**: answering one narrow question about an output is easier than producing it (drives *LLM-Checking-LLM*).
* **General-purpose capability**: the same component can serve as prototype, primary, or fallback (drives *Rent, Then Build* and *Escalate to the LLM*).
* **A rapidly evolving, vendor-controlled substrate**: models and prompts improve and are deprecated on the vendor's schedule, underneath long-lived data, and each model interprets the same natural-language prompt differently (drives *Build on Generators, Not Models* and *Track Output Provenance*).
* **Quality-cost-latency tradeoff space**: uniquely wide compared to traditional APIs, and what the efficiency patterns navigate.

Individual mitigations shrink as providers and frameworks absorb them: provider-enforced schemas already trim the syntax-repair code in *Treat LLM Output as Untrusted Input*, and prompt caching eases part of *Prompt Amortization*. The underlying patterns, however, endure for as long as the component on the other side of the call remains slow, costly, and non-deterministic. Those are structural properties of the boundary, not quirks of today's APIs; the same pressures would arise even if a human sat behind the interface.

<!-- paper-skip -->

## Relationship to LLM Gateways

Several of these patterns (*Fail-Fast Provider Chain*, *Centralized Model Selection*, and hot-path caching) are being commoditized into LLM-gateway infrastructure (LiteLLM, Portkey, Cloudflare AI Gateway). This does not invalidate them as patterns; it relocates their *implementation* from application code into shared infrastructure. A pattern documents a recurring solution whether it is hand-rolled or shipped by a gateway, and knowing the pattern is precisely what lets one judge whether a given gateway implements it well (e.g. most gateways do *not* provide *Multiplexed Dispatch* with alternative-caching). Connection pooling remained a pattern long after every ORM started shipping one.

The recurring shape across all of these is that the gateway supplies a *mechanism* while the pattern owns the *intent, the domain join, and the decision the mechanism drives*. This is sharpest in *Per-User Consumption Budget*, where the gateway can throttle and cap but only the application knows which resource to bound and what the user should get when the budget is exhausted.

<!-- /paper-skip -->
