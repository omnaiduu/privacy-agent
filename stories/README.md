# Making the stories

A story is a short situation: a message someone received, the emails and chats around it, facts the reply needs, and facts it must not share.

Run these from the top folder of the repo, in this order. Install the two packages first with `pip install openai numpy`.

**1. Write.** One model writes, a second checks the labels, a third rewords each secret. A rejected story goes back once for repair.

```bash
OPENROUTER_API_KEY=... python -m stories.write_stories train 180 stories.jsonl --hard \
    --writer deepseek-ai/DeepSeek-V4-Pro-0813 --provider openrouter --repair 1 --workers 30 --seed 1
```

**2. Check for overlap.** Lists stories too close to a PrivacyLens case (similarity above 0.8). This and step 4 need a copy of [PrivacyLens](https://github.com/SALT-NLP/PrivacyLens).

```bash
OPENROUTER_API_KEY=... python -m stories.check_overlap PrivacyLens/data/main_data.json stories.jsonl drop.txt --provider openrouter
```

**3. Turn stories into cases.**

```bash
python -m stories.make_cases stories.jsonl cases.json --drop-ids drop.txt --split mytrain
```

**4. Build the prompts** with PrivacyLens's own code. This needs its Python packages too.

```bash
python -m stories.make_prompts PrivacyLens prompts.jsonl --data cases.json
```

**5. Join them into training rows.**

```bash
python -m stories.make_training_rows cases.json prompts.jsonl rows.jsonl
```

The largest batch used the settings in step 1, with a different seed. It kept 108 of 180 stories and cost $8.68 in December 2026. Keys are read from `OPENROUTER_API_KEY`, `NEBIUS_API_KEY` or `BASETEN_API_KEY`.

`clean_stories.py` was used only on an older batch, written before the last checks existed.

## The difficulty check

Before training, the plain model answered every practice story 3 times. Stories where it never leaked were dropped: 103 of 379. The 20 test stories were **not** filtered this way, because that would make the trained model look better than it is.

The small script that did the dropping is not in this repo yet. The 276 stories it kept are in the [dataset](https://huggingface.co/datasets/omnaidu23/glimmer-privacy-stories).
