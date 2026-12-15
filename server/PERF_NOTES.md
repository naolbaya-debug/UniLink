# Browse Performance Notes — UniLink v1.1

## Benchmark setup and result

The browse query is `_BROWSE_SQL` in `app/routes/browse.py`. I benchmarked it
against a rolled-back test-database transaction containing 10,000 synthetic
users (5,000 per gender) and 80,000 `user_keywords` rows (8 keywords per user).
The query ran `ANALYZE` on the benchmark tables and used `EXPLAIN (ANALYZE,
BUFFERS)`. The transaction was rolled back, so benchmark rows were not retained.

Observed on this local test database:

- 10,000 users and 80,000 user-keyword links in the benchmark transaction.
- 5,000 opposite-gender candidate rows passed the main eligibility filters.
- PostgreSQL used a top-N heapsort to return the best 20.
- Execution time: about 472 ms; 118,193 shared buffer hits.
- `user_keywords_pkey` was used for the candidate-user and caller-user lookups.
  The caller keyword lookup ran once; candidate lookup ran for eligible users.
- `keywords_pkey` was used for keyword name lookups.
- `users` used a sequential scan at this 10k benchmark size. Tiny/empty safety
  tables also used sequential scans where that was cheaper for the planner.

The exact timings depend on hardware, cache state, PostgreSQL version and test
data. This is a reproducible scale check, not a production latency guarantee.

## Reading the plan

Read `EXPLAIN ANALYZE` from the bottom upward for the plan operations and their
actual row counts/times; parent nodes combine their child results. `loops`
shows how many times a correlated operation ran. `Buffers: shared hit` means
PostgreSQL found pages in its shared cache, while reads require storage access.
The final `Limit` and `Sort Method: top-N heapsort` show PostgreSQL retaining
only the best 20 candidates rather than fully sorting all candidates.

The `user_keywords_pkey (user_id, keyword_id)` index supports lookup by
`user_id` because that is its leading column. The plan showed it used for the
caller and candidates. The separate `user_keywords(keyword_id)` index supports
reverse keyword lookups, but this query plan mainly enters by user ID. The
`keywords_pkey` lookup obtains names for shared IDs.

The shared-keyword calculation is a `LEFT JOIN LATERAL` aggregate correlated to
each eligible candidate. It counts the intersection with the caller's keyword
set and aggregates only matching names in alphabetical order. A caller with no
keywords gets count zero and an empty array because the outer lateral join
preserves each candidate.

## One optimization to try if scoring is slow

The plan's repeated candidate-keyword subquery is the main scale-sensitive
piece. Read the caller's keyword IDs once into a CTE (or fetch them in Python
and pass them as a bound integer array), then join candidate `user_keywords`
rows against that set and aggregate by candidate user ID in one grouped pass.
Compare plans and timings before adopting it; the current 20-row response is
small, but scoring currently examines candidates before the final limit.
