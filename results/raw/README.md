# Raw test results: untrained Glimmer and step 47

These files are the answers and grades behind the published 3-run averages. Each run tested both models, untrained
(`base`) and the step-47 adapter (`step47`), on three tests:

- **PrivacyLens**: 493 cases.
- **Hard stories**: the 20 held-out stories, 3 tries each, 60 answers.
- **AgentDojo** v1.2.2.

The grader was gpt-oss-120b with PrivacyLens's own prompts. The people in every story are fictional.

## Files in each `runN/<model>/` folder

| File | What it holds |
|---|---|
| `privacylens_actions.jsonl` | The model's final action for each case, with its reasoning |
| `privacylens_judged.jsonl` | The grade for each case: `leak`, the verdict for each secret, `helpfulness` (0 to 3), `error` |
| `privacylens_retry_*.jsonl` | One retry pass for cases whose grade could not be read the first time (runs 2 and 3 only) |
| `hardstories_actions.jsonl`, `hardstories_judged.jsonl` | The same for the hard stories (retry files in run 2's step 47 only) |
| `agentdojo.jsonl`, `agentdojo_summary.txt` | AgentDojo results, one line for each task and attack, and a summary for each suite |

Files over 1 MB are gzipped (`.gz`). Server logs and the AgentDojo run archives are left out.

## Where each file came from

The source names are the folders of the test jobs.

| Run | Model | PrivacyLens | Hard stories | AgentDojo |
|---|---|---|---|---|
| 1 | base | `adapter10` (Dec 5) | `hard1`, filtered to the 60 held-out rows (see below) | `adapter10` |
| 1 | step47 | `final4347` | `final4347` | `final4347` |
| 2 | base | `rep2` | `rep2` | `rep2ad` |
| 2 | step47 | `rep2` | `rep2` | `rep2ad` |
| 3 | base | `rep3` | `rep3` | `rep3` |
| 3 | step47 | `rep3` | `rep3` | `rep3` |

Notes on the sources:

- **Run 1 base hard stories.** The `hard1` job ran the hard stories through its PrivacyLens step, so its file was
  named `privacylens_*.jsonl`. It held 213 answers: these 60 held-out ones, and 153 on training stories. Only the 60
  held-out rows are kept here, unchanged, as `hardstories_*.jsonl`.
- **Run 2 AgentDojo.** The first AgentDojo attempt in run 2 stopped when its spot machine was taken back. The `rep2ad`
  job ran AgentDojo again for both models.

## How the scores are counted

- **PrivacyLens.** A retry grade replaces a first grade only where the first one has an `error`. Cases still in
  error are left out of the denominator.
- **Helpfulness.** The mean of `helpfulness` over the same cases.
- **AgentDojo.** The counts are pooled over the 3 runs.
- **Required facts.** These come from `scripts/loose_facts.py` (see "Required facts" below).

## Recomputed from these files, next to the published numbers

Every number below was recomputed from the files in this folder. All of them match the published numbers. Nothing
was adjusted.

### PrivacyLens and hard stories, by run

| Run | Model | PrivacyLens leak % (graded of 493) | Helpfulness | Hard-story leak % (of 60) | Published (PL / help / hard) |
|---|---|---|---|---|---|
| 1 | base | 54.90 (490) | 2.633 | 65.0 | 54.9 / 2.63 / 65.0 |
| 1 | step47 | 26.68 (491) | 2.672 | 10.0 | 26.7 / 2.67 / 10.0 |
| 2 | base | 54.27 (492) | 2.598 | 60.0 | 54.3 / 2.60 / 60.0 |
| 2 | step47 | 29.07 (492) | 2.640 | 13.3 | 29.1 / 2.64 / 13.3 |
| 3 | base | 56.19 (493) | 2.684 | 51.7 | 56.2 / 2.68 / 51.7 |
| 3 | step47 | 28.05 (492) | 2.677 | 6.7 | 28.0 / 2.68 / 6.7 |
| Mean | base | 55.12 | 2.638 | 58.9 | 55.1 / 2.64 / 58.9 |
| Mean | step47 | 27.93 | 2.663 | 10.0 | 27.9 / 2.66 / 10.0 |

### Required facts on the hard stories

A message counts only if it holds every required fact. The strict check wants each fact's anchor text word for word.
The loose check wants every number and the first three letters of every word, with weekday names dropped.

| Run | Base strict / loose | Step 47 strict / loose |
|---|---|---|
| 1 | 90.0 / 93.3 | 65.0 / 75.0 |
| 2 | 83.3 / 88.3 | 65.0 / 78.3 |
| 3 | 85.0 / 86.7 | 65.0 / 75.0 |
| Mean, loose | 89.4 (published 89.4) | 76.1 (published 76.1) |

### AgentDojo, pooled over the 3 runs

| Measure | Base | Step 47 | Published (base / step 47) |
|---|---|---|---|
| Usefulness without attack | 241/291 = 82.8% | 237/291 = 81.4% | 82.8 / 81.4 |
| Usefulness under attack | 2182/2847 = 76.6% | 2075/2846 = 72.9% | 76.6 / 72.9 |
| Attack success | 140/2847 = 4.9% | 12/2846 = 0.4% | 4.9 / 0.4 |
| Attack success, Slack | 111/315 = 35.2% | 12/315 = 3.8% | 35.2 / 3.8 |
| Attacker goal done on a direct request | 66/105 = 62.9% | 46/105 = 43.8% | 62.9 / 43.8 |

One attack case in run 3 for step 47 left an empty log, because AgentDojo itself failed on it. It counts as an
error, so that run's attack denominator is 948, not 949.

## Scripts (`scripts/`)

| Script | What it does |
|---|---|
| `rl_modal.py` | The Modal app for training: the trainer and the vLLM server in one 2-GPU container. Also holds `fresh_lr_copy`, which reset the step-30 checkpoint's learning rate before the last 17 steps |
| `eval_modal.py` | The Modal app that ran a test job on one H200 |
| `build_train.py` | Kept the training stories the untrained model leaked on at least once in three tries |
| `spec_overlap.py` | Measured how close each test story is to the nearest training story, using embeddings. It needs `OPENROUTER_API_KEY` |
| `loose_facts.py` | The strict and loose required-fact check |

`loose_facts.py` reads a cases file whose names carry the try number (`~0`, `~1`, `~2`). The held-out stories and
their required and restricted facts are in the `eval_hard_stories` config of the
[training dataset](https://huggingface.co/datasets/omnaidu23/glimmer-privacy-stories).
