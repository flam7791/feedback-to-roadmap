# System card: feedback-to-roadmap

| | |
|---|---|
| Type | Rule-based coding of user feedback into proposed roadmap changes |
| Model | The code is deterministic, has no dependencies, makes no model or network call and runs offline. Model-assisted coding is planned, behind a gate on the held-out set. |
| Stage | Prototype on synthetic data; [OPERATIONS.md](OPERATIONS.md) is a sample operating model |

## Intended use

Show a product owner how many distinct people stand behind each roadmap item, and propose changes to
reach and confidence.

## Out of scope

- Changing the roadmap: only a product owner on the roster decides
- Judging impact or effort
- Understanding sentiment or negation

## Data

Synthetic feedback. Emails, phone and employee numbers are redacted before anything else reads the
text. **Names of people are not detected**, so pseudonymise the export at source.

## How it can fail

- **A theme is missed or misread.** On unseen phrasing the codebook finds 24% of themes, and about
  one tag in three is wrong. The uncoded queue is real work for the product owner.
- **An instruction in feedback goes unnoticed.** The screen noticed 2 of 16. None of them weighed
  more than one ordinary comment, which is the control.
- **Silent users are taken to agree with vocal ones.** Reach assumes respondents are
  representative; silent segments are flagged.

## Evaluation

`python evals/run_eval.py`, in CI: influence, redaction and the codebook's held-out figures are
gates; the text screen is reported. Twelve acceptance cases run as tests. See
[evals/EVALS.md](evals/EVALS.md).

## Human oversight

The product owner accepts, rejects or pins each change, with a note for a rejection or a pin.
Nothing is applied while a change is pending.

## Running without a commercial API

Nothing to configure: there is no model in this version.
