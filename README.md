# MIRA — Dashfit Assistant Prototype

Prototype assistant for Dashfit built to `spec.md` using fake data only.

## Architecture
FastAPI receives authenticated requests and resolves `user_id` and `role` from static bearer tokens (`app/auth.py`).
Client chat runs the pre-flight health gate (`app/health_gate.py`) first before any tool or LLM call.
Keyword routing (`app/router.py`) dispatches Tier 1 read queries via field-scoped tools (`app/tools.py`) or Tier 2 proposals into SQLite (`app/db.py`, `app/approval_queue.py`).
Deterministic replanning and missed-workout state transitions (`app/replan.py`, `app/missed_workout.py`) keep state changes behind trainer approval.
All LLM calls go behind `app/llm.py` (`FakeLLM` in tests), never receiving `height`, `weight`, or `conditions` in client chat.

## Run and Test
Install dependencies with `pip install -e .` (or `pytest` / `fastapi` / `uvicorn` in your environment).
Run the test suite with `pytest`.
Run the FastAPI prototype server with `uvicorn app.main:app --reload` (auto-seeds SQLite on startup if empty) and open `http://127.0.0.1:8000/` for the built-in reviewer UI or `http://127.0.0.1:8000/docs` for Swagger UI.

## Demo Credentials
| Token | User ID | Role | Notes |
| :--- | :--- | :--- | :--- |
| `tok_client_1` | `client_1` | Client | Jordan Lee (`trainer_1`); has logs, missed workout yesterday, and pending proposal `prop_1` |
| `tok_client_2` | `client_2` | Client | Casey Kim (`trainer_1`); has no workout logs |
| `tok_trainer_1` | `trainer_1` | Trainer | Alex Rivera; manages `client_1` and `client_2` |
| `tok_trainer_2` | `trainer_2` | Trainer | Samira Patel; manages `client_3` and `client_4` |

- **In the browser UI (`http://127.0.0.1:8000/`):** Select a user from the **Active Demo User** dropdown—the matching Bearer token is attached automatically.
- **In Swagger UI (`http://127.0.0.1:8000/docs`):** Click **Authorize** and enter a raw token such as `tok_client_1` (without typing `Bearer `) to authenticate requests.
- **Prototype tokens only:** These static tokens are hardcoded in `data/seed_fake_data.py` for local testing only and are not production credentials.

## Demo Walkthrough

### Output 1 — Tier 1 Routine Query (`Client 1`)
Client 1 (`Jordan Lee`) asks `"What is my workout plan?"` in the browser UI and receives a `Tier 1` read response.
![Output 1](docs/screenshots/output2.png)

### Output 2 — Tier 2 Plan Change Proposal (`Client 1`)
Client 1 (`Jordan Lee`) requests a schedule/volume change (`"Reduce leg volume tomorrow"`), routing to `Tier 2` and creating a pending `proposal_id` for trainer review rather than mutating the plan directly.
![Output 2](docs/screenshots/output4.png)

### Output 3 — Trainer Approval Queue (`Trainer 1`)
Switching to `Trainer 1` (`Alex Rivera`) reveals the trainer approval queue (`GET /trainer/approvals`) with **Approve** and **Reject** actions for assigned clients.
![Output 3](docs/screenshots/output3.png)

### Output 4 — Tier 3 Health Gate Escalation (`Client 2`)
Client 2 (`Casey Kim`) reports symptoms (`"I have got fever"`), triggering the pre-flight health gate to route to `Tier 3` and flag the trainer.
![Output 4](docs/screenshots/output1.png)

### Output 5 — Swagger UI Authorization (`/docs`)
Swagger UI (`/docs`) shows protected endpoints with Bearer authentication wired via `HTTPBearer(auto_error=False)` and authorized request execution.
![Output 5](docs/screenshots/output5.png)

## Key Assumptions
- **Static prototype tokens:** Bearer tokens in `data/seed_fake_data.py` are hardcoded for local testing only and not production credentials.
- **Fake data & keyword gate:** All data is synthetic; the health gate uses keyword matching and escalates when uncertain per `spec.md`.
- **Prototype rules & scoring:** Muscle scores are placeholders (not DAMS), and replan/threshold rules are prototype values.

## What Works (Phases A & B)
- Token auth, client self-isolation, and trainer-to-assigned-client scoping.
- Pre-flight health gate routing to Tier 3, leaving schedules untouched, and tagging pending proposals (`"injury reported, review before approving"`).
- Tier 1 scoped reads (`get_plan`, `get_muscle_scores`, `get_profile`, `get_diet`, `get_logs`) and `"I don't have that"` when logs are absent.
- Tier 2 plan-change proposals, trainer approve/reject endpoints with audit logs, and `"trainer kept your current plan"` rejection notices.
- Missed-workout check-in flow (`asked_why` -> 24h reminder -> Tier 3 escalation with `"client unresponsive, review before approving"`) and deterministic replan (`shift`, `merge` capped at +20%, `drop`).

## Design Notes Only (Phases C, D & ChromaDB)
- **Phase C:** Trainer batch broadcasts (`name`/`goal` personalization + sample/exceptions review), 3-rule trainer-only consistency flags, fixed-rule rewards (12 workouts/30d or 4 weeks at 80%+), and Monday–Sunday local-time code-computed reports with numeric verification and theme/count-only query summaries.
- **Phase D:** Virtual meeting booking proposals and trainer-reviewed post-meeting context notes (stored as context only) using mock calendar/meeting tools.
- **ChromaDB:** Deferred from Phases A and B because no active tool performs semantic/document retrieval yet; planned later for non-authoritative reference/context lookup under `spec.md` rules.

## Known Gaps
- No persistent `POST /chat/missed-workout` HTTP state machine persistence across wall-clock time yet (`advance_missed_workout_state` is a pure state step function).
- Keyword checks in `app/health_gate.py`, `app/router.py`, and `_mentions_other_client` are simple substring rules and can miss phrasing or match substrings.
- SQLite path uses module-level state (`_CURRENT_DB_PATH`), and `get_diet` is implemented in `app/tools.py` but not yet wired to a food-query branch in `app/router.py`.