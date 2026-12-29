# Trusting LLM Output

LLM output can arrive malformed or subtly wrong, yet it flows into application code and databases that expect clean, reliable data. The patterns in this section check that output before and after it is stored: validating responses in code, using a second narrow LLM call to catch meaning errors, tracking how thoroughly each stored record has been verified, and regenerating rejected outputs with feedback instead of trying to patch them. Because a model cannot be counted on to get every response right, the surrounding application has to verify its work.
