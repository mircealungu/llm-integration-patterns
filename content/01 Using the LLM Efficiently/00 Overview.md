# Using the LLM Efficiently

Because every LLM call is slow and costs money, a central question in any integration is how to avoid calling the model, or how to get more work out of each call that does happen. The patterns in this section cut cost and keep latency off the user's path. One batches items so a large prompt is paid once; another falls back to the LLM only when a cheaper tool falls short; the third precomputes likely-needed results before users ask for them.
