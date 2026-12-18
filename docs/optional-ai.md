# Optional AI sentence selection

The dashboard defaults to local excerpts. The bundled source registry defaults to no external AI permission. Even when OpenAI is enabled, a story needs at least two eligible sentences across explicitly permitted articles. Only grant a source `"ai": true` after verifying that its terms permit external processing. Rebuild packaged resources after changing the bundled registry.

To opt in, configure `OPENAI_API_KEY` privately in the Windows environment for the account running the app, restart the app, then enable OpenAI in Settings. Leave the switch off for zero API charges. API billing is separate from ChatGPT. Turning it off cannot recall a request already sent.

For each eligible selected story, the app sends the outlet, publication date, evidence ID and up to four sentences per article from up to three articles. It requests [structured output](https://developers.openai.com/api/docs/guides/structured-outputs/) with storage disabled. It accepts up to three exact sentences from the cited evidence. This rejects invented numbers, units and citations. Correct quotations can still omit context or reflect an inaccurate source. Read the original before relying on a claim.

## Cost guard

The default monthly allowance is $1 in local calendar months. The app tracks only requests made through this installation's ledger. Other apps, taxes, price changes, resetting the database or changing the system clock can affect actual charges. Preserve `spending.sqlite3` alongside the edition database when moving or backing up the app.

| Standard text model | Input per million tokens | Output per million tokens |
| --- | ---: | ---: |
| [gpt-5-nano](https://developers.openai.com/api/docs/models/gpt-5-nano) (default) | $0.05 | $0.40 |
| [gpt-4.1-nano](https://developers.openai.com/api/docs/models/gpt-4.1-nano) | $0.10 | $0.40 |

Rates checked December 18, 2026. Unknown models and dates after March 18, 2027 default to local processing until a maintainer rechecks the linked prices and updates `RATES` and `REVIEW_BY`.

SQLite reserves funds under a write lock before sending. The estimate uses one input token per serialized byte (10,000 bytes maximum), 2,048 extra tokens for framing, and a 1,024-token completion cap including reasoning. The ledger reconciles reported usage at uncached rates. A timeout or missing usage keeps the reservation. Each distinct combination of model, prompt, schema and evidence is attempted once, with successful selections cached locally. There are no automatic retries.

The provider tests use mocks throughout. They verify validation, cache reuse, rate accounting, concurrent reservations, cancellation, unavailable credentials and timeout recovery. Live paid output quality and account access remain unverified.
