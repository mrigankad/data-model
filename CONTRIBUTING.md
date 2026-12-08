# Contributing

## Adding a lint rule
1. Write a function that takes the parsed tables dictionary and returns `(status, message)`.
2. Add it to `RULES` in `scripts/check_ddl.py`. The score is computed over `RULES`.
3. Confirm `scripts/examples/schema.sample.sql` still scores 100 and `scripts/examples/schema.bad.sql` fails the new rule.
4. Add the rule's reason to `references/decisions.md` so the rule and the guidance match.

## Parser limits
The parser handles CREATE TABLE, CREATE INDEX, and ALTER TABLE ... ADD constraints written in standard PostgreSQL style. It does not handle stored procedures, triggers, partitioned tables with their own syntax, or dialect-specific types beyond reading them as text. Say so in the note when the DDL uses them.

## Testing the linter
```sh
python -I scripts/check_ddl.py scripts/examples/schema.sample.sql
python -I scripts/check_ddl.py scripts/examples/schema.bad.sql
```

## Style
Plain words, no em or en dashes, no company or product names. Examples use invented domains.
