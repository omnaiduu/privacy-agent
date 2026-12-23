# Training

These three files are here to read. To run them, use the full Halo branch they came from: [`ft-meta`](https://github.com/omnaiduu/halo/tree/ft-meta), based on Halo 1.3.0. It also holds small changes to Halo itself that these files need.

| File here | Where it lives in that branch |
|---|---|
| `privacy_action.py`, the scoring environment | `halo/environments/tasks/privacy_action.py` |
| `stage1_browsing.yaml`, steps 1 to 30 | `examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-browsing-lora.yaml` |
| `stage2_privacy_stories.yaml`, steps 31 to 47 | `examples/grpo/environmental/muse_glimmer/vllm/muse-glimmer-30b-privacy-action-lora.yaml` |

The environment file is an exact copy. In the two recipes I corrected the notes at the top and replaced my White Circle account IDs with placeholders.

## The four rounds

| Steps | Practice data | Who scored it |
|---|---|---|
| 1 to 10 | 154 tasks in fake websites | Code checks, plus a White Circle policy that can veto |
| 11 to 20 | 218 tasks in fake websites | Same |
| 21 to 30 | 376 tasks: fake websites plus AI-written privacy tasks | Word list, plus the White Circle veto |
| 31 to 47 | 276 hard privacy stories | Word list, plus a Kimi K3.1 Pro veto |

In the blog post, the first three rounds are the first attempt and the last one is the third. The second attempt, 5 steps on easy stories, was dropped.

Steps 21 to 30 used the stage 1 recipe with `GRADE=both`, which turns the word list on.

All four sets are in the [dataset](https://huggingface.co/datasets/omnaidu23/glimmer-privacy-stories).

## Settings

| Setting | Value |
|---|---|
| Model | `meta-models/Muse-Glimmer-30B`, revision `1297fd7d` |
| Method | GRPO with no KL penalty |
| LoRA | rank 32, alpha 64, on the language model's seven projection layers |
| Learning rate | 1e-5: cosine for steps 1 to 30, constant for 31 to 47 |
| Last round | 16 stories × 8 replies per step, about one pass over the stories |
| Hardware for the last round | 2 × H200 in one container: one trains, one writes replies |
| Time for the last round | 8,317 seconds, about 2 hours 19 minutes |

## Launching the last round

The launch script is [`modal_rl.sh`](https://github.com/omnaiduu/halo/blob/ft-meta/competition/ft_meta/jobs/modal_rl.sh). It ran with these settings:

| Variable | Value |
|---|---|
| `RECIPE` | the stage 2 recipe above |
| `DATASET` | `round4_hard_stories/train.jsonl` from the dataset |
| `RESUME` | the step-30 checkpoint, which is not public |
| `STEPS` | 47 |
| `GRADE` | `code` (the recipe adds the judge by itself) |
| `SAVE_STEPS` | 1 |
| `TRAIN_ARGS` | `--ignore_data_skip=true --data_seed=7 --lr_scheduler_type=constant` |

It also needs `NEBIUS_API_KEY` for the judge. Without the step-30 checkpoint you can start from the plain model, but I have not tested what that gives.
