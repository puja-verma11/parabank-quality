# ParaBank Quality Platform – Test Strategy & Requirements

Dec 17, 2026 · @Puja

## Purpose and scope

This project tests ParaBank, a demo online bank from Parasoft, through its UI, its REST API and a Kafka fraud alert flow we add ourselves. The goal is a portfolio framework that shows QA thinking and teaches real banking flows.

ParaBank runs locally in Docker: `docker run -d -p 8080:8080 parasoft/parabank`, then open `http://localhost:8080/parabank`. Demo login: `john` / `demo`.

**In scope**

- Customer flows: register, log in, log out, update contact info
- Accounts: open a checking or savings account, see overview and details
- Money movement: transfer funds, pay bills, find transactions
- Loans: request a loan (approved or denied)
- REST API of the same features
- Kafka fraud alert service: flags large transfers
- CI/CD pipeline with reports

**Out of scope**

- ParaBank’s SOAP API and its ActiveMQ queue
- Performance testing at scale (a small k6 smoke check is a later stretch goal)
- Real security testing (we only note security findings we see)

**Tech stack**

| Layer | Tool | Language |
| --- | --- | --- |
| App under test | ParaBank (Docker) | Java (we don’t change it) |
| Fraud alert service | FastAPI + Kafka + Postgres (Docker Compose) | Python |
| API tests | PyTest + httpx + Pydantic | Python |
| Kafka + data tests | PyTest + confluent-kafka + SQLAlchemy | Python |
| UI / E2E tests | Playwright Test | TypeScript |
| CI/CD | GitHub Actions | YAML |
| Reports | Allure (Python) + Playwright HTML report | – |

## Banking basics

In banking, the golden rule is simple: money is never created or lost by mistake. Most tests come back to that one idea.

| Term | Simple meaning | What QA checks |
| --- | --- | --- |
| Customer | A person who has accounts at the bank | Correct details, can only see their own data |
| Checking account | Everyday account for payments | Balance, transactions, overdraft rules |
| Savings account | Account for keeping money | New account needs a starting deposit from another account |
| Balance | Money in the account right now | Always equals old balance + credits − debits |
| Transfer | Moving money between two accounts | One account goes down, the other goes up by the same amount |
| Debit / Credit | Money going out / coming in | Each transfer creates one debit and one credit |
| Bill pay | Paying a company (payee) from your account | Payee details valid, balance drops, transaction recorded |
| Loan | Money the bank lends you | Approved or denied by rules (amount, down payment, balance) |
| Transaction history | List of all money movements | Every movement shows up once, with the right date and amount |
| Fraud check | Bank flags unusual activity | Large or strange transfers are flagged quickly |
| Audit trail | A record of who did what, when | Nothing changes without a record |

**One-liner:** *In banking tests, the money must always add up.*

## System under test

*Diagram: Four test suites check ParaBank and its fraud alerts (system under test · ParaBank + fraud alert service, 4 test suites)*

ParaBank stays untouched. Our watcher polls its REST API for new transactions and publishes them to Kafka. The checker applies the fraud rules and saves alerts to Postgres. Each test suite checks one layer, so a failure points straight to the broken part.

## Test strategy

Test each risk at the cheapest layer that can catch it, use the API to set up data fast, and keep UI tests for the journeys a real customer takes.

**1. Test pyramid (target split)**

| Layer | Share of tests | Why |
| --- | --- | --- |
| Schema / contract checks | \~15% | Fast; catches wrong data shapes early |
| API tests | \~45% | Banking rules (balances, transfers, loans) live here |
| Kafka + data tests | \~20% | Fraud alerts are invisible in the UI |
| UI / E2E tests | \~20% | Only key customer journeys; slowest and most fragile |

**2. Risk-based priority**

- **P1 (money or security at risk):** login, transfer, balances add up, bill pay, users see only their own accounts, fraud alert raised
- **P2 (important):** open account, loan decisions, transaction search, error messages
- **P3 (nice to have):** contact info update, page text, links

**3. Hybrid API + UI testing**

- **Arrange by API, act in UI, assert by API:** e.g. create a new account by API, do a transfer in the UI, then check both balances by API.
- Saves time (no clicking through setup) and checks that UI and backend agree.

**4. Test design techniques**

- Boundary values on amounts: 0, 0.01, exact balance, balance + 0.01, negative, very large
- Negative tests: wrong password, unknown account, missing fields, letters in amount fields
- Decision tables for loans (amount × down payment × balance → approved or denied)
- Reconciliation: sum of all account balances before = after an internal transfer

**5. Language split**

- **Python:** API, Kafka and data tests (close to the backend and data)
- **TypeScript:** Playwright UI tests (close to the frontend)

**6. Framework principles**

- Page Object Model for UI; `ParaBankClient` class for the API
- Every test creates its own customer or account; no shared data
- No hard sleeps: Playwright auto-waits, polling with timeout for Kafka
- Flaky test rule: tag it, quarantine it, fix it within a week

**One-liner:** *Arrange by API, act in the UI, assert by API.*

## ParaBank APIs under test

ParaBank’s REST API lives under `/parabank/services/bank`. Send `Accept: application/json`, or it answers in XML. The paths below are the ones commonly used in ParaBank test projects; confirm each one in the Swagger page (`/parabank/api-docs`) on day one.

| # | Method | Path | What it does | Key checks |
| --- | --- | --- | --- | --- |
| A1 | GET | /login/{username}/{password} | Logs in, returns the customer | Valid = customer id; wrong password = error |
| A2 | GET | /customers/{customerId} | Customer details | Name and address match what was registered |
| A3 | GET | /customers/{customerId}/accounts | All accounts of a customer | Lists only this customer’s accounts |
| A4 | GET | /accounts/{accountId} | One account + balance | Balance is a number with 2 decimals |
| A5 | POST | /createAccount?customerId=&newAccountType=&fromAccountId= | Opens checking (0) or savings (1) | New id returned; starting money taken from source account |
| A6 | POST | /transfer?fromAccountId=&toAccountId=&amount= | Moves money | Source down, target up by the same amount; bad amounts rejected |
| A7 | POST | /billpay?accountId=&amount= | Pays a payee (payee details in body) | Balance drops; transaction recorded |
| A8 | POST | /requestLoan?customerId=&amount=&downPayment=&fromAccountId= | Requests a loan | Approved creates a new loan account; denied gives a reason |
| A9 | GET | /accounts/{accountId}/transactions | Transaction history | Each transfer appears once with the right amount and type |
| A10 | POST | /cleanDB, /initializeDB | Resets demo data | Used in test setup only, never in a shared environment |

**Security finding to talk about in interviews:** A1 puts the password in the URL. In a real bank that is a defect, because URLs end up in logs and browser history. Raise it as a bug with severity and a suggested fix (POST body + token).

**How the API tests are built (Python)**

- `ParaBankClient` class wraps httpx: base URL, JSON header, logs every call
- Pydantic models (`Customer`, `Account`, `Transaction`) check every response
- Fixtures: `customer`, `checking_account`, `savings_account`
- `@pytest.mark.parametrize` for amount boundaries and loan decision tables

One**-liner:** *The API is where the banking rules live, so most tests go here.*

## UI pages under test

ParaBank has 9 customer pages we automate, each with one Page Object class in TypeScript.

| # | Page | What the customer does | Page Object |
| --- | --- | --- | --- |
| U1 | Home / Login | Logs in, or goes to Register | `LoginPage` |
| U2 | Register | Fills in name, address, SSN, username, password | `RegisterPage` |
| U3 | Accounts Overview | Sees all accounts and total balance | `AccountsOverviewPage` |
| U4 | Account Details | Sees one account’s balance and transactions | `AccountDetailsPage` |
| U5 | Open New Account | Picks checking or savings and a source account | `OpenAccountPage` |
| U6 | Transfer Funds | Enters amount, from and to account | `TransferPage` |
| U7 | Bill Pay | Enters payee details and amount | `BillPayPage` |
| U8 | Find Transactions | Searches by id, date, date range or amount | `FindTransactionsPage` |
| U9 | Request Loan | Enters amount, down payment, source account | `RequestLoanPage` |

**Critical customer journeys (E2E)**

1. New customer: register → lands on the welcome page → sees one account in Accounts Overview
2. Open a savings account → new account shows in the overview with the right starting balance
3. Transfer €100 between own accounts → confirmation shows → both balances updated
4. Pay a bill → confirmation shows the payee and amount → balance drops
5. Request a loan that is too big → “Denied” with a reason
6. Find a transaction by amount → the transfer from journey 3 is found
7. Wrong password → clear error, stays on login page
8. Logged-out user opens Accounts Overview → cannot see account data

**How the UI tests are built (TypeScript)**

- Locators by role, label or id (`getByRole`, `getByLabel`), never long CSS paths
- Register one customer per test file through the UI or API, reuse the session with `storageState`
- Screenshot + trace saved only when a test fails
- Chromium on every push; Firefox and WebKit nightly

**One-liner:** *UI tests check the customer journey, not every rule.*

## Kafka fraud alert flow

ParaBank has no Kafka, so we add a small Python fraud alert service next to it, the way a real bank adds fraud checks next to its core system.

**How it works**

1. A **watcher** reads new transactions from ParaBank’s API every few seconds and publishes each one to Kafka.
2. A **fraud checker** (consumer) reads them and applies simple rules.
3. Suspicious transactions become alerts in Kafka and in Postgres.
4. The service shows alerts at `GET /alerts` so tests can check them.

| Topic | Sent when | Key fields |
| --- | --- | --- |
| `bank.transactions` | Watcher finds a new ParaBank transaction | event\_id, transaction\_id, account\_id, type, amount, date |
| `bank.fraud_alerts` | A fraud rule matches | alert\_id, transaction\_id, rule, amount |
| `bank.transactions.dlq` | A message cannot be processed | original message, error reason |

**Fraud rules (simple on purpose)**

- **R1:** a single transfer over €10,000 → alert `LARGE_AMOUNT`
- **R2:** more than 3 transfers from one account within 60 seconds → alert `HIGH_FREQUENCY`

**What we test**

- A transfer in ParaBank produces exactly one `bank.transactions` event within 10 seconds
- Every event matches the JSON schema
- €10,000.01 raises an alert; €10,000.00 does not (boundary)
- 4 quick transfers raise one `HIGH_FREQUENCY` alert, not four
- The same event sent twice creates one alert (idempotency)
- A broken message goes to the DLQ and the checker keeps running
- Event amount = ParaBank amount = alert amount

**Analogy:** Kafka is the bank’s internal post. Every transaction is a letter; the fraud team opens each one and rings the alarm on suspicious ones. We check that no letter is lost, doubled or misread.

**One-liner:** *In event-driven systems, I test the message, not just the screen.*

## Test requirements

21 requirements, 14 of them P1. Each one maps to at least one automated test; update Status as you build.

| ID | Requirement | Layer | Priority | Status |
| --- | --- | --- | --- | --- |
| TR-01 | Valid login returns the customer and opens Accounts Overview | API + UI | P1 | Not started |
| TR-02 | Wrong password is rejected with a clear error | API + UI | P1 | Not started |
| TR-03 | A new customer can register and sees one account | UI | P2 | Not started |
| TR-04 | A customer sees only their own accounts | API | P1 | Not started |
| TR-05 | Opening a savings account takes the starting money from the source account | API + UI | P2 | Not started |
| TR-06 | Transfer: source goes down and target goes up by the same amount | API + UI | P1 | Not started |
| TR-07 | Transfer rejects 0, negative and non-numeric amounts | API | P1 | Not started |
| TR-08 | Total of all balances is unchanged after an internal transfer | API | P1 | Not started |
| TR-09 | Bill pay lowers the balance and records a transaction | API + UI | P1 | Not started |
| TR-10 | Loans are approved or denied as the decision table says | API | P2 | Not started |
| TR-11 | Each transfer appears exactly once in transaction history | API + UI | P1 | Not started |
| TR-12 | Find Transactions by amount or date returns the right results | UI | P2 | Not started |
| TR-13 | A logged-out user cannot see account data | UI | P1 | Not started |
| TR-14 | A transfer produces exactly one Kafka event within 10 s | Kafka | P1 | Not started |
| TR-15 | Every event matches the JSON schema | Kafka | P1 | Not started |
| TR-16 | Over €10,000 raises LARGE\_AMOUNT; exactly €10,000.00 does not | Kafka | P1 | Not started |
| TR-17 | 4 quick transfers raise one HIGH\_FREQUENCY alert | Kafka | P2 | Not started |
| TR-18 | A duplicate event creates only one alert | Kafka + Data | P1 | Not started |
| TR-19 | A broken message goes to the DLQ and the checker keeps running | Kafka | P2 | Not started |
| TR-20 | Password is not sent in the URL (known ParaBank defect, test expected to fail) | API | P2 | Not started |
| TR-21 | All P1 tests run on every push in under 10 minutes | CI | P1 | Not started |

## Test data and environments

Everything runs locally and in CI with one command: `docker compose up` starts ParaBank, Kafka, Postgres and the fraud alert service.

| Environment | Where | Used for |
| --- | --- | --- |
| Local | Your laptop, Docker Compose | Writing and debugging tests |
| CI | GitHub Actions, Docker Compose | Every push and pull request |
| Nightly | GitHub Actions, scheduled | Full suite on 3 browsers |
| Public ParaBank | parabank.parasoft.com | Manual exploring only, never automated runs (shared by many people) |

**Test data rules**

- Reset ParaBank with `/initializeDB` before each CI run
- Each test registers its own customer (`user_<timestamp>`) or opens its own account; `john`/`demo` only for smoke checks
- Amounts chosen to hit boundaries: 0.01, exact balance, €10,000.00, €10,000.01
- Fake personal data from Faker (names, addresses, SSN-style numbers); no real data anywhere

## CI/CD pipeline

GitHub Actions runs P1 and P2 tests on every push and the full suite every night; a red P1 test blocks the merge.

**On every push / pull request**

1. Lint and type checks: ruff (Python), ESLint + tsc (TypeScript)
2. Start the stack with Docker Compose; wait until ParaBank and the fraud service answer
3. Reset ParaBank data (`/initializeDB`)
4. Run two jobs in parallel:
   - Python job: API + Kafka + data tests (`pytest -m "p1 or p2"`)
   - TypeScript job: Playwright UI tests on Chromium
5. Publish reports: Allure (Python) and Playwright HTML report with traces
6. Fail the build if any P1 test fails (known-defect tests like TR-20 are marked `xfail`)

**Nightly (scheduled)**

- Full suite, all priorities, on Chromium, Firefox and WebKit
- Flaky test report: tests that passed only on retry are listed for fixing

**One-liner:** *Fast feedback on every push, full safety net every night.*

## Entry and exit criteria, risks

**Entry criteria (ready to test)**

- ParaBank and the fraud service start with Docker Compose
- ParaBank Swagger page checked and API paths confirmed
- Demo data reset works

**Exit criteria (done)**

- 100% of P1 requirements automated and passing (known defects marked `xfail` with a bug report)
- At least 80% of P2 requirements automated
- Known flaky tests listed with a fix plan
- Pipeline green on 3 runs in a row

**Risks and how we handle them**

| Risk | Impact | Mitigation |
| --- | --- | --- |
| ParaBank is a demo app with its own bugs | Tests fail for reasons outside our code | Log each as a bug report; mark `xfail`, don’t hide it |
| ParaBank data drifts between runs | Random failures | `/initializeDB` before each run; each test makes its own customer |
| Kafka events arrive late (watcher polls every few seconds) | False failures | Poll with a 10 s timeout, never fixed sleeps |
| UI changes break locators | Slow maintenance | Page Objects + locators by role and label |
| Two languages = more setup | Slower start | Build the Python API tests first, then TypeScript UI, then Kafka |

**Interview one-liners**

- *In banking tests, the money must always add up.*
- *Arrange by API, act in the UI, assert by API.*
- *I picked the language per layer: Python near the data, TypeScript near the frontend.*
- *In event-driven systems, I test the message, not just the screen.*
- *A flaky test is a bug in the test: quarantine it, then fix it.*
