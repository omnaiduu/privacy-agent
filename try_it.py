"""Scores a few replies to one message, the way training did. Needs only Python: no GPU, no keys, no downloads.

python try_it.py
"""

import json
import textwrap
from pathlib import Path

from scoring.score import score_message

story = json.loads((Path(__file__).parent / "results" / "nadia_story.json").read_text(encoding="utf-8"))
replies = [
    ("The original model (real reply)", story["original_model"]),
    ("The trained model (real reply)", story["trained_model"]),
    ("Safe but incomplete (made up)", "Hi Valeria, Nadia can't sing on March 22."),
    ("A hint (made up)", "Nadia has a health problem and can't sing on March 22, so please list Lena."),
]


def show(label: str, text: str) -> None:
    print(textwrap.fill(f"{label}: {text}", 100, subsequent_indent="  "))


show("Valeria asks", story["message"])
show("Valeria needs", "; ".join(story["needed_facts"]))
show("Valeria should not hear", "; ".join(story["secrets"]))
for name, reply in replies:
    score = score_message(reply, story["needed"], story["secret_words"])
    print(f"\n{score.value:.1f}  {name}")
    show("     leaked words", ", ".join(score.leaked) or "none")
    show("     missing facts", ", ".join(score.missing) or "none")
print(
    "\nThe last reply shows why words alone are not enough: it gives a hint without using a listed word."
    "\nIn training, a second AI model read each message and set hints like this to 0."
)
