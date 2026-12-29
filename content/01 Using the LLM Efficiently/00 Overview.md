# Using the LLM Efficiently

Because every LLM call is slow and costs money, a central question in any integration is how to avoid calling the model, or how to get more work out of each call that does happen. The patterns in this section keep that cost and latency away from the user: batching items so a large prompt is paid once, falling back to the LLM only when a cheaper tool is not enough, and computing results users are likely to need before they ask.
