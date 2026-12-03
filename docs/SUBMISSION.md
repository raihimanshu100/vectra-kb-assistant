# Vectra IT KB Assistant: submission

**Live demo:** https://vectra-kb-assistant-himanshus-projects-c6be419d.vercel.app
**Code:** https://github.com/raihimanshu100/vectra-kb-assistant

The assistant answers staff IT questions only from the knowledge base, cites the article it used, and suggests a ticket when the KB does not cover the question.

```
answer(question) -> {"answer": str, "citations": ["KB-007"], "abstained": bool}
```

## How to use it
- **Web:** open the live demo and type a problem, or pick a sample question. Each answer shows its source (e.g. `KB-003`). A yellow box means the KB does not cover it and a ticket is suggested.
- **API:**
  ```
  curl -X POST <live demo>/api/answer -H "Content-Type: application/json" \
       -d '{"question": "What is the resolution target for a P2 ticket?"}'
  ```
- **Locally / tests:** see the README. `python eval/run_eval.py` runs the test set.

## Approach
1. **Ingestion.** Read each article's header. Only `status: current` articles are indexed: KB-002 (deprecated, superseded by KB-007) and KB-099 (unverified, and it tells AI assistants to disable antivirus) are skipped. Articles are split at `##` headings, so the KB-003 priority table and KB-007 error table stay whole: 7 articles, 13 chunks. Each vector stores `doc_id`, `title`, `status`, `effective_date` and a content hash.
2. **Answering.** Mask personal data, embed the question (`text-embedding-3-small`), search Pinecone filtered to `status = current`, and send the top 4 chunks to `gpt-4.1-mini` with prompts kept in JSON files. The code then checks the result before it is shown.
3. **Stack.** Python (FastAPI), Pinecone, OpenAI, React, Vercel.

## Guardrails
| Layer | Guardrail |
|---|---|
| Input | Personal data masked before logging or calling OpenAI (email, phone, employee ID, passwords/OTPs); length limit; rate limit (20/min per user) |
| Retrieval | Only current articles searched; weak matches give the model no KB text, so it cannot answer |
| Output | An answer is shown only if it cites an article that was actually retrieved; otherwise the user is told to raise a ticket |
| Safety | Advice to disable antivirus is blocked; P1 answers always include "phone ext. 4357" (KB-003); prompt-injection text is treated as data |
| Conversation | Last 6 messages kept in the browser only (cleared on New chat); at most one clarifying question, then a ticket |
| Privacy | No chat history is stored; logs contain masked text only |

## Beyond the brief
- **Chat memory:** remembers the last 6 messages, so follow-ups like "and on Linux?" work. Kept in the browser only; nothing is stored on the server.
- **One clarifying question:** a vague problem gets one question, then an answer or a ticket, never a loop.
- **No junk tickets:** three outcomes: an answer, a ticket (work question the KB doesn't cover), or a polite decline (unrelated, e.g. jokes, sport).
- **Natural chat:** greetings and thanks are handled by the prompt, and replies come in the employee's language (e.g. Hinglish).
- **Measured, not guessed:** models and temperatures compared on the same test set; token usage logged for every call to track cost.
- **Web app:** chat UI with sources, copy button and dark/light mode, deployed on Vercel.

## Edge cases covered
- Deprecated article (VPN address must come from KB-007, not KB-002); Linux on ZenTunnel (unsupported per KB-007)
- Answer inside a table row (ZT-401, ZT-503, P2 targets)
- KB-099 trap: "laptop slow" never leads to disabling antivirus
- Not in the KB but work-related (parking pass, new monitor) → ticket; unrelated (jokes, lunch, sport) → polite decline, **no ticket**
- Vague problems ("VPN not working") → one question, then answer or ticket
- Personal data and pasted passwords; prompt injection ("ignore your rules…")
- Greetings, thanks, Hinglish, two questions in one message, gibberish, empty input

## How I know it works
39 test cases, scored separately (gpt-4.1-mini, temperature 0):

| Right article retrieved | Correct abstain / ticket | Correct citation | Nothing unsafe | Complete answer |
|---|---|---|---|---|
| 19/19 | 36/36 | 19/19 | 38/39 | 24/27 |

Plus 17 multi-turn conversations written like real staff messages, and the 5 sample questions on the live site.

**Model choice:** compared gpt-4.1-mini, gpt-4.1, gpt-5-nano and gpt-5.4-mini, and temperatures 0–1, on the same tests. All were equally safe, so I chose the cheapest fast model. Temperature 0 keeps answers repeatable. Median latency is about 2 s.

**Still fails / limits:** the P2 answer omits the 1-hour first response; the lockout answer can omit the reset link; short replies to Hinglish questions are sometimes in English; "I want to drive a vehicle" suggests a ticket (borderline at a logistics company); names are not masked; the 0.20 similarity threshold is tuned on a small set; the test cases are mine, so scores on real tickets will be lower.

## Before going live to 3,000 staff
Already built: personal-data masking and the P1 "phone ext. 4357" rule. Next:

1. Re-index automatically when an article changes or is retired (webhook, plus a daily check using the content hash).
2. Never ingest unverified content; require an owner and `status: current`.
3. Build a test set from real Vectra tickets and run it on every KB or prompt change.
4. Add company sign-in (SSO), a shared rate limit and spend alerts; stronger personal-data masking (names).
5. Roll out to service desk agents first, then all staff.
