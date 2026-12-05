# Genie Space IQ Scan - `01f1e477314b1903a4212843cf0dabf1`

**Score:** 8 / 12  |  **Maturity:** Not Ready

## Checks

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Data sources exist | PASS | 0 table(s), 4 metric view(s) configured |
| 2 | Table descriptions | PASS | No tables to describe (metric-view-only space) |
| 3 | Column descriptions | FAIL | 0/26 configured columns have descriptions (0%) - 50%+ required - advisory: no column synonyms defined |
| 4 | Text instructions | PASS | 1988 chars of instructions across 1 block(s) |
| 5 | Join specifications | FAIL | 0 join spec(s) for 4 data sources - define at least one join |
| 6 | Data source count 1-12 | PASS | 4 data source(s) |
| 7 | 8+ example SQLs | PASS | 10 example SQL(s) |
| 8 | SQL snippets | WARN | 1 filter(s), 0 measure(s), 0 expression(s), 5 function(s) - consider adding measures |
| 9 | Entity/format matching | PASS | 26 column(s) with entity/format matching enabled (RLS-tainted tables not evaluated offline) |
| 10 | 10+ benchmark questions | PASS | 16 benchmark question(s) |
| 11 | Optimization workflow completed | FAIL | No optimization_run found - run an optimization workflow |
| 12 | Optimization accuracy >= 85% | FAIL | No optimization accuracy available |

## Findings (5)

- [FAIL] Check 3 - Column descriptions: 0/26 configured columns have descriptions (0%) - 50%+ required - advisory: no column synonyms defined
- [FAIL] Check 5 - Join specifications: 0 join spec(s) for 4 data sources - define at least one join
- [FAIL] Check 11 - Optimization workflow completed: No optimization_run found - run an optimization workflow
- [FAIL] Check 12 - Optimization accuracy >= 85%: No optimization accuracy available
- [WARN] Check 8 - SQL snippets: 1 filter(s), 0 measure(s), 0 expression(s), 5 function(s) - consider adding measures

## Ranked next steps

1. Check 3 - Column descriptions: Add column descriptions and synonyms (Lever 1: Tables & Columns).
2. Check 5 - Join specifications: Add join specifications between related tables (Lever 4: Joins).
3. Check 11 - Optimization workflow completed [manual]: Run an optimization workflow. Not a config lever.
4. Check 12 - Optimization accuracy >= 85% [manual]: Raise optimization accuracy to >=85% by iterating. Not a config lever.
5. Check 8 - SQL snippets: Add reusable SQL snippets: filters, measures, expressions (Lever 6).

