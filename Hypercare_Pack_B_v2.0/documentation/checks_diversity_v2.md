# Diversity check

## pack_b_v2

Entries: 56

| Length | Entries | Share | Target |
|---|---|---|---|
| very short | 18 | 32% | 33% |
| medium | 34 | 61% | 50% |
| long | 4 | 7% | 17% |

Entries whose measured length differs from the plan (7, info only):
- WG-08: planned medium, measured very short
- AN-02: planned long, measured medium
- AN-03: planned long, measured medium
- AN-05: planned long, measured medium
- AN-13: planned long, measured medium
- KP-02: planned long, measured medium
- PL-05: planned very short, measured medium

Mean pairwise similarity: 0.055 (TF-IDF fallback (not comparable with bge-m3))

Pairs at or above 0.9:
- none

## raw/pack_a

Entries: 50

| Length | Entries | Share | Target |
|---|---|---|---|
| very short | 4 | 8% | 33% |
| medium | 44 | 88% | 50% |
| long | 2 | 4% | 17% |

Mean pairwise similarity: 0.060 (TF-IDF fallback (not comparable with bge-m3))

Pairs at or above 0.9:
- none

Difference in mean similarity (first minus comparison pack): -0.005

## Errors

- length medium: 61% is more than 10 points away from 50%
