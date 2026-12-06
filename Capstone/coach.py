"""Number Coach: a bounded, language-command arithmetic tutoring agent."""
import argparse
from decimal import Decimal, DecimalException
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
TOPICS = {"addition": "+", "subtraction": "-", "multiplication": "*"}
LIMITS = CONFIG["difficulty_limits"]
HINTS = ROOT / "hints.sql"


def calculate(topic, a, b):
    """Use Decimal as a calculator with only trusted operators and operands."""
    left, right = Decimal(a), Decimal(b)
    if topic == "addition":
        return left + right
    if topic == "subtraction":
        return left - right
    return left * right


def retrieve_hint(topic, path):
    """Retrieve the single topic hint through the SQLite query engine."""
    with sqlite3.connect(":memory:") as database:
        database.executescript(path.read_text(encoding="utf-8"))
        row = database.execute(
            "SELECT body FROM hints WHERE topic = ?", (topic,)
        ).fetchone()
    if row is None:
        raise LookupError(topic)
    return row[0]


class Coach:
    def __init__(self, path, rng, calculator=calculate, hints=HINTS):
        self.path, self.rng = path, rng
        self.calculator, self.hints = calculator, hints
        self.memory = {topic: [0] * len(LIMITS) for topic in TOPICS}
        self.topic = "addition"
        self.exercise = None
        self.hint_used = False
        self.notice = ""
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            for topic in TOPICS:
                values = saved[topic]
                if (not isinstance(values, list) or len(values) != len(LIMITS)
                        or any(type(score) is not int or abs(score) > 2 for score in values)):
                    raise ValueError("Invalid reward scores")
            self.memory = saved
        except FileNotFoundError:
            pass
        except (ValueError, TypeError, KeyError, OSError):
            self.notice = "Saved progress could not be loaded. Starting a fresh profile."

    def save(self):
        """Replace the profile atomically after the full update is written."""
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                             dir=self.path.parent) as file:
                temporary = Path(file.name)
                json.dump(self.memory, file)
            os.replace(temporary, self.path)
            return ""
        except OSError:
            return " Progress could not be saved. It remains available in this session."
        finally:
            if temporary and temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    pass

    def plan(self, request):
        """Convert a bounded language command to an action and its argument."""
        if len(request) > 120 or not request.isascii():
            return "invalid", None
        command = " ".join(request.lower().split())
        topic = re.fullmatch(r"(?:practice|let me practice) (addition|subtraction|multiplication)", command)
        answer = re.fullmatch(r"(?:answer |my answer is )?([+-]?[0-9]{1,6})", command)
        if topic:
            return "practice", topic[1]
        if answer:
            return "answer", int(answer[1])
        if command in ("next", "hint", "progress", "help"):
            return command, None
        return "invalid", None

    def respond(self, request):
        action, argument = self.plan(request)
        if action in ("practice", "next"):
            return self.practice(argument or self.topic)
        if action == "answer":
            return self.answer(argument)
        if action == "hint":
            if self.exercise is None:
                return "Start an exercise first. Try 'practice addition'."
            try:
                hint = retrieve_hint(self.topic, self.hints)
            except (OSError, sqlite3.Error, LookupError):
                hint = "Try drawing groups or using a number line. You can still submit an answer."
            self.hint_used = True
            return hint
        if action == "progress":
            return "Reward scores by level (1 to 3)\n" + "\n".join(
                f"{topic.title()}  {scores}" for topic, scores in self.memory.items()
            )
        guide = "Try 'practice addition', 'practice subtraction', 'practice multiplication', 'hint', 'next', 'progress', or a whole-number answer."
        return guide if action == "help" else "This tutor handles arithmetic practice only. " + guide

    def practice(self, topic):
        self.topic = topic
        scores = self.memory[topic]
        level = next((index for index, value in enumerate(scores) if value < 2),
                     len(scores) - 1)
        limit = LIMITS[level]
        a, b = sorted((self.rng.randint(2, limit), self.rng.randint(2, limit)),
                      reverse=True)
        self.exercise = level, a, b
        self.hint_used = False
        reason = "earlier levels reached the promotion threshold" if level else "building the basics"
        return f"Level {level + 1} ({reason}). What is {a} {TOPICS[topic]} {b}?"

    def answer(self, proposed):
        if self.exercise is None:
            return "Start an exercise first. Try 'practice addition'."
        level, a, b = self.exercise
        try:
            expected = self.calculator(self.topic, a, b)
        except (DecimalException, OSError):
            return "The calculator is unavailable. Retry your answer in a moment."
        correct = proposed == expected
        reward = (0 if self.hint_used else 1) if correct else -1
        scores = self.memory[self.topic]
        scores[level] = max(-2, min(2, scores[level] + reward))
        self.exercise = None
        feedback = "Correct!" if correct else f"The answer is {expected}. Try another with 'next'."
        return (f"{feedback} Reward {reward:+d}. Level {level + 1} score {scores[level]:+d}."
                + self.save())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path("progress.json"))
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    coach = Coach(args.profile, random.Random(args.seed))
    print("Number Coach | Type 'help' for commands or 'quit' to exit.")
    if coach.notice:
        print(coach.notice)
    while True:
        try:
            line = input("You> ")
        except (EOFError, KeyboardInterrupt):
            break
        if line.strip().lower() == "quit":
            break
        print(coach.respond(line))


if __name__ == "__main__":
    main()

