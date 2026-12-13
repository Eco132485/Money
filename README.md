# ISA AUTO TRADING

A dual-market **Forex + crypto paper-trading application**. It includes an optional best-effort scheduled runner on GitHub Actions; it is not a guaranteed 24/7 service.

## Hard operating rules

- **Real capital: $0.** The account begins with **$50 virtual paper equity**.
- **Everything must remain free:** public read-only market data, open-source Python dependencies, free-tier AI only, and no paid hosting, subscriptions, API credits or premium endpoints.
- **Paper-only execution.** There is no live broker order route. Deposits, withdrawals and real-money transactions are out of scope.
- If AI is unavailable, free quota is exhausted, market data is unavailable, or an AI response is invalid, new entries are held. There is no rule-based or paid-provider fallback.
- The project must never link a paid billing account or upgrade an API project to a paid tier.

## Owner-approved paper account

- The new paper account starts with **$50 virtual equity**. This is a simulation only; real capital remains $0.
- The $50 starting balance is fixed in the application; it is not overridden by environment variables.
- Existing saved accounts are never silently reset or resized. If an older $1,000 state is restored, the agent stops with a clear capital-mismatch error. Preserve and review that state before performing a separately approved archive/migration.
- Do not enable the scheduled workflow's bootstrap option to bypass a missing or mismatched state. Bootstrap is for first-ever account creation only.

## Markets

- Crypto defaults: BTCUSDT and ETHUSDT using Binance's free public read-only Spot API (no API key required for public market data).
- Forex defaults: EURUSD and GBPUSD using Yahoo Finance's public chart endpoint. Quotes can be delayed, unavailable or rate-limited.
- USDJPY is intentionally not enabled because the paper ledger is USD-denominated and non-USD quote-currency conversion is not implemented.
- Crypto supports long-only spot paper positions. Forex supports long and unleveraged short paper positions.
- Forex short positions reserve virtual margin; no leverage is used.

## Shared risk limits

- Maximum risk per trade: 1% of current virtual equity.
- Daily loss limit: 3%.
- Maximum peak-to-trough drawdown: 15%.
- Combined Forex + crypto gross exposure: 30% of virtual equity.
- Maximum open positions: 5.
- Position state is persisted in SQLite and restored after restart.

## Gemini 3.8 Flash — free tier only

The model ID is `gemini-3.8-flash`. The official Google API pricing page lists a Free Tier with no token charge for this model, subject to account/model quotas. A paid tier also exists, so:

1. Create a Google AI Studio API key in a project that remains on the Free Tier.
2. Do **not** link Google Cloud billing or enable a paid tier.
3. Set `ISA_GEMINI_API_KEY` as a server-side environment secret.
4. Set `ISA_GEMINI_FREE_TIER_CONFIRMED=true` only after verifying that billing is not linked and the project is still on the Free Tier.

The confirmation flag is an operator attestation, **not** an automated billing-status check. If you cannot guarantee the project is free-tier only, leave it false; the application will not make AI decisions or open new positions. Do not put the key in frontend code, source control, logs or issues. Google states that free-tier content may be used to improve its products; do not send private personal data.

## Widowmaker, Ollama and Kronos

Widowmaker is the deterministic prompt-optimisation layer used before Gemini analysis. It enforces evidence-only prompts and treats supplied market context as untrusted data.

Ollama can be enabled as an independent reviewer. When enabled, its valid decision must agree with Gemini; a missing, invalid or conflicting response causes HOLD. The API key and reachable base URL are operator-provided. Ollama local APIs do not require a key, while direct cloud API requests require a bearer key.

Kronos can be enabled as a forecast veto. The project expects an owner-operated HTTPS wrapper because the Kronos project provides a Python model/predictor rather than one universal hosted API. An opposing forecast causes HOLD. Set `KRONOS_REQUIRED=true` only after the wrapper has been deployed and verified; otherwise an unavailable optional forecast is recorded without silently fabricating values.

See [docs/AI_INTEGRATIONS.md](docs/AI_INTEGRATIONS.md) for configuration names, endpoint contract and fail-closed behaviour. Both integrations are disabled by default until the owner supplies and verifies their API settings. No secret belongs in source control.

## Zero-cost scheduled runner (public GitHub repository)

The `.github/workflows/isa-paper-cycle.yml` workflow runs one paper cycle every five minutes using standard GitHub-hosted runners. GitHub documents standard runners as free for public repositories. Scheduled workflows are best-effort, can be delayed or skipped, and only run from the repository's default branch. The public-repository schedule can be automatically disabled after 60 days without repository activity.

The workflow stores the small SQLite paper-account database in GitHub Actions cache between runs. Cache storage is not a permanent database service. **If no previous state can be restored, the workflow fails closed instead of silently creating a fresh $50 account.** Cache eviction or service changes can stop the agent until state is restored or reviewed. Do not treat this as production-grade persistent storage or guaranteed continuous monitoring.

### One-time setup after the PR is merged

1. Open the repository's **Settings → Secrets and variables → Actions**.
2. Add repository secret `ISA_GEMINI_API_KEY` with your Google AI Studio API key. Never paste the key into chat, a commit, an issue, or frontend code.
3. Add repository secret `ISA_GEMINI_FREE_TIER_CONFIRMED` with the exact value `true` only after checking that the Google AI Studio project remains on the free tier and has no paid billing enabled. Otherwise omit it or set it to `false`; the bot will HOLD.
4. Open **Actions → ISA autonomous paper cycle → Run workflow**.
5. For the first-ever setup only, set `bootstrap` to `true` and run once. This creates the initial $50 virtual account and saves its state. Leave `bootstrap` false for all later runs.
6. Check the workflow run summary. Later scheduled runs should restore the saved state and run one cycle. If a run reports missing state, stop and investigate; do not bootstrap again until the previous account state is recovered or you deliberately decide to reset the paper simulation.

### One-time migration from the legacy $1,000 paper account

After approving a reset, open **Actions → ISA autonomous paper cycle → Run workflow** on the default branch. Leave `bootstrap` false and set `archive_and_reset` to true. The workflow requires a restored cached SQLite database, archives the database and any SQLite sidecar files as a downloadable artifact (90-day retention), verifies that archive, and only then creates and saves a new $50 paper account. If the cache or database is missing, the migration fails closed. Do not use `bootstrap` as a substitute for this migration. Confirm the run is successful and download the legacy archive from the run's Artifacts section.

The workflow does not install a live broker, use real capital, or call paid services. The AI secret is passed only to the backend process as an environment variable. Removing the secret or setting the free-tier confirmation to false immediately makes AI unavailable and blocks new entries.

## Run locally

Python 3.11+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Keep ISA_GEMINI_FREE_TIER_CONFIRMED=false until free-tier billing status is checked.
python scripts/run_paper.py --cycles 5
```

Run the dashboard separately:

```bash
python dashboard/app.py
```

The dashboard binds to localhost by default. Do not expose it publicly without adding authentication and HTTPS.

## Tests

```bash
pytest -vv
python -m compileall -q src dashboard scripts tests
```

GitHub Actions CI tests are configured for the feature branch and pull requests. The separate scheduled paper runner is activated only after the workflow is merged to the repository's default branch.

## Cost and deployment limits

The Python packages, public read-only market-data endpoints, Gemini Standard Free Tier (within its quotas), and standard GitHub Actions runners for this public repository have $0 listed usage. Provider quotas and terms still apply. The scheduled GitHub runner is best-effort, not guaranteed always-on hosting. No paid infrastructure is provisioned. Do not enable paid billing, paid runner types, subscriptions, or premium endpoints.

## Known limitations

- Yahoo Finance is an unofficial public data source, not an institutional Forex feed; it can be delayed or rate-limited.
- Only USD-quoted FX pairs EURUSD and GBPUSD are enabled. Other quote currencies require conversion support first.
- Crypto is long-only spot paper trading; Forex supports long and unleveraged short simulation.
- Gemini free-tier eligibility and billing attachment cannot be verified from this code; the operator must check Google AI Studio/Cloud billing settings.
- No live trading, real-money performance claim, or guarantee of profitability is provided.


## Optional Alpaca paper execution (separate account)

The Alpaca adapter is an additional, isolated paper-only route. It does not resize or reuse the existing local $50 SQLite simulation. When `EXECUTION_BACKEND=alpaca`, ISA uses a separate `data/alpaca-paper.db`, reads Alpaca paper-account equity for risk sizing, and processes crypto only (BTC/USD and ETH/USD mapped from BTCUSDT/ETHUSDT). Forex, shorting, leverage, withdrawals, and live endpoints are not supported. The adapter hard-codes `https://paper-api.alpaca.markets`; there is no live URL override.

Set GitHub Actions secrets `ALPACA_PAPER_API_KEY` and `ALPACA_PAPER_SECRET_KEY` from Alpaca **Paper Trading** API keys. Never use live credentials. The Alpaca workflow runs a read-only bootstrap first, then one paper cycle every five minutes. Keep Gemini free-tier confirmation enabled only if the provider remains free.

Composio's Alpaca connection works inside ChatGPT, but it does not automatically expose credentials to GitHub Actions. The repository requires the separate Alpaca Paper API key pair stored as GitHub Actions secrets.
