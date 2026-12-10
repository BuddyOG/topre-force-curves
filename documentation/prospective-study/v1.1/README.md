# Proposed perception-validation-v1.1 amendment

Prepared December 10, 2026. Status **proposed for pre-enrollment adoption**.
The operator must confirm and date whether anyone has enrolled, whether any
scored trial has occurred, and whether prospective outcomes have been viewed.
No prospective data were used to prepare or exercise this amendment.

The [v1 protocol at its frozen tag](https://github.com/BuddyOG/topre-force-curves/tree/perception-validation-v1/documentation/prospective-study)
provides the apparatus, trial procedure, eligibility, rating scales, data
dictionary, exception handling and secondary analyses. The following instructions
replace the scheduling and primary-analysis sections if v1.1 is adopted.

## Before adoption

1. The study owner records the three confirmations above in a dated amendment
   record. If enrollment has begun or prospective outcomes were viewed, apply
   the [v1 post-enrollment amendment rules](../AMENDMENT_LOG.md) and document
   affected participants and analyses.
2. For a pre-enrollment freeze, run the mock tests, record the date, owner
   and adoption decision, seal the accepted files and create the separate
   protocol tag `perception-validation-v1.1`. The Force Curve Library release
   tag records only distribution of this proposal. Version 1's frozen
   manifest identifies the historical files at its own tag.
3. For field use complete the [operator readiness checks](../FREEZE_CHECKLIST.md)
   using the amended generator. Use study ID `perception-validation-v1.1`
   in the recording sheets and working copies of the v1 templates. Keep the
   physical apparatus IDs already assigned to the rig.

## Make the schedules

Version 1 shuffled the public grid sequence with a public seed, so a reader
could reconstruct which specimen occupied each trial. The amended generator
starts from the order of independently randomized opaque codes. The seed can
reproduce the presentation sequence of codes. The private mapping determines
which specimen each code represents.

From the repository root, choose a **new**, access-controlled location outside
the repository for the code key and schedules. For example, in PowerShell:

```powershell
python -B documentation/prospective-study/v1.1/make_schedules.py --seed 20261210 --participants 24 --code-key "D:/PrivateStudy/v11/key.csv" --output "D:/PrivateStudy/v11/orders"
```

Let the generator assign fresh opaque codes for v1.1. Retire v1 codes if
previous schedules circulated. Record physical specimen IDs and key custodian
in the private key. After completing those fields, generate final schedules
into a fresh directory using the same key so the metadata contains its final
digest. Keep the key, metadata and operator schedule with the custodian.
Give participants only the practice and participant schedule for their own
sessions. Both use the same column formats as v1.

## Primary analyses

- Apply v1 trial validity rules during blinded review. Lock the ratings,
  schedule and exclusions before joining predictors. Each participant counts
  as protocol-complete at 23 or more valid distinct domes in **each** of two
  scored sessions. For each complete participant average the two valid
  observations for each dome that appears in **both** sessions. This yields
  21–25 paired domes. Document the valid counts for each session and the
  pair count. A single rating for a dome contributes only to secondary
  sensitivity analyses, if reported.
- For each outcome, correlate its full-precision index with the paired mean
  ratings across those domes using Spearman's rho with midranks. An invariant
  rating or predictor vector produces an undefined rho for that participant
  and outcome. Report that count and retain their other evaluable outcome.
  The primary estimate is the median participant rho among evaluable
  protocol-complete participants. An endpoint needs at least 20 such people
  for confirmatory interpretation. Report the arithmetic mean of Fisher-z
  transformed rhos descriptively. A perfect correlation makes that summary
  unavailable.
- For each endpoint, report a two-sided 95% percentile bootstrap interval
  for its median using 10,000 equally weighted resamples of participants
  with replacement. Initialize Python's random generator with seed
  `20261210` for each endpoint and use linearly interpolated 2.5% and 97.5%
  sample quantiles.
- Test the directional hypothesis that a majority of evaluable participants
  have a positive rho for that endpoint. Count positive rhos as successes
  and zero or negative rhos as failures. Use the exact upper binomial tail
  with success probability 0.5. Apply Holm's adjustment across the two
  prespecified outcomes at familywise alpha 0.05. An endpoint with zero
  estimable rhos has no p-value and still occupies one place in the family.
  Report raw and adjusted p-values, denominators and number positive.
  Report the bootstrap interval as endpoint-specific. See the
  [sign-count test](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/signtest.htm)
  and [Holm adjustment](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html).

After blinded quality control, the custodian joins the sealed private key to
the frozen [index records](../../../generated/packs/perception_scores.json)
by exact `test_id` and supplies a CSV with exactly 25 unique
`blinded_code,weight_index,tactility_index` rows and full-precision values.
Release that table to the analyst only after the analysis choices are locked.
Use synthetic predictors for dry runs.

```powershell
python -B documentation/prospective-study/v1.1/primary_analysis.py --ratings "D:/PrivateStudy/v11/ratings.csv" --predictors "D:/PrivateStudy/v11/predictors.csv" --schedule "D:/PrivateStudy/v11/orders/participant_schedule.csv"
```

The script prints participant counts, paired-dome counts, both correlations
per eligible participant and the endpoint summaries as JSON. It covers the
primary analyses. Track recruited participants with zero rating rows in the
separate participant-flow log. Archive the study files and runtime version.

Run the mock checks from the repository root:

```text
python -B -m pytest generator/tests/test_prospective_amendment.py -q
```
