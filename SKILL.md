---
name: data-model
description: |
  Designs a relational data model from the domain: entities and relations, keys, NOT NULL and CHECK constraints, indexes taken from access patterns, soft delete and audit decisions, money and time formats, and an expand and contract migration plan.
  Writes the schema as SQL DDL and lints it with a checker that flags tables without a primary key, foreign keys without an index, required-looking nullable columns, missing timestamps, naming drift, float money and missing time zones.
  Use when someone says "data model", "schema design", "design the tables", "ERD for", "review this DDL", "lint this schema", "database design for", or asks how to store a domain in Postgres or another relational database.
metadata:
  version: "1.0.0"
---

# Data model

## Why it exists
Schemas outlive the code that first used them. A missing index turns a quiet table into a slow report, a nullable `email` lets two rows disagree about the same person, a float `price` loses cents, and a column rename in one deploy breaks the old version still running. These mistakes cost little on day one and a lot on day five hundred. The fix is a small set of rules applied to every table, and a schema that is written from the questions the product must answer rather than from the screens.

The skill produces the schema as DDL, a short note on each decision, and a migration plan. The checker keeps the DDL honest on the rules that are easy to forget.

## Working rules
- Access patterns drive indexes. An index with no query behind it is write cost with no benefit.
- Constraints belong in the database. A rule enforced only in application code will be broken by the next script that writes to the table.
- Names are snake_case and fixed once. Renaming a table later costs a migration.
- Decisions are written with a reason: soft delete, audit, money, enums and JSON each get one sentence.
- The DDL is the source of truth. Diagrams and prose follow it, not the reverse.
- A column name is a promise to every query written later. Name it for the domain meaning, not the label on a screen.
- Write the DDL in the order it runs, in one file per schema version, so a reviewer reads it top to bottom and sees every table once.
- Every decision a future engineer would question gets its reason in the decisions list, written in the same sentence as the decision.

## How to work
1. **Scope gate.** Write the domain in two sentences, the top five read and write paths with expected frequency, and the database engine and version. If the engine is unknown, write the DDL for PostgreSQL and say so. Stop and ask if the access patterns are missing, because indexes cannot be chosen without them.
2. **Find the entities.** One noun per table, from the domain. Mark each as a core entity, a join table, an event log, or a lookup.
3. **Draw the relations.** One-to-many, many-to-many, and optional links. Write the cardinality in words.
4. **Choose keys.** Surrogate primary key per table (uuid or bigint identity). Natural keys become unique constraints, never primary keys. Write the business key for each table in one line, so the unique constraint has a stated reason.
5. **Write the constraints.** NOT NULL for every required field, CHECK for ranges and short enums, UNIQUE for business keys, foreign keys with a stated ON DELETE.
6. **Derive indexes.** For each access pattern, write the index columns in the order equality, range, sort. Index every foreign key by its leading column.
7. **Decide soft delete and audit.** One sentence each, with the reason, using `references/decisions.md`.
8. **Write the DDL** to `schema.sql`. Then run `python scripts/check_ddl.py schema.sql`. Fix every FAIL. Decide on each WARN and write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
9. **Write the migration plan** for any existing table, using `references/migration-playbook.md`.
10. **Return** the DDL path, the access pattern table, the decisions, the migration plan and the checker output.

## Output spec
A markdown note with these sections, in this order:
- **Domain and engine**: two sentences and the database version.
- **Access patterns**: a table with the query, frequency, filters, sort, and the index that serves it.
- **Entities and relations**: each table with its purpose and its relations in words.
- **Decisions**: keys, money, time, soft delete, audit, enums, JSON, with one sentence each.
- **Schema**: the path to `schema.sql`. The file must:
  - Create every table with an explicit primary key, and every foreign key with an ON DELETE rule.
  - Put each index in the file that creates its table, or directly after it, so the reader sees the access plan next to the table.
  - Use the same identifier case throughout, so the checker and the database agree on names.
- **Migration plan**: steps in expand, backfill, contract order, with the batch size and the rollback step.
  - Each step states its lock impact (none, brief, or long) and the window it runs in.
  - Each step names the readers and writers of the object it changes.
- **Check**: checker score and each WARN kept, with the reason.
- **Open questions**: numbered, with an owner.

## 1. Start from the questions the product answers
Before: a table for each screen, with the screen's fields in it.
After: a table per entity, and a list of the five questions the product must answer, each answered by a query the index plan covers.
Good: "Which open invoices are overdue for this account?" drives an index on `(account_id, status, due_on)`.
Bad: a `dashboard_data` table because the dashboard needed one call.

## 2. Every table has a primary key that never changes
Before: `email text PRIMARY KEY`, which breaks the day someone changes an email.
After: `id uuid PRIMARY KEY DEFAULT gen_random_uuid()`, with `email text NOT NULL UNIQUE`.
The checker fails any table without a primary key.

## 3. Index every foreign key by its leading column
Before: `order_id bigint REFERENCES orders (id)` with no index, so deleting an order scans the child table.
After: `CREATE INDEX order_lines_order_id_idx ON order_lines (order_id);`
A foreign key counts as covered when the index starts with that column. The checker fails an uncovered foreign key.

## 4. Required means NOT NULL
Before: `email text` with the application enforcing presence.
After: `email text NOT NULL`. The checker fails `id`, `created_at` and `updated_at` when nullable, and warns on `name`, `email`, `status`, `title`, `slug`, `currency` and `code` when nullable.
A nullable column that is truly optional gets a comment that says so.

## 5. Every table has created_at and updated_at
Before: a table with no timestamps, so nobody can answer "when did this change".
After: `created_at timestamptz NOT NULL DEFAULT now()` and `updated_at timestamptz NOT NULL DEFAULT now()`, with `updated_at` set by the application or a trigger. Both are stored in UTC.

## 6. Constraints live in the database
Before: `status` is any text, and the API layer checks it.
After: `status text NOT NULL CHECK (status IN ('draft', 'placed', 'paid', 'cancelled'))`. Foreign keys name their ON DELETE rule. Business keys get UNIQUE constraints.
Every rule that a second writer could break belongs in a constraint.

## 7. Indexes come from access patterns, in column order
Before: one index per column because "it might be useful".
After: for `WHERE account_id = $1 AND state = 'paid' ORDER BY created_at DESC LIMIT 50`, the index is `(account_id, state, created_at)`. Equality columns first, then the range, then the sort.
Every index has a query named next to it. Unused indexes are removed after a month of stats.

## 8. Names are snake_case, plural tables, predictable columns
Before: `Customer`, `orderLines`, `Created`, `isActive` as text.
After: `customers`, `order_lines`, `created_at`, `is_active boolean`. Foreign keys are `<entity>_id`. Instants end in `_at`, dates end in `_on`. The checker warns on mixed casing and on mixed plural and singular table names.

## 9. Soft delete is a decision with a partial index
Before: `deleted_at` added to every table because it seemed safe, with unique constraints that still count deleted rows.
After: soft delete only where the business needs restore or audit. `deleted_at timestamptz` nullable. Unique business keys use a partial index: `CREATE UNIQUE INDEX ... WHERE deleted_at IS NULL`. Every query has the filter, enforced by a view or the data layer.

## 10. Audit says who changed what
Before: `updated_at` only, so nobody knows who changed a price.
After: `created_by` and `updated_by` columns for everyday tables. For regulated or money data, an append-only events table with actor, old value, new value and time. Events are never updated or deleted.

## 11. Money is an integer in minor units
Before: `price float` (the checker fails it) or `price numeric(10,2)` shared across currencies.
After: `price_minor bigint NOT NULL CHECK (price_minor >= 0)` and `currency char(3) NOT NULL`. Conversion happens at the edge with a stated rate and time.

## 12. Enums are CHECK constraints or lookup tables
Before: a free text column with eight values nobody agreed on.
After: a CHECK constraint for short, stable sets that change with a deploy. A lookup table with a foreign key for sets that operations change without a deploy. Write which one and why.

## 13. Many-to-many has a join table with two indexed keys
Before: a comma-separated list of tag ids in a text column.
After: `CREATE TABLE order_tags (order_id uuid REFERENCES orders (id) ON DELETE CASCADE, tag_id uuid REFERENCES tags (id) ON DELETE CASCADE, PRIMARY KEY (order_id, tag_id));` plus an index starting with `tag_id`, because the primary key already covers `order_id`.

## 14. A state column needs a CHECK, and an event table when history matters
Before: a status column changed in place with no record of the path it took.
After: the status column has a CHECK for its states. If transitions matter (refunds, approvals, disputes), an events table records each transition, its actor and its time.

## 15. JSON only for data nobody filters on
Before: `attributes jsonb` holding `customer_tier`, which is then filtered on in every report.
After: promote any field that appears in a WHERE, ORDER BY or JOIN to a real column. JSON stays for truly open-ended payloads, such as a raw provider response, and is never the only home of a required field.

## 16. Migrations run in expand, backfill, contract order
Before: `ALTER TABLE orders RENAME COLUMN total TO total_minor` in the same deploy as the code that reads it.
After: add `total_minor` (expand), backfill in batches of 1,000 rows with a stated pause, switch the reads behind a flag, then drop `total` two releases later (contract). Each step has a rollback. See `references/migration-playbook.md`.

## Questions this role asks before designing
- Which three questions does the product answer most often, and how fast must each answer be?
- Which field, if wrong, would cause a legal or money problem?
- Which rows are deleted for real, and which must be recoverable for a year?
- What is one row in plain words?
- Which table will grow fastest, and what is its retention?

## When not to act
- The engine is a document store or a key-value store. The rules about keys and indexes change. Ask the user to confirm the target before applying this skill.
- The task is a one-table change with a clear migration. Review the DDL against rules 2, 4 and 5 and stop there.
- The schema belongs to a vendor product the user cannot change. Write the questions for the vendor instead.
- The data is analytics-only and loaded in bulk. Use a warehouse model with its own rules, not OLTP indexes.

## What to return
- The DDL path, the access pattern table and the decisions list.
- The checker score, for example "Score: 96/100", and each WARN kept with one sentence on why.
- The migration plan with batch size and rollback.
- One status line: `DONE`, `DONE_WITH_CONCERNS` (name each concern), or `BLOCKED` (name the missing access patterns).

## References
- `references/decisions.md`: one-page guide for keys, money, time, soft delete, audit, enums and JSON, with the reason for each default.
- `references/access-pattern-worksheet.md`: a worksheet that turns queries into index columns, with a worked example.
- `references/migration-playbook.md`: expand, backfill and contract steps, batch sizes, rollback, and the common mistakes.
- `scripts/check_ddl.py`: dependency-free linter for a SQL DDL file. Samples are in `scripts/examples/`.
