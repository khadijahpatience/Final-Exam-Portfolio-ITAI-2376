
# Number Coach

**Submission** — Individual  
**Sole participant and submitter** — Khadijah Patience  
**Course** — ITAI2376 · Interactive Learning Companion

Number Coach is a local, command-driven arithmetic tutor. It generates practice
problems, retrieves hints, grades answers, and adapts difficulty from saved
feedback. Its planner recognizes a small set of English commands.

## Run locally

Use Python 3.10+ in the extracted directory. The requirements file documents the
standard-library-only dependency policy.

    python coach.py --seed 7 --profile progress.json
    python -m unittest -v

Type `practice addition`, `practice subtraction`, or `practice multiplication`.
Enter an integer answer, or use `hint`, `next`, `progress`, `help`, or `quit`.
`next` replaces the current exercise without grading it. Leave out the seed for
a varied exercise sequence. Select a separate profile path for each learner and
use one running session per profile.

## Run in Colab

Upload and unzip the source archive in a notebook session, then change to the
directory containing coach.py. Run `!python -m unittest -v`. For interactive
notebook practice, initialize a coach in a cell and send one command at a time:

    from pathlib import Path
    from random import Random
    from coach import Coach
    tutor = Coach(Path("progress.json"), Random(7))
    print(tutor.respond("practice addition"))

Use further cells with `print(tutor.respond("your command"))`. Colab storage is
temporary. Download progress.json if you want to resume later. No cloud
credentials, API keys, packages, or GPU are required.

## Design

The planner validates and normalizes bounded text, then selects a local action.
Decimal calculates the correct answer from trusted generated operands. SQLite
returns topic-specific hints from the bundled SQL catalog using a parameterized
lookup. When hint retrieval fails the learner gets a generic hint. Calculator
failure leaves the exercise open for retry. User text is never sent to a shell,
a network endpoint, or a SQL script.

Each topic has three level scores. Correct unassisted answers earn +1, correct
assisted answers earn 0, and wrong answers earn -1. Scores are clamped to [-2, 2].
The policy practices the first level below +2, or stays at the highest level
when all have reached +2. It recovers from an unreadable profile and retains
in-session scores when saving fails. A display explains the level and reward.

The brief contains two inconsistent pairs of due dates.

