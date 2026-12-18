# PostgreSQL query plans

Run `psql -v ON_ERROR_STOP=1 -f backend/tests/integration/query_plans.sql` against a disposable test database at revisions `559204b4c2d8` and `6dc447e10859`. Set the test connection with the usual psql environment variables. The script clones the indexes into temporary tables, generates 50,000 rows per table, refreshes statistics and rolls back.

| Query | Before | After |
| --- | --- | --- |
| Pending review, skip 200 and take 20 | Primary key scan discarded 21,780 rows, 12.522 ms | Index scan on (status, id) read 220 matches, 0.591 ms |
| Latest 20 orders for one user | Bitmap heap scan and top-N sort, 0.421 ms | Backward index scan on (user_id, id) stopped at 20, 0.031 ms |
| Sum of line prices for one product | Sequential scan discarded 49,900 rows, 6.702 ms | Bitmap index and heap scans for 100 matches, 0.179 ms |

These are single local EXPLAIN ANALYZE runs on synthetic data. Compare the rows visited and sort operations. Timing and planner choices depend on cache state and data distribution. The last query isolates the foreign key lookup, without any order status filters. The existing unique index on (order_id, product_id) starts with order_id and did not avoid the sequential scan.

## ORM round trips

With an empty SQLAlchemy identity map, 60 published games with current embeddings and a limit of 10, similar_products used 13 SELECTs before and 8 after the change. The old code loaded the source and all candidate objects with their relationships before loading the final cards. The new code reads the source type, vectors of that type, category links and platforms in four queries. Only the final cards need the remaining four queries. Ranking still scans the vectors in memory.

Run `python -m pytest -q backend/tests/integration/test_query_budget.py` to check the SELECT counts and page boundaries.
