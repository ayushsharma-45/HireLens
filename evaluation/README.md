# Ranking benchmark

## Current release

See [validation](VALIDATION.md) for the active scorer, external data, reviewer worksheets and commands. Everything below is historical. The previous versions are retained for reproducibility.

## Prior IT study

Run `python -m evaluation.upgrade` with the same optional --archive argument described below. The command fits the context table using 2,642 mapped pairs from the 264 training openings only, including the two with no automatically selected skills. It checks the table and scores the 66 development and 66 test openings with the actual app. Both methods use the same title and JD input. The test split was previously inspected in earlier experiments, so treat this as a regression comparison. Get a fresh blind sample for independent validation.

For each allowlisted work term occurring in both a JD and a resume, count positive training matches minus negatives, once per pair. Keep counts of at least six and cap weights at 30. Vocabulary and blend choices were informed by training and development results. The extractors use simple heading and negation rules. The resume requires a sentence or line of at least five words. Exact matches already selected as skill names are excluded from the context list. The new signal is the fraction of retained term weight matched, with each term credited once. Its share rises by 12.5 percentage points per retained term up to 50%. Zero base scores stay zero. A missing model still falls back to skill coverage.

The additional signal is nondecreasing for added matches with fixed base and JD. Changes to actual resumes can also change the original hybrid score. Broad terms like “teams” can reflect writing style. A match does not prove proficiency. Remove irrelevant terms and check original evidence. Coverage and threshold assumptions may break outside the study's IT roles.

[Prior results](results/upgrade.json) include paired intervals and comparisons. All sections below describe the original baseline, including the separate XGBoost experiments that remain offline.

## Previous study



**Question.** If a reviewer opens only five resumes per job, how many agree with the public fit labels, and how early do they appear?

The default HR model placed fewer labeled matches in its top five than a simple keyword rule. A pairwise model produced the best numbers but frequently rewarded *lower* skill coverage in a controlled test. A version constrained to prevent that response had an uncertain lead over keyword overlap. Both models are research experiments. That build used its original weights and had no runtime dependency on this folder.

## Reproduce the results

From the project root, install the dependencies as described in the [project README](../README.md). In PowerShell after the Windows launcher has installed them, use the following commands.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe -m evaluation.run
```

In an activated environment on Linux or macOS, use `python -m unittest discover -s tests -q` and `python -m evaluation.run`. The command runs locally, downloads a pinned public archive into memory, checks each JSON file's SHA-256 digest and loads the same MiniLM and model files as the app. Coverage-only fallback aborts the evaluation. It never reads applicant uploads, saved runs or reviewer decisions.

For offline use, download the [source ZIP](https://codeload.github.com/helenaceovic/Multiview-Job-Resume-Matching-with-Contrastive-Learning/zip/aecf57b0a91a73e5f0657710c6a2050141e08d0c) separately, keep it outside the project, and use `python -m evaluation.run --archive /path/to/source.zip` with MiniLM cached or `MATCHER_MINILM_DIR` set. Use the original `sentence-transformers/all-MiniLM-L6-v2` encoder. Package versions, device and file fingerprints for this CPU run are in [summary.json](results/summary.json). Floating point differences across hardware or model revisions may affect close rankings.

The command writes fresh `summary.json` and `by_job.csv` to `output/benchmark/`. Use `--out` to select another directory. The checked-in report and HTML are snapshots. In-memory rankers are discarded after each run. No original resume text, source names, CV identifiers, candidate-level feature files or new model weights are included in the report.

## Source and split

The [authors' public repository](https://github.com/helenaceovic/Multiview-Job-Resume-Matching-with-Contrastive-Learning/tree/aecf57b0a91a73e5f0657710c6a2050141e08d0c) accompanies Čeović et al., [Multiview Job–Resume Matching with Contrastive Learning and LLM-Based Paraphrase Augmentation](https://doi.org/10.1109/ACCESS.2026.3709651), IEEE Access (2026), section IV-A. The authors describe five annotators experienced in IT recruiting. They independently rated a shared subset. The release provides one binary fit label per pair. It contains no per-rater votes or observed job outcomes.

The paper describes additional random negatives. The downloadable mapping has **3,962 distinct labeled pairs**, with ten resumes for 394 jobs and eleven for two jobs. All jobs have five positive labels. Only those released mappings count. We did not manufacture negatives, infer missing labels or recreate the paper's evaluation.

| Split | Jobs assigned | Pairs assigned | Jobs scored | Pairs scored | Purpose |
|---|---:|---:|---:|---:|---|
| Train | 264 | 2,642 | 262 | 2,622 | Fit experimental models |
| Development | 66 | 660 | 66 | 660 | Check baselines and choose experiments |
| Test | 66 | 660 | 66 | 660 | Final comparison |
| Total | 396 | 3,962 | 394 | 3,942 | |

For each of 22 job titles and three levels, six openings were sorted by the SHA-256 digest of `hr-v1/{job_id}`. The first four went to train, the fifth to development, the last to test. The script checks for repeated IDs or identical normalized texts. Every resume occurs once. The test holds out openings and resumes within known title and seniority groups. Similar templates can occur in different splits. Training data for the original model files cannot be independently audited from this project.

The input job is its title plus description. A resume joins the profile, work, projects, skills, education, certificates and language text in that order. Names, IDs, the catch-all field and label are excluded. Each resume goes into the app as one text page. We call `extract_job` with no human edits, then `analyze` on each pool. Jobs 1931 and 2049 had no auto-selected requirements. The app would ask a human to add skills. Both are flagged for manual review and excluded from fitting. No development or test jobs were dropped. PDF extraction, user corrections and production throughput are separate tests.

## Results on the 66 test jobs

| Model | Precision@5 | Recall@5 | NDCG@5 | NDCG gap vs keywords, 95% interval |
|---|---:|---:|---:|---:|
| Keyword overlap | 52.78% | 52.78% | 0.528 | Reference |
| Random order, expectation | 50.00% | 50.00% | 0.500 | — |
| Full-text TF-IDF | 41.82% | 41.82% | 0.392 | −0.136 [−0.178, −0.095] |
| Skills only | 45.05% | 45.05% | 0.460 | −0.068 [−0.135, −0.003] |
| HR hybrid | 44.85% | 44.85% | 0.450 | −0.078 [−0.143, −0.015] |
| Constrained XGBoost | 54.57% | 54.57% | 0.553 | +0.025 [−0.032, +0.082] |
| Unconstrained XGBoost | 67.88% | 67.88% | 0.706 | +0.178 [+0.094, +0.262] |

Precision is the share of the first five with a positive label. Recall is the share of all positives found in those five. With five positives per job, they coincide. NDCG@5 discounts each positive label at rank `r` by `1/log2(r+1)` and divides by the ideal discounted total. It rewards finding positives earlier.

Scores round to six decimals before tie handling. Each tied position gets the positive fraction in its entire tied block, even across the cutoff. This is the expected result over random tie orders and avoids rewarding the input order. Metrics are averaged across openings with equal weight. The reported intervals resample paired job-level differences 10,000 times with seed 904 and take the 2.5th and 97.5th percentiles. These are exploratory intervals with no correction for multiple comparisons. They do not measure transfer to other employers.

## What was trained and why

The HR score combines MiniLM on selected evidence, the bundled TF-IDF and XGBoost models, coverage and evidence strength. The keywords baseline counts distinct non-stopword job terms present in the resume, divided by the number of distinct job terms. The TF-IDF comparison fits a word unigram and bigram vectorizer within each unlabeled pool. Skills only uses the app's coverage fraction. The full-text baselines can use context the HR skill filter discards.

On development jobs, the HR model scored 0.437 NDCG@5 versus 0.473 for keyword overlap. This triggered a separate training experiment. An XGBoost pairwise ranker learns preferences within a job using nine numbers. These are the four scores above, evidence strength, applied-skill fraction, work-only keyword and TF-IDF scores and title-term overlap with work experience. The code uses no title ID, level label, row order or contact details as features. A second ranker uses identical settings with nondecreasing constraints on all nine features. The second version was added after the first showed a negative response to stronger signals on development data.

### Why the top score is misleading

For each test observation, we held eight inputs fixed and substituted the lower and upper quartiles for the ninth. Raising coverage from 33.3% to 71.4% reduced the unconstrained score in **655 of 660** cases. The constrained model had zero declines in this check. These feature combinations can be artificial. Editing a real resume can change several signals. The probe consequently flags a risk without proving a cause. One possible explanation is how challenging negatives were selected.

The constrained model beat keyword overlap on NDCG for 36 jobs and lost on 30. Its interval includes zero. **Neither experiment is ready for hiring use.** The study cannot validate fairness or justify automated rejection. The next useful test is a fresh, permissioned pool with real application frequencies and two independent reviewers grading recent job-specific evidence before seeing model scores. Freeze the current test set for reporting and use new data for any future promotion decision.
