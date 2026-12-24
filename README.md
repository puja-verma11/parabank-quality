# ParaBank Quality Platform

A test automation framework for **ParaBank**, a demo online bank by Parasoft. It tests the bank on four layers: its REST API, its web UI, a Kafka fraud alert service built next to it, and the data underneath. Each layer uses the tool that fits it best.

> *In banking tests, the money must always add up.*

The full test strategy, with 21 traceable requirements (TR-01 … TR-21), is in [docs/test-strategy.md](docs/test-strategy.md).

---

## Why ParaBank

- **Real banking flows:** register, log in, open accounts, transfer funds, pay bills, request loans, search transactions.
- **Both a web UI and a REST API** on the same app, so API and UI tests can check each other.
- **Runs locally in Docker,** for free, and can be reset at any time, so tests never depend on a shared environment.
- **It has real defects.** Six were found while exploring the API (see [Defects found](#defects-found)).

## What gets tested

```
                ┌──────────────── 4 test suites ────────────────┐
                │                                               │
   UI tests ───►│  ParaBank web UI                              │
  (Playwright)  │        │                                      │
                │        ▼                                      │
  API tests ───►│  ParaBank REST API ──► watcher ──► Kafka ──► fraud checker ──► Postgres
  (PyTest)      │                                      ▲                 ▲    │
                │                     Kafka tests ─────┘   Data tests ───┘    │
                └───────────────────────────────────────────────────────────┘
```

| Area | Examples |
|---|---|
| Customers | Login, wrong password, a customer sees only their own accounts |
| Accounts | Open checking or savings; the starting deposit is taken from the source account |
| Money movement | Transfers, bill pay, transaction history; the total of all balances never changes on an internal transfer |
| Loans | Approve or deny according to a decision table (amount × down payment × balance) |
| Fraud alerts | A transfer over €10,000 raises `LARGE_AMOUNT`; 4 quick transfers raise one `HIGH_FREQUENCY` alert; duplicate events don't create duplicate alerts |
| CI/CD | All P1 tests run on every push in under 10 minutes |

## Tech stack and why

| Layer | Tool | Why this tool |
|---|---|---|
| API tests | **Python, PyTest, httpx** | Most banking rules (balances, transfers, loans) live in the API, so most tests go here. Python is short and readable, and PyTest fixtures and `parametrize` make boundary and decision-table tests easy. |
| Response checks | **Pydantic** | Each API response is parsed into a typed model (`Customer`, `Account`...). A missing field or a wrong type fails the test at once, without dozens of manual asserts. Money is `Decimal`, never `float`. |
| Test data | **Faker** | Every test registers its own fake customer, so there's no shared data and no hardcoded expected values. |
| UI tests | **Playwright, TypeScript** | Playwright's native language is TypeScript. It has the best auto-waiting, tracing and HTML report, and TypeScript is what frontend teams use. UI tests check customer journeys, not every rule. |
| Fraud alert service | **FastAPI, Kafka, Postgres** (Docker Compose) | ParaBank has no event streaming, so a small fraud service is added next to it, the way a real bank adds fraud checks next to its core system. |
| Kafka and data tests | **PyTest, confluent-kafka, SQLAlchemy** | Fraud alerts are invisible in the UI, so they're checked at the message and database level. |
| CI/CD | **GitHub Actions** | Runs on every push and nightly, and a red P1 test blocks the merge. |
| Reports | **Allure** (Python), **Playwright HTML report** | Readable results with logs, screenshots and traces. |

**Why two languages?** Each layer uses the language closest to it: Python next to the backend and the data, TypeScript next to the frontend.

## Test strategy in short

- **Test pyramid:** about 15% schema checks, 45% API, 20% Kafka and data, 20% UI.
- **Risk-based priority:** P1 means money or security is at risk (login, transfers, balances, fraud alerts). P2 is important, P3 is nice to have.
- **Hybrid testing:** *arrange by API, act in the UI, assert by API.* Set up data fast through the API, perform the journey in the browser, then check the balances through the API.
- **Test design:** boundary values on amounts (0, 0.01, exact balance, balance + 0.01, negative), negative tests, decision tables for loans, and reconciliation of balance totals.
- **Principles:** each test creates its own data, there are no hard sleeps, and every test is tagged with its requirement ID. Known defects are marked `xfail` with a bug report, never hidden.

## Project structure

```
parabank-quality/
├── docs/
│   └── test-strategy.md         # strategy, requirements TR-01 … TR-21
├── src/parabank_quality/        # framework code (shared by all Python tests)
│   ├── models.py                # Pydantic models for API responses
│   ├── client.py                # ParaBankClient: one method per API endpoint
│   └── data.py                  # registers a fresh fake customer for each test
├── tests-python/
│   ├── conftest.py              # shared fixtures: client, new_user
│   ├── api/                     # API tests
│   ├── kafka/                   # (planned) Kafka event tests
│   └── data/                    # (planned) database tests
├── tests-ui-ts/                 # (planned) Playwright UI tests, Page Object Model
├── fraud-service/               # (planned) FastAPI + Kafka fraud alert service
└── .github/workflows/           # (planned) CI pipeline
```

## Getting started

**You need:** Docker, [uv](https://docs.astral.sh/uv/), and Python 3.12 (uv installs it for you).

```bash
# 1. Start ParaBank on port 8081
docker run -d --name parabank -p 8081:8080 parasoft/parabank

# 2. Check that it answers (demo login: john / demo)
curl -H "Accept: application/json" http://localhost:8081/parabank/services/bank/login/john/demo

# 3. Install dependencies
uv sync

# 4. Run the tests
uv run pytest tests-python -v
```

- Web app: http://localhost:8081/parabank
- API docs (Swagger): http://localhost:8081/parabank/api-docs

## Progress

| Phase | What | Status |
|---|---|---|
| 1 | Python API tests: client, Pydantic models, fixtures | ✅ Done: TR-01, 02, 04–11, 20 (17 passing, 4 known defects as `xfail`) |
| 2 | GitHub Actions pipeline with Allure report | ⚪ Planned |
| 3 | Playwright UI tests (TypeScript, Page Object Model) | ⚪ Planned |
| 4 | Fraud alert service (FastAPI, Kafka, Postgres in Docker Compose) | ⚪ Planned |
| 5 | Kafka and data tests | ⚪ Planned |
| 6 | AI failure triage: when a test fails, an agent creates a Jira ticket or comments on the existing one with the likely cause | ⚪ Planned |

## Defects found

Found while exploring ParaBank's API (Docker image `parasoft/parabank`):

| ID | Defect | Severity | Requirement |
|---|---|---|---|
| BUG-01 | The login API sends the password in the URL (`/login/{username}/{password}`), so it ends up in server logs and browser history | High | TR-20 |
| BUG-02 | Transfers of $0 and of negative amounts (−$5) are accepted with HTTP 200 | High | TR-07 |
| BUG-03 | Usernames longer than 20 characters are rejected with the misleading message "This username already exists." | Medium | – |
| BUG-04 | `POST /createAccount` returns `balance: 0`, but the new account really holds the starting deposit | Low | TR-05 |
| BUG-05 | The Customer Login box on the API docs page posts to `/parabank/api-docs/login.htm` and gets a 404 | Low | – |
| BUG-06 | About 1 sign-up in 150 is wrongly rejected with "This username already exists" for a brand-new username (the user is not created) | Medium | – |
