# HireLens ranking checks

On the same 76 balanced jobs, the average number of relevant resumes in the first five rose from **2.94 to 3.19**. This is a comparison on a public benchmark used during development. A fresh review is still needed to estimate how well HireLens works on new hiring pools.

## Results

Precision@5 is the average share of relevant resumes in the top five for each job. The percentage shown beside a candidate in the app is a ranking score. It does not estimate the chance of getting hired.

| Candidate pool and relevance rule | Jobs | Random order | Prior ranker | Current ranker |
| --- | ---: | ---: | ---: | ---: |
| Five Good Fit and five No Fit, fixed sample | 76 | 50.00% | 58.84% | **63.73%** |
| Same jobs, mean across 100 draws per job | 76 | 50.00% | 58.98% | **61.36%** |
| Full pools, Good Fit only | 221 | 21.92% | 24.23% | **26.61%** |
| Full pools, Good Fit or Potential Fit | 221 | 52.97% | 61.67% | **63.81%** |

The fixed comparison improved on 25 jobs, tied on 43 and declined on 8. The gain was **4.89 percentage points**, with a paired 95% bootstrap interval of +1.43 to +8.43 points. The interval for the new score was 59.22% to 68.30%. Resampling whole jobs 10,000 times measures sampling variation. It cannot account for reused resumes or for choosing a method after reviewing the benchmark. The 100 draws reuse the same jobs.

On the separate 66-job IT regression set, Precision@5 rose from **57.27% to 60.91%**. These 660 pairs were excluded from fitting. Earlier development had already examined that split.

[Current results and paired changes](results/external/current.json) · [Prior results](results/external/v3.json) · [IT results](results/regression.json) · [Prior IT results](results/regression_v3.json)

## What changed

- The [new work evidence model](../app/work_weights.json) used **3,302 labeled pairs across 330 IT jobs**. It includes the 264 training jobs and 66 former development jobs from the [IT study](README.md). Two training jobs with no automatically selected skills still provide work terms. This increases the training count through a refit on existing data. It adds no new human reviews.
- For each job, the [training script](fit_work.py) compares suitable and unsuitable resumes from the same pool. It learns separate, nonnegative weights for terms in context and terms in examples of work. Each job has equal weight. The loss is pairwise logistic with an L2 penalty. The existing MiniLM encoder and [five-signal layer](../app/ranking_weights.json) remain fixed. That earlier layer used 2,622 pairs.
- The app compares distinct approved terms across [41 work areas](../app/work_areas.json). For example, Oracle and PostgreSQL both relate to databases. Experience with one never marks the other as found. The review screen names up to three shared areas, each with at least two distinct terms on each side.
- The learned IT component matters more for jobs similar to the 22 training role profiles. For unfamiliar roles its weight drops to zero. The same resume and job get the same score regardless of the other applicants. Candidate names, filenames, dates and feedback are excluded from the new features.
- Matching and scoring are implemented in [matching.py](../app/matching.py) and [work_match.py](../app/work_match.py). The work areas, limits and blend rules are engineering choices. The ranking uses the skill list, examples, selected job terms and semantic similarity. Check the original resume before acting on a score.

### Scoring details

The original five signals use 35% MiniLM similarity, 25% example strength, 5% skill coverage, 17% job terms and 18% terms in action statements. Each skill uses its strongest positive passage. A basic claim gets less credit. Repeating the same term does not increase its count.

For each work area, subtract 0.6 from the number of distinct terms and floor at zero. Compare these profiles by cosine similarity. That component is worth up to 65% of the initial blend and fades when the job has few area terms. The learned work model can then contribute up to 70%, depending on how closely the job resembles a training role and how many terms have training support. With starred skills, reserve 30% of the result for those skills, weighting their presence at 40% and their examples at 60%. Stars also affect the original skill signals.

A list without examples gets a discount and a 57% cap. With no direct skills, related work can earn at most 5% and requires a shared area. An explicit denial blocks this indirect score. Direct scores below 10% are compressed into the range above 5% through 10% to keep them ahead of indirect matches. If model loading fails, the app shows skill coverage alone.

## Evaluation design

The [public data](https://huggingface.co/datasets/cnamuangtoun/resume-job-description-fit/tree/08978e21714984bb417547d2c0f9b477f5298163) supplied the external labels. Neither CSV entered the weight fit. We inspected the results while developing the approach, so these numbers cannot establish independent validation, hiring accuracy or the 75–80% target. The source reviewers and real hiring outcomes have not been verified.

1. Group identical job descriptions, collapse duplicate resume texts within a job and remove six conflicting labels. Require ten or more distinct resumes per job. The 221 jobs contain 7,182 pairs and 635 distinct normalized resume texts. There was no exact normalized text overlap with the IT training data. Similar templates and repeated resumes across jobs remain possible.
2. For the balanced sample, require at least five Good Fit and five No Fit resumes. Use the first five from each class in the same fixed hash order as before. Potential Fit resumes remain in full-pool evaluation. In 120 full pools there are no Good Fit resumes, limiting even perfect strict ranking to 40.36% on average.
3. Run the app's text extraction and ranking without manual edits. This test starts with text and does not check PDF or Word conversion. Five jobs with no detected skills receive an all-candidate tie. None occurred in the balanced sample. A model fallback stops the benchmark.
4. Weight jobs equally and give fractional credit for ties at six decimal places. Count jobs with no relevant resumes as zero. Do not pool individual candidates across jobs.

## Reproduce locally

Run from the repository root with dependencies installed. The scripts verify the public input files against pinned checksums. For offline use, supply `--archive PATH` for the IT archive or `--directory PATH` for the folder containing both external CSVs.

```bash
python -m evaluation.fit_work --refit
python -m evaluation.independent --compare-v3
python -m evaluation.regression
python -m unittest discover -s tests
python verify.py
```

The first command writes `output/work_weights.json` for comparison with the bundled model. Omit `--refit` to use training jobs alone. The benchmark uses the bundled weights. Use `--v3` for the previous scorer alone. The older `--previous` and `--evidence-only` switches reproduce historical experiments.

## Use fresh independent reviews

Agree on one definition of relevance before reviewing. Choose new roles from the intended job mix. Have a reviewer assess **every** resume without viewing the model order. A second reviewer can check disputed cases before the labels are locked. Keep the documents outside the project in a private folder and use only authorized, de-identified inputs.

1. Make a directory such as `private-reviews` containing one subfolder per job, for example `J001` and `J002`. In each, put one `job.pdf`, `job.docx` or `job.txt` plus at least five distinct resumes. Use coded filenames like `C001.pdf` and `C002.docx`. Ten or more resumes per role give a more meaningful comparison.
2. Run `python -m evaluation.review_set prepare ../private-reviews`. The tool creates `ratings.csv` without running matching. It won't overwrite a previous worksheet.
3. The independent reviewer fills in Relevant with 1 for suitable or 0 for unsuitable. Keep all rows, headers and file fingerprints intact. Save as UTF-8 CSV. Retain an untouched copy of the final ratings.
4. Run `python -m evaluation.review_set evaluate ../private-reviews`. The tool checks identifiers, text fingerprints and completeness. It prints aggregate numbers to the terminal only. `p5` is a fraction. The interval, random baseline and maximum possible are included. A single small run cannot establish quality.
