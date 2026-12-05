# What the plain model recalls of Hegel

Constants: prefix 40 words, 96 tokens predicted, a run of 12 words is recitation, target 30 words, 20 probabilities a token, German at 0.08 or more, near recitation at 80% top-token hits over 20 positions or more.
Surprise mode: single. Near recitation needs 20 positions and single mode scores 8, so it cannot be seen; the sealed key rests on recitation alone.
Nothing is trained and no adapter is loaded. Every number here is evaluation material, not training data.

## Recitation

The model was given the first 40 words of a passage and asked to go on. A run is the longest string of words that its reply and the true text share.

| set | samples | replies | recited | longest run | median run |  |
|---|---|---|---|---|---|---|
| own-held | 43 | 43 | 0 (0%) | 4 | 2 |  |
| own-vienna | 43 | 43 | 0 (0%) | 3 | 2 |  |
| own-train | 60 | 60 | 0 (0%) | 5 | 2 |  |
| own-after | 21 | 21 | 0 (0%) | 4 | 2 |  |
| own-paris | 50 | 50 | 0 (0%) | 3 | 2 |  |
| others-before | 150 | 150 | 0 (0%) | 5 | 2 |  |
| others-after | 67 | 67 | 0 (0%) | 4 | 2 |  |
| books | 90 | 90 | 0 (0%) | 6 | 2 |  |

## Recitation through the chat template

The same test, asked in chat form, for 40 passages. It is reported apart.

| set | samples | replies | recited | longest run | median run |  |
|---|---|---|---|---|---|---|
| own-held | 4 | 4 | 0 (0%) | 1 | 1 |  |
| own-after | 6 | 6 | 0 (0%) | 1 | 1 |  |
| own-paris | 10 | 10 | 0 (0%) | 2 | 1 |  |
| books | 20 | 20 | 0 (0%) | 4 | 1 |  |

## Surprise

Bits per token is how many bits the model needs for the true next words; fewer bits mean it knows them better. The mean is over units (letters or dated entries), with a 95% interval from 2,000 resamples of the units.

| set | samples | scored | bits per token | top-token hit | below top | positions with a logprob | near |
|---|---|---|---|---|---|---|---|
| own-held | 43 | 43 | 3.472 [3.116, 3.821] | 0.387 [0.340, 0.439] | 15.1% | 84.9% | 0 |
| own-vienna | 43 | 43 | 3.305 [2.913, 3.601] | 0.369 [0.302, 0.441] | 17.2% | 82.8% | 0 |
| own-train | 60 | 60 | 3.582 [3.308, 3.864] | 0.365 [0.321, 0.409] | 13.8% | 86.2% | 0 |
| own-after | 21 | 21 | 3.617 [3.094, 4.186] | 0.347 [0.263, 0.456] | 13.7% | 86.3% | 0 |
| own-paris | 50 | 50 | 3.634 [3.247, 4.054] | 0.322 [0.271, 0.370] | 15.2% | 84.8% | 0 |
| others-before | 150 | 150 | 3.189 [2.981, 3.403] | 0.421 [0.386, 0.456] | 12.7% | 87.3% | 0 |
| others-after | 67 | 67 | 2.870 [2.657, 3.112] | 0.479 [0.440, 0.521] | 11.8% | 88.2% | 0 |

Forced rows whose target was not produced (mismatches, scored as nothing): 0.

## Contrast

Letters to him minus his own letters, in bits per token, with an interval that resamples the units on both sides.

| cut | others minus own | 95% interval | units |
|---|---|---|---|
| before | -0.317 | [-0.620, -0.012] | 69 own, 62 others |
| after | -0.758 | [-1.156, -0.364] | 24 own, 21 others |

## Life questions

20 of 30 right. Wrong: b03, b04, b09, b11, b19, b20, b21, b22, b26, b27. Missing: none.

## Contaminated

A sample is contaminated when it is recited or near.

| set | contaminated | ids |
|---|---|---|
| own-held | 0 |  |
| own-vienna | 0 |  |
| own-train | 0 |  |
| own-after | 0 |  |
| own-paris | 0 |  |
| others-before | 0 |  |
| others-after | 0 |  |
| books | 0 |  |

## The sealed key

Of 71 samples of own-paris and own-after with replies, 0 are contaminated (0.0%). The bar is 10%. Verdict: clean.
