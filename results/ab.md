# Paired A/B test

H0: B is not better than A.
20 pairs, 10,000 one-sided random sign flips, seed 0, add-one correction.

| Metric | Mean A | Mean B | Mean B−A | p | Paired effect |
| --- | ---: | ---: | ---: | ---: | ---: |
| judge_score | 3.2000 | 2.9000 | -0.3000 | 0.9834 | -0.4094 |
| cosine_sim | 0.7300 | 0.7189 | -0.0112 | 0.8512 | -0.2604 |

At α = 0.05, the results are judge_score: improvement not established, and cosine_sim: improvement not established.
