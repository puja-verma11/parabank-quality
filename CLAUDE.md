# ParaBank Quality Platform

QA automation portfolio project testing ParaBank (demo bank).

## Setup
- ParaBank runs in Docker on port 8081 (Airflow uses 8080):
  docker run -d --name parabank -p 8081:8080 parasoft/parabank
- Python via uv (3.12). Run tests: uv run pytest tests-python -v
- Base URL is set by env var PARABANK_URL

## Structure
- tests-python/api: API tests (PyTest + httpx + Pydantic)
- tests-python/kafka, tests-python/data: later
- tests-ui-ts: Playwright UI tests (TypeScript), later

## Rules
- Tag tests with requirement IDs (TR-01 ... TR-21)
- Each test creates its own data; no hard sleeps
- Look at the real API response before writing asserts
- Keep code simple and readable; explain changes in plain English



## Strategy
The full test strategy and requirements (TR-01 ... TR-21) are in docs/test-strategy.md.
Read it before writing new tests.