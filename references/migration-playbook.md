# Migration playbook

Schema changes ship in three phases, and the old code and the new code must both work against the schema between phases. Each phase is its own deploy or migration file.

## Phase 1: expand
Add, never remove.
- Add a new nullable column, or a new table, or a new index built concurrently.
- Postgres: `ALTER TABLE orders ADD COLUMN total_minor bigint;` (no default, so no table rewrite).
- Build indexes with `CREATE INDEX CONCURRENTLY` so writes are not blocked.
- Add the foreign key as `NOT VALID`, then `VALIDATE CONSTRAINT` in a later step.
- Deploy code that writes both the old and the new column (dual write), behind a flag if needed.

## Phase 2: backfill
Fill the new column for old rows without a long lock.
- Backfill in batches of 1,000 to 10,000 rows, ordered by primary key, committing each batch.
- Pause between batches (for example 100 ms) and watch replication lag and p95 latency.
- Record progress in a table so the job can resume after a failure.
- Verify with a query that counts rows where the old and new values disagree. Target zero before the next phase.
- Switch reads to the new column behind a flag. Compare results for a week, or for a stated number of requests.

## Phase 3: contract
Remove the old thing, after nothing reads or writes it.
- Confirm by logs or metrics that no code path reads the old column for two releases.
- Remove the dual write first, deploy, then drop the column in a later migration.
- Keep the drop in its own migration file so a rollback to the previous step is possible.

## Timing
- Expand and contract are separate deploys. Never combine a rename with the code change that uses the new name.
- Leave at least one full release cycle between expand and contract for external clients and batch jobs.

## Rollback for each phase
- Expand: drop the new column or index. Safe because nothing reads it yet.
- Backfill: stop the job. Reads still use the old column.
- Switch reads: turn the flag off. Writes still go to both columns.
- Contract: cannot be undone without a restore. This is why it waits a release. Take a snapshot before the drop.

## Common mistakes
- `ALTER TABLE ... ADD COLUMN ... DEFAULT ... NOT NULL` on a large table in older Postgres versions, which rewrites the table under a lock. Add nullable, backfill, then set NOT NULL.
- Creating an index without `CONCURRENTLY` on a live table.
- Backfilling in one transaction, which holds locks and fills the log.
- Renaming a column and changing the code in the same deploy. Old instances fail.
- Dropping a column that a batch job or a report reads. Find the readers first.
- Forgetting the rollback step for the backfill, so a bad script leaves half-converted rows with no path back.

## Checklist per migration
- [ ] Phase named (expand, backfill, switch, contract).
- [ ] Rollback step written.
- [ ] Lock impact stated (none, brief, long).
- [ ] Batch size and pause stated for backfills.
- [ ] Verification query written.
- [ ] Readers and writers of the changed object listed.
