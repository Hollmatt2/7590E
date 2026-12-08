# Clause library check, 2026-12-08

How often the similar clauses on the review page carry the same CUAD label as the clause they were found for. For each provision: every clause in the 40 check-set contracts that CUAD's lawyers labeled with it, its 5 closest clauses by pg_trgm similarity in the other contracts of the library (27,557 clauses from 510 contracts), and how many of those 5 carry the same label. The last column is how common the label is across the whole library, for comparison.

Produced by `python manage.py check_clause_library` (core/management/commands/check_clause_library.py).

| Provision | Labeled clauses checked | Share of the 5 closest with the same label | At least one of the 5 has it | Clauses with the label in the whole library |
|---|---|---|---|---|
| Governing law | 38 | 73% | 87% | 1.6% |
| Assignment restriction | 35 | 68% | 94% | 1.7% |
| Auto-renewal | 20 | 66% | 95% | 0.7% |
| Notice period to stop renewal | 17 | 59% | 94% | 0.4% |
| Cap on liability | 49 | 54% | 82% | 1.8% |
| Audit rights | 36 | 49% | 86% | 1.4% |
| Uncapped liability | 18 | 41% | 78% | 0.5% |
| Insurance requirement | 31 | 37% | 55% | 1.0% |
| Termination for convenience | 25 | 22% | 40% | 0.8% |
| Change of control | 22 | 19% | 45% | 0.7% |
