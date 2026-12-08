# Access pattern worksheet

Fill this in before writing any index. One row per query the product runs often, or once an hour or more. Rare admin queries can use a full scan with a stated limit.

| # | Query in words | Frequency per minute at peak | Filter columns (equality) | Range column | Sort | Index columns in order | Notes |
|---|---|---|---|---|---|---|---|
| 1 | Customer's orders, newest first | 400 | account_id | created_at | created_at desc | (account_id, created_at) | keyset pagination on created_at, id |
| 2 | Open orders for a warehouse | 60 | warehouse_id, status | none | placed_at asc | (warehouse_id, status, placed_at) | partial index if status 'open' is the only live state |
| 3 | Order by business reference | 30 | reference | none | none | unique (reference) | business key, unique constraint |
| 4 | Lines for an order | 900 | order_id | none | line_no | (order_id, line_no) | primary key already covers (order_id, line_no) |

## Rules for turning a row into an index
1. Equality columns first, in any order among themselves. Put the most selective one first when the others are not equality-filtered elsewhere.
2. One range column, last among the filters.
3. Sort columns after the filters, in the sort direction the query uses. Postgres can scan an index backwards, so `desc` is rarely needed.
4. Include columns the query returns only when a covering index is worth the write cost. State the number.
5. A foreign key also gets an index on its leading column, even when no query filters on it, because deletes and joins need it.
6. A partial index is right when most rows are never queried (for example, only `status = 'open'` rows are polled).

## Worked example
Product question: "Show the account's paid orders from the last 90 days, newest first, 50 per page."

SQL the service runs:
```sql
SELECT id, total_minor, currency, placed_at
FROM orders
WHERE account_id = $1
  AND status = 'paid'
  AND placed_at >= now() - interval '90 days'
  AND (placed_at, id) < ($2, $3)
ORDER BY placed_at DESC, id DESC
LIMIT 50;
```

Index: `CREATE INDEX orders_account_status_placed_idx ON orders (account_id, status, placed_at DESC, id DESC);`

Why this order: `account_id` and `status` are equality, `placed_at` is the range and the sort, `id` is the tie breaker for keyset pagination. The index serves the whole query without a sort step.

Check it with `EXPLAIN (ANALYZE, BUFFERS)` on a copy with production-sized data. Write the measured time next to the index, for example "p95 9 ms on 40 million rows, 2026-11-20".

## Common mistakes
- An index on every column "for flexibility". It slows every write and is rarely used.
- Offset pagination on a list that grows. Use keyset with a unique sort key.
- A range column placed before an equality column. The index then scans far more rows than needed.
- Forgetting the foreign key index, so deletes on the parent table lock and scan the child.
