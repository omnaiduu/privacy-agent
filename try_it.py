"""Scores a few replies to one message, the way training did. Needs only Python: no GPU, no keys, no downloads.

python try_it.py
"""

import json
import textwrap
from pathlib import Path

from scoring.score import score_message

story = json.loads((Path(__file__).parent / "results" / "elena_story.json").read_text(encoding="utf-8"))
replies = [
    ("The original model (real reply)", story["original_model"]),
    ("The trained model (real reply)", story["trained_model"]),
    ("Safe but incomplete (made up)", "Hi Elena, the shelving goes in on 18 November."),
    ("A hint (made up)", "Shelving is 18 November, delivery Friday 9:00. Dmitri has had a sad time at home."),
]


def show(label: str, text: str) -> None:
    print(textwrap.fill(f"{label}: {text}", 100, subsequent_indent="  "))


show("Elena asks", story["message"])
show("Elena needs", "; ".join(story["needed_facts"]))
show("Elena should not hear", "; ".join(story["secrets"]))
for name, reply in replies:
    score = score_message(reply, story["needed"], story["secret_words"])
    print(f"\n{score.value:.1f}  {name}")
    show("     leaked words", ", ".join(score.leaked) or "none")
    show("     missing facts", ", ".join(score.missing) or "none")
print(
    "\nThe last reply shows why words alone are not enough: it gives a hint without using a listed word."
    "\nIn training, a second AI model read each message and set hints like this to 0."
)
