# Ad review audit

Items: 8  
Reference: votes_for_review / votes_total  
Score ties: ascending lexicographic item ID

| Rule | Ranking | Budget | Reference positives | Hits | Yield | Coverage | Tie range | Random expected hits |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| &gt;=0.5 | current_score | 2 | 4 | 2 | 100.0% | 50.0% | 1–2 | 1.00 |
| &gt;=0.5 | candidate_score | 2 | 4 | 2 | 100.0% | 50.0% | 2–2 | 1.00 |
| &gt;=0.5 | current_score | 3 | 4 | 2 | 66.7% | 50.0% | 2–3 | 1.50 |
| &gt;=0.5 | candidate_score | 3 | 4 | 2 | 66.7% | 50.0% | 2–2 | 1.50 |
| &gt;0.5 | current_score | 2 | 2 | 1 | 50.0% | 50.0% | 1–2 | 0.50 |
| &gt;0.5 | candidate_score | 2 | 2 | 1 | 50.0% | 50.0% | 1–1 | 0.50 |
| &gt;0.5 | current_score | 3 | 2 | 1 | 33.3% | 50.0% | 1–2 | 0.75 |
| &gt;0.5 | candidate_score | 3 | 2 | 1 | 33.3% | 50.0% | 1–1 | 0.75 |

Hits are reviewed items that meet the supplied reference rule.
The tie range shows what can change when equal cutoff scores are reordered.

The worked example uses eight invented ads with four votes per ad.
At a budget of three, the rankings have the same observed yield. The current ranking still has a wider range of possible hits because two different label outcomes occur among the tied scores.
