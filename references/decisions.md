# Decisions guide

Each default below comes with the reason. Override a default only with a sentence that says why.

## Keys
- Default: `id uuid PRIMARY KEY DEFAULT gen_random_uuid()` (or UUIDv7 from the application for better index locality). Bigint identity is fine for single-node systems that never merge data.
- Never use an email, a username, a national id or a sku as the primary key. They change, and they are reused.
- Expose the id to clients as an opaque string. Do not expose sequence numbers.

## Money
- Store `amount_minor bigint` with the currency code `char(3)` next to it.
- Never use `float` or `double precision`. Rounding errors appear in sums.
- `numeric(p,s)` is acceptable for rates and fees where a fraction of a minor unit matters. Say so in the decision.
- A table of prices in several currencies has the currency on every row, not on the table.

## Time
- Use `timestamptz` for every instant. It is stored in UTC and converted on display.
- Use `date` for calendar dates that have no instant (a birthday, a due date in the buyer's local calendar). Name it `*_on`.
- Never store local time without a zone. The `timestamp` type silently drops the zone.
- Set `created_at` with `DEFAULT now()`. Set `updated_at` in the application or with a trigger, and test it.

## Soft delete
- Use it when the business needs restore, a legal hold, or an audit of deleted rows. Otherwise hard delete and keep an event log.
- Column: `deleted_at timestamptz` nullable.
- Every unique business key becomes a partial unique index with `WHERE deleted_at IS NULL`.
- Every read path filters deleted rows, enforced in one place (a view or a repository method). A forgotten filter shows deleted data to users.
- Soft-deleted rows grow the table. Write the purge rule (for example, after 7 years).

## Audit
- Everyday tables: `created_by` and `updated_by` as foreign keys to the actor table, or as text ids when the actor may be external.
- Regulated or money-moving data: an append-only events table with `(entity_id, actor_id, action, before jsonb, after jsonb, occurred_at)`.
- Do not update or delete audit rows. Restrict the role that writes them.

## Enums
- CHECK constraint when the set is short (under about 10 values), stable, and changes only with a deploy.
- Lookup table with a foreign key when operations add or retire values without a deploy, or when each value has attributes (label, sort order, active flag).
- Native `ENUM` types are hard to change in a migration. Prefer CHECK or a lookup table.

## JSON
- Use `jsonb` for payloads that are stored and returned as a whole, such as a provider response or a user preference blob.
- Any field that appears in a WHERE, ORDER BY, JOIN or GROUP BY becomes a column.
- A required field is never only inside JSON.

## Text
- `text` with a CHECK on length when the business sets a limit (`CHECK (char_length(name) BETWEEN 1 AND 200)`). Do not use `varchar(255)` as a habit.
- Normalise emails and codes to a known case on write, and make the unique constraint use the normalised value.

## Booleans
- Prefix with `is_` or `has_`. Make them `NOT NULL DEFAULT false` unless a third state is real. A third state is a sign the column should be a status.
