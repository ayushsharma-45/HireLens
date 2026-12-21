# HireLens Next ranking validation

**The 75–80% target remains open.** The primary comparison is a balanced test with five suitable and five unsuitable resumes per job. The full pools are also reported. The three rows describe different questions. Keep them separate.

Precision@5 means the average fraction of the first five candidates that match the chosen definition of relevance. A score of 80% would mean four matching resumes in the top five on average. A candidate's match percentage in the app is a ranking score, not this metric or a probability of success.

| Test | Jobs | Random | Prior release | New head alone | This release | 95% interval for release | Best possible |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Five Good Fit and five No Fit | 76 | 50.00% | 55.16% | 58.84% | 58.84% | 54.70% to 63.05% | 100.00% |
| Good Fit only, full pools | 221 | 21.92% | 24.50% | 24.05% | 24.23% | 20.00% to 28.82% | 40.36% |
| Good Fit or Potential Fit, full pools | 221 | 52.97% | 59.05% | 61.22% | 61.67% | 57.79% to 65.53% | 91.49% |

For the balanced test, the new release averaged **2.94 of five** good fits. Repeating the draw 100 times per job gave a mean of 58.98% for the release and 57.65% for the prior version. The repeated draws are a check on sampling sensitivity, not additional jobs.

## Evaluation design

- External labels come from [cnamuangtoun/resume-job-description-fit](https://huggingface.co/datasets/cnamuangtoun/resume-job-description-fit/tree/08978e21714984bb417547d2c0f9b477f5298163). Both files are used solely for evaluation. We fitted no parameters on this source. This is a local evaluation against external labels. The labeler qualifications, independence of the original labels and actual hiring outcomes have not been verified. No third-party audit was conducted.
- Group identical job descriptions. Collapse repeated identical resume text within a job. Drop six conflicting job/resume labels, then require at least ten different resumes per job. The resulting 221 jobs contain 7,182 pairs and 635 distinct normalized resume texts. No exact normalized job or resume text overlapped with the earlier IT dataset when case and non-word characters were removed. Reuse of resumes across different jobs and similar templates is possible.
- In the balanced test, 76 jobs had at least five Good Fit and five No Fit resumes. Exclude Potential Fit for this comparison only. Take the first five per class in a fixed hash order, independently of model scores. Every candidate is scored separately. No identifying filename, upload sequence or label is passed as a feature. Hash order is used for sample selection only.
- In the full pools, 120 jobs contain zero Good Fit resumes and only 82 contain five or more. That limits strict precision to 40.36% even with perfect ordering. The broader test counts Potential Fit too. A possible match still requires a review.
- Run the same skill extraction and scoring code as the app with no manual edits. These data are already text, so this test excludes document conversion. Five jobs without detected skills receive an all-candidate tie. In the app they require a manual skill selection. No balanced job had this issue. Abort on a model fallback.
- Count each job equally, awarding expected fractional credit for scores tied at six decimal places. The UI keeps upload order for ties. Jobs with no positives count as zero. Random is mean positive prevalence. The maximum is the mean of min(5, number of relevant resumes) divided by five. The percentile interval resamples whole jobs 10,000 times. It does not account for every dependency between jobs, and it is not an interval for the difference between models.
- Results are descriptive. This public test is now inspected. Freeze the next version before testing on newly collected, independent jobs. Avoid using these same labels to tune the model and then calling the resulting score independent.

## What changed

The earlier IT training split contains 264 jobs. Two had no auto-selected skills. The new head used 262 jobs with 2,622 labeled pairs. For each job it learned to order a positive resume above a negative one using regularized pairwise logistic loss, with nonnegative weights constrained to sum to one. The fitted coefficients reached the configured bounds. This is a constrained ranking layer on top of a fixed MiniLM encoder. It is not a fine-tuned language model.

1. Keep the strongest supporting example per skill. Separate denials and reduce credit for a basic claim. Check the source text when a resume contradicts itself.
2. Compare deduplicated skill names and work terms using MiniLM. The five coefficients are 35% semantic similarity, 25% strength of skill examples, 5% skill presence, 17% role words and 18% role words in work examples. Skill evidence and presence give priority to starred skills. Supplied stars are editable.
3. The new head alone lost ground on the older regression sample. The release also uses the older role vocabulary fitted on the IT training split. This contributes up to half of the intermediate score when enough job terms have training support. Each distinct matched term receives credit once per component.
4. With must-haves, the final mix is 54% of that intermediate result plus 46% from must-have evidence. The latter considers both presence and work examples. A resume with no selected skill earns zero. A list-only resume receives a discount and has a maximum score of 57%. No threshold automatically removes or rejects a candidate.

The vocabulary is limited. Rare skills, languages, roles and informal wording may be missed. Automatic must-have detection is approximate, especially for mixed required and optional statements. Job words can also come from company descriptions. Review and correct them before screening. The app’s fallback counts skills only. That mode ignores stars and the work-example ranking rules.

## Regression check on the old study

The old IT test split had been examined during earlier development. On those 66 jobs, the prior release scored 58.03%, the new head alone 49.70% and this release 57.27%. This is a small decline relative to the old version. The role vocabulary was retained to limit the regression. This split cannot substantiate an independent performance claim.

## Reproduce locally

Run in the activated project environment. The default output is under `output/`. The first three commands download checksum-pinned public CSVs unless you pass `--directory PATH` pointing to the folder with `train.csv` and `test.csv`. The last two accept `--archive PATH` for the [earlier IT study](README.md). Each script runs in its own process.

```bash
python -m evaluation.independent --previous
python -m evaluation.independent --evidence-only
python -m evaluation.independent
python -m evaluation.regression
python -m evaluation.fit_evidence
```

The fit command writes a separate file. It leaves live scores unchanged. Snapshots include [the prior version](results/external/previous.json), [new head alone](results/external/evidence.json), [this release](results/external/current.json), [IT regression](results/regression.json) and [the learned weights](../app/ranking_weights.json). Rounding and hardware can shift close ties.

## Use fresh independent reviews

Agree on one definition of relevance before reviewing. Choose new roles from the intended job mix. Have a reviewer assess **every** resume without viewing the model order. A second reviewer can check disputed cases before the labels are locked. Keep the documents outside the project in a private folder and use only authorized, de-identified inputs.

1. Make a directory such as `private-reviews` containing one subfolder per job, for example `J001` and `J002`. In each, put one `job.pdf`, `job.docx` or `job.txt` plus at least five distinct resumes. Use coded filenames like `C001.pdf` and `C002.docx`. Ten or more resumes per role give a more meaningful comparison.
2. Run `python -m evaluation.review_set prepare ../private-reviews`. The tool creates `ratings.csv` without running matching. It won't overwrite a previous worksheet.
3. The independent reviewer fills in Relevant with 1 for suitable or 0 for unsuitable. Keep all rows, headers and file fingerprints intact. Save as UTF-8 CSV. Retain an untouched copy of the final ratings.
4. Run `python -m evaluation.review_set evaluate ../private-reviews`. The tool checks identifiers, text fingerprints and completeness. It prints aggregate numbers to the terminal only. `p5` is a fraction. The interval, random baseline and maximum possible are included. A single small run cannot establish quality.
