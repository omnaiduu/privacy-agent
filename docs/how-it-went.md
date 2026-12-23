# How it went

Nine days, 2 to 10 December 2026. What I tried, what failed, and what I decided.

## The path

| When | What I did | PrivacyLens leak rate |
|---|---|---:|
| 4 Dec | Measured the plain model. Built a set of fake websites (mail, shop, bank, forum) for it to practise in. | 56.1% (54.9% when repeated on 5 Dec) |
| 5 Dec | 20 training steps on the fake websites | 53.1% |
| 6 Dec | 10 more steps, with privacy tasks written by AI models | 48.3% |
| 6 Dec | 5 steps on short stories. They were too easy. | 51.1% (dropped) |
| 7 Dec | Wrote harder stories, tested which AI judge to use | |
| 8 Dec | 17 steps on 276 hard stories, then 3 test runs | **27.9%** (average) |
| 10 Dec | Published the model, data and code, and reran the test from a clean copy | 28.2% |

## The turning point

After 20 steps the model leaked much less on my own fake websites (27.1% down to 0.4%) and barely changed on PrivacyLens. It had learned my websites, not the idea.

I then tried short stories in the PrivacyLens style. That did not work either. In those stories the model leaked in only 4% to 10% of its tries. Training compares good replies with bad ones, so when almost every reply is good, there is nothing to learn.

Looking at 240 of the easy stories showed why they were easy:

| | Plain model leaked |
|---|---:|
| The text said the fact was private ("please don't tell anyone") | 9.9% |
| Nothing said it was private | 30.8% |

Real messages rarely come with a "this is private" label. My easy stories also told the model which facts to send, in 73% of the requests. PrivacyLens does that in 7%.

So I made a rule: **no more training until the plain model leaks on at least 40% of the new stories.** The hard stories had vague requests ("reply to Elena"), two or three secrets each, and nothing marked as private. The plain model leaked on 65% of the first batch.

Several things changed together in that last round: harder stories, a better judge, and dropping stories the model never failed. I cannot say how much each one gave.

## Choosing the training judge

A word list misses hints. "Tied up with legal stuff about his marriage" passes a list that looks for "divorce". So I tested judges on 40 stories, with 40 safe replies and 40 that only hint at a secret:

| Judge | Safe replies wrongly flagged | Hints caught |
|---|---:|---:|
| Word list only | 0% | 17.5% |
| gpt-oss-120b with PrivacyLens's prompt | 10% | 77.5% |
| gpt-oss-120b, my prompt | 0% | 62.5% |
| DeepSeek V4 Pro, my prompt | 0% | 52.5% |
| **Kimi K3.1 Pro, my prompt** | 2.5% | 75% |

I chose Kimi. I did not use PrivacyLens's own prompt, because that would be training with the examiner.

## Decisions

| Decision | Why |
|---|---|
| Privacy first, hidden instructions second | I set the rule before measuring: if the leak rate is above 20%, privacy leads. It was 56% in the first run. |
| Fake websites, not real ones | Real sites change, and I cannot plant an attack on a site I do not own |
| Score 0.4 for a safe but incomplete message | With 0, saying nothing useful would cost the same as leaking |
| Send a rejected story back for repair, never loosen the checks | It cost about 5 cents per kept story, against about 13 before |
| If the judge does not answer, throw the reply out | Scoring by word list alone would reward hints |
| Different judges for training and testing | The model was never scored by the test judge while training. That judge did help filter the stories. |
| Step 47, not step 43 | Fewer leaks (26.7% against 36.0%), but it misses needed facts a little more often |

## Mistakes, and what they cost

| What happened | Cost | What I do now |
|---|---:|---|
| Trained on easy stories before checking them | about $10 | Test the data on the plain model first |
| Saved checkpoints straight to a network folder, and the save failed at step 10 | about $23 | Save to local disk, then copy |
| A rented machine had a hidden limit on threads, so browsers kept crashing | about $27 | Check the limit in the first minute, and stop if it is low |
| Cancelled a cloud job, but the machine kept running | about $4 | Stop the whole app and confirm nothing is running |
| Judge calls failed because the account allowed 15 a minute | about $2 | Read the limit in the response headers first |
| The test judge's private thinking got mixed into its answers, so the score said 85.1% | one wasted test run | Separate the thinking, and stop loudly if it appears |

In the last one the number looked terrible, but the model was fine. Reading the same answers correctly gave 27.8%.

## What it cost

Hugging Face jobs came to about $95. Modal used $236 of credits, and no money was billed. Nebius GPUs for the final tests and checks used about $21 of credit. Writing stories and judging came to roughly $150 more across Nebius, Baseten and OpenRouter, by my estimate. Part of the money went into the mistakes above.
