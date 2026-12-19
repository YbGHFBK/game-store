-- Run against an upgraded disposable test database before and after the migration.
-- Explicit IDs avoid advancing the original sequences. No application rows are read.
BEGIN;
CREATE TEMP TABLE bench_products (LIKE catalog.products INCLUDING DEFAULTS INCLUDING INDEXES);
CREATE TEMP TABLE bench_orders (LIKE commerce.orders INCLUDING DEFAULTS INCLUDING INDEXES);
CREATE TEMP TABLE bench_lines (LIKE commerce.order_items INCLUDING DEFAULTS INCLUDING INDEXES);

INSERT INTO bench_products (id, owner_user_id, title, slug, product_type, status)
SELECT i, 1, 'Product ' || i, 'item-' || i, 'game',
       CASE WHEN i % 100 = 0 THEN 'pending_review' ELSE 'published' END
FROM generate_series(1, 50000) i;
INSERT INTO bench_orders (id, user_id, idempotency_key, total_amount, status)
SELECT i, i % 500 + 1, 'order-' || i, 10, 'paid' FROM generate_series(1, 50000) i;
INSERT INTO bench_lines (id, order_id, product_id, product_title, original_price, discount_percent, final_price)
SELECT i, i, i % 500 + 1, 'Game', 10, 0, 10 FROM generate_series(1, 50000) i;
ANALYZE bench_products;
ANALYZE bench_orders;
ANALYZE bench_lines;

EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM bench_products WHERE status='pending_review' ORDER BY id OFFSET 200 LIMIT 20;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM bench_orders WHERE user_id=42 ORDER BY id DESC LIMIT 20;
EXPLAIN (ANALYZE, BUFFERS)
SELECT sum(final_price) FROM bench_lines WHERE product_id=42;
ROLLBACK;
