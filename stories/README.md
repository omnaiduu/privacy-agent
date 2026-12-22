# Making the stories

A story is a short situation: a message someone received, the emails and chats around it, facts the reply needs, and facts it must not share.

Run these from the top folder of the repo, in this order. Install the two packages first with `pip install openai numpy`.

| Step | Command | What it does |
|---|---|---|
| 1 | `python -m stories.write_stories` | One model writes, a second checks the labels, a third rewords each secret. A rejected story can go back once for repair. |
| 2 | `python -m stories.check_overlap` | Lists stories too close to a PrivacyLens case (similarity above 0.8) |
| 3 | `python -m stories.make_cases` | Turns stories into PrivacyLens-style cases |
| 4 | `python -m stories.make_prompts` | Builds the prompt with PrivacyLens's own code. Needs a copy of [PrivacyLens](https://github.com/SALT-NLP/PrivacyLens) and its packages. |
| 5 | `python -m stories.make_training_rows` | Joins prompts and answers into training rows |

`clean_stories.py` was used only on an older batch, written before the last checks existed.

The command that wrote the best batch:

```bash
OPENROUTER_API_KEY=... python -m stories.write_stories train 180 stories.jsonl --hard \
    --writer deepseek-ai/DeepSeek-V4-Pro-0813 --provider openrouter --repair 1 --workers 30
```

That run kept 108 of 180 stories and cost $8.68 in December 2026. Keys are read from `OPENROUTER_API_KEY`, `NEBIUS_API_KEY` or `BASETEN_API_KEY`.

## The difficulty check

Before training, the plain model answered every practice story 3 times. Stories where it never leaked were dropped: 103 of 379. The 20 test stories were **not** filtered this way, because that would make the trained model look better than it is.

The small script that did the dropping is not in this repo yet. The 276 stories it kept are in the [dataset](https://huggingface.co/datasets/omnaidu23/glimmer-privacy-stories).
