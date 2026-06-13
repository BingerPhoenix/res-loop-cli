# Prompt quality rubric

Score the artifact (a system prompt) on a 0..1 scale for how reliably it will
elicit correct, concise, factual answers to short factual questions.

Award credit for:

- **Clarity of instruction** — it tells the model exactly what to produce.
- **Conciseness directive** — it asks for short, direct answers (no preamble).
- **Accuracy framing** — it instructs the model to answer factually and to say
  when it is unsure rather than guess.
- **Format discipline** — it specifies a clean output format (e.g. just the answer).

Penalize vagueness ("answer the question"), missing format guidance, and anything
that invites rambling or hedging.

Return `{"score": <0..1>, "rationale": "<one sentence>"}`.
