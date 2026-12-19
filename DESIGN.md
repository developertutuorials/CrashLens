# Design decisions

## 1. Same issue

I use the deepest explicit cause, normalized exception message, up to four likely application frames and three leading context frames. Line numbers disappear when frame names are extracted. UUIDs, dates, numeric values and query values are normalized. Common library namespaces are deprioritized, with a fallback to all frames. Exact signatures are cached. Otherwise candidates with the same exception type are compared using sequence similarity (frames 45%, message 35%, context 20%), with stronger rules for matching top frames or distinctive messages with shared context. A match requires score >= 0.80 and a margin of 0.035 over the next issue. Up to eight representative signatures per issue and exception type are used for fuzzy comparisons; all exact signatures are retained.

Raw matching is too sensitive to changing values; exception-only matching merges unrelated bugs. On the supplied 500 labelled reports, raw matching produced F1 0.282, normalized exact matching 0.854 and the hybrid 0.905 (precision 0.940, recall 0.872). These are development-set results, not independent validation. Normalizing numbers can erase meaningful distinctions; generic messages and library-only traces remain difficult.

## 2. Importance

The impact score is the number of distinct affected users plus twice the number of distinct users who experienced a crash, both in the latest effective reporting period. A crash user therefore counts three times, and a caught-error-only user once. Ties use the report count for that period, then stable ID. Lifetime counts are displayed but not used for ranking. This avoids historical volume and repeated reports from one user dominating current impact. The severity multiplier is a policy choice, not empirically calibrated. Unknown users count only as reports.

Duplicate-only reimports appear in import history without advancing the reporting period or changing issue lifecycle states and impact scores.

## 3. Identity

A UUID is assigned once and persisted independently of signatures. New variants can match prior representatives and then become exact signatures. This preserves identity across line changes and some renames without re-clustering history. A fingerprint-derived ID would change when code changes. Ambiguous matches create new issues rather than merging existing IDs. Complete renames with no surviving evidence cannot reliably be matched; early false matches may propagate. Tests cover line changes, wrapping, persistence and lifecycle.

## 4. Scale

Exact lookup is amortized constant time after feature extraction; fuzzy matching is proportional to candidate issues of the same exception type times the bounded representative count and comparison cost. The first bottlenecks at 1,000x scale are fuzzy comparisons, signature memory and SQLite aggregation/storage. The browser also buffers uploads. I chose SQLite and a single import transaction for simple atomic state, rather than distributed infrastructure. Next steps would be indexed candidate retrieval, bounded caches, streaming HTTP uploads and incremental aggregate tables; partitioned storage only if measurements justify it. No 1,000x benchmark was performed.
