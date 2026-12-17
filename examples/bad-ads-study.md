# Sensitivity of a 50-ad review queue

We compared two ways to rank the same 500 ads using the aggregate opinion data from *What Makes a “Bad” Ad?* by Eric Zeng, Tadayoshi Kohno, and Franziska Roesner. The score columns were the proportions of survey respondents who selected `clickbait` or `manipulative`. The reference was the proportion who selected `deceptive`. All three come from the same survey. This is a demonstration of the audit, with survey opinions serving as reference labels. [Paper](https://doi.org/10.1145/3411764.3445459) · [Dataset documentation](https://github.com/eric-zeng/chi-bad-ads-data)

| Reference rule | Positives out of 500 | Clickbait hits out of 50 | Manipulative hits out of 50 | Uniform random expected hits |
|---|---:|---:|---:|---:|
| At least 25% | 140 | 44 [42–44] | 38 [38–39] | 14.00 |
| At least 50% | 56 | 28 [27–29] | 26 [25–26] | 5.60 |
| Over 50% | 41 | 19 [18–20] | 20 [19–20] | 4.10 |

Bracketed values give the possible hit counts if ads with equal scores at the cutoff are reordered. With ascending numeric IDs as the tiebreaker, `clickbait` leads by two hits at an inclusive 50% threshold, while `manipulative` leads by one under a strict majority. The strict-majority tie ranges overlap. The comparison is sensitive to the reference rule and tie handling, so the survey alone supports no stable overall ranking of the queues.

## Reproduce

From the project directory, use Python 3.9 or later with internet access.

```sh
python3 demo.py --public-study
```

The demo downloads the aggregate CSV from a pinned source revision and verifies Git blob ID `a554c1a00cf80117ac17ef364a2d833e0af9dd62`. If you already have the CSV, the commands below use your local copy. [Source CSV](https://github.com/eric-zeng/chi-bad-ads-data/blob/9dd424e1ed4ec6a781d25f0d4a3ba97fbe3c3e40/data/opinion_label_dist_norm.csv)

```sh
git hash-object /path/to/opinion_label_dist_norm.csv
python3 audit.py /path/to/opinion_label_dist_norm.csv \
  --id ad_id --numeric-id --share-column deceptive \
  --score clickbait --score manipulative --budget 50 --budget 100 \
  --rule '>=0.25' --rule '>=0.50' --rule '>0.50'
```

At a budget of 100, the two queues hit 79 vs. 62, 43 vs. 35, and 31 vs. 25 across the three rules in table order. The dataset contains opinions collected for a user-perception study. Generalizing to a platform's ad inventory or estimating actual policy violations requires a separate cohort and independent labels.
