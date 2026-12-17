# Ad Integrity Evaluation Toolkit

Compare ad review queues at the same manual review capacity and see how annotator disagreement changes the comparison. The command-line tool takes existing scores and reviewer votes or vote shares as a CSV. It reports how many reference-positive items each queue covers, the expected yield of a random queue, and the range of outcomes when scores tie at the cutoff.

## Try the demo

From a checkout, run this command with Python 3.9 or later. The example uses the bundled synthetic CSV and runs offline with the standard library.

```sh
python3 demo.py
```

The command prints the [example report](examples/demo-report.md). It compares two rankings at budgets of two and three reviews, under two interpretations of a majority vote.

Run the [500-ad public-data case study](examples/bad-ads-study.md) with internet access. This downloads the aggregate CSV from the original researchers at a pinned revision and checks its Git blob hash.

```sh
python3 demo.py --public-study
```

At a budget of 50, changing how exactly half the raters are counted reverses which queue has more hits under the default tie-break rule. The strict-majority tie ranges overlap. The study uses survey perceptions from the same respondents as scores and reference labels. For an operational decision, collect an independent reference sample.

## Run it on your data

```sh
python3 audit.py examples/synthetic.csv \
  --vote-columns votes_for_review votes_total \
  --score current_score --score candidate_score \
  --budget 3 --rule '>=0.5' --rule '>0.5'
```

- Use one row per eligible item. The default ID column is `item_id`. Override with `--id COLUMN`.
- Choose `--vote-columns POSITIVE TOTAL` for integer vote counts or `--share-column COLUMN` for decimal shares from 0 to 1. Counts preserve exact fractions even when the share would be rounded in a spreadsheet.
- Repeat `--score COLUMN` to compare rankings on the same items. Larger scores rank first. At equal scores, IDs sort lexicographically by default. Use `--numeric-id` for integer IDs.
- Repeat `--budget K` for multiple queue sizes and `--rule '>=0.5'` or `--rule '>0.5'` for reference rules. Set `--format json` for a machine-readable report.
- Run locally with anonymous IDs. Reports contain aggregate results.

## Read the metrics

| Metric | Meaning |
|---|---|
| Hits | Selected items meeting the reference rule |
| Queue yield | Hits divided by review budget |
| Coverage | Hits divided by all items meeting the rule in the input cohort. Shown as missing when none meet it |
| Tie range | Minimum and maximum possible hits if the items tied at the cutoff change order |
| Random expected hits | Review budget multiplied by the cohort's reference-positive share, assuming uniform selection without replacement |

For a cutoff with `s` open slots, `p` tied positives, and `q` tied negatives, the tie contributes from `max(0, s - q)` to `min(s, p)` hits. Items strictly above the cutoff contribute the same hits in both cases. This range describes sensitivity to the ordering of tied items.

Use separate review outcomes and scores when evaluating a model. If the input cohort contains only previously flagged ads, coverage applies to that cohort. For a decision about deployment, use a held-out evaluation sample, a consistent review policy, and independently adjudicated outcomes where available.

For estimating the violation rate among ads that already passed review, see [Ad Review Sampling](https://github.com/destinations818/ad-review-sampling).

## Related work

- Cleanlab's CROWDLAB estimates consensus and annotator quality. The audit here applies specified reference rules and compares the resulting queue metrics. [Multi-annotator tutorial](https://docs.cleanlab.ai/stable/tutorials/multiannotator)
- Prioritised Moderation for Online Advertising studies which ads to route to scarce human review. [Gampa et al., CVPR Workshops 2023](https://openaccess.thecvf.com/content/CVPR2023W/MMCM/html/Gampa_Prioritised_Moderation_for_Online_Advertising_CVPRW_2023_paper.html)
- AdDriftBench provides tests for ad moderation under data and label drift. [Song et al., Findings of EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.545/)

## Verify

```sh
python3 -m unittest -v
```
