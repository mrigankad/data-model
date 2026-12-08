<p align="center"><img src="assets/logo.png" width="88" alt="data-model logo"></p>
<h1 align="center">data-model</h1>
<p align="center">Designs a relational data model from the domain: keys, constraints, indexes from access patterns, safe migrations.</p>
<p align="center"><a href="https://github.com/mrigankad/data-model/releases"><img src="https://img.shields.io/github/v/release/mrigankad/data-model?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="data-model"></p>
## What it does
Designs a relational data model from the domain: entities and relations, keys, NOT NULL and CHECK constraints, indexes taken from access patterns, soft delete and audit decisions, money and time formats, and an expand and contract migration plan. Writes the schema as SQL DDL and lints it with a checker that flags tables without a primary key, foreign keys without an index, required-looking nullable columns, missing timestamps, naming drift, float money and missing time zones. Use when someone says "data model", "schema design", "design the tables", "ERD for", "review this DDL", "lint this schema", "database design for", or asks how to store a domain in Postgres or another relational database.

## How it works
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

## Install
```sh
git clone https://github.com/mrigankad/data-model ~/.claude/skills/data-model
```
Restart Claude Code, then ask for it by name or run `/data-model`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_ddl.py scripts/examples/schema.bad.sql
```

## The rules (16)
| # | Rule |
|---|---|
| 1 | Start from the questions the product answers |
| 2 | Every table has a primary key that never changes |
| 3 | Index every foreign key by its leading column |
| 4 | Required means NOT NULL |
| 5 | Every table has created_at and updated_at |
| 6 | Constraints live in the database |
| 7 | Indexes come from access patterns, in column order |
| 8 | Names are snake_case, plural tables, predictable columns |
| 9 | Soft delete is a decision with a partial index |
| 10 | Audit says who changed what |
| 11 | Money is an integer in minor units |
| 12 | Enums are CHECK constraints or lookup tables |
| 13 | Many-to-many has a join table with two indexed keys |
| 14 | A state column needs a CHECK, and an event table when history matters |
| 15 | JSON only for data nobody filters on |
| 16 | Migrations run in expand, backfill, contract order |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/access-pattern-worksheet.md` | access pattern worksheet |
| `references/decisions.md` | decisions |
| `references/migration-playbook.md` | migration playbook |
| `scripts/check_ddl.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
