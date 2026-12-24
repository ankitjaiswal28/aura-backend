# Database Migrations — Liquibase

This project uses **Liquibase** for schema management, following the same
convention as other Hridayam Soft projects (e.g. ecm-backend): an XML
master changelog including versioned, formatted-SQL changeset files.

## Folder structure
```
db/
├── liquibase.properties.example  # copy to liquibase.properties (gitignored)
└── changelog/
    ├── db.changelog-master.xml     # includes each versioned file, in order
    └── v0-init-schema.sql           # initial schema — all 10 core tables
```

Verified end-to-end against a real Postgres 16 database: `v0-init-schema.sql`
applies cleanly (10 changesets, one per table) and rolls back cleanly.

## Naming convention for future changes
Follow the same pattern as `ecm-backend/services/application_service/changelog`:
- `v0-init-schema.sql` — already created, don't edit after it's been applied anywhere
- `v1-<description>.sql`, `v2-<description>.sql`, etc. — one file per logical change, added to `db.changelog-master.xml` in order
- Each file uses Liquibase's **formatted SQL** style:
  ```sql
  --liquibase formatted sql

  --changeset ankit:11
  ALTER TABLE tasks ADD COLUMN priority SMALLINT;
  --rollback ALTER TABLE tasks DROP COLUMN priority;
  ```
- Every changeset needs its own `--rollback` line: Liquibase cannot work one out
  for formatted SQL.
- Never edit an already-applied changeset — Liquibase tracks each one by
  file+id+author in the `databasechangelog` table; a modified already-run
  changeset causes a checksum mismatch on the next `update`.

## Prerequisites
- Java 11+ (Liquibase requires a JVM)
- Liquibase CLI installed and on your PATH
- PostgreSQL running locally (or your dev connection string)
- The Postgres JDBC driver on Liquibase's classpath

## Apply all changesets
Copy `liquibase.properties.example` to `liquibase.properties` (gitignored),
fill in your username, password and JDBC driver path, then from the `db/` folder:
```
liquibase --classpath=<path-to-postgresql-jdbc.jar> update
```

Or without relying on the properties file:
```
liquibase ^
  --changelog-file=changelog/db.changelog-master.xml ^
  --url="jdbc:postgresql://localhost:5432/aura" ^
  --username=<your-db-user> ^
  --password=<your-db-password> ^
  --classpath=<path-to-postgresql-jdbc.jar> ^
  update
```

## Roll back everything (dev/testing only)
```
liquibase --classpath=<path-to-postgresql-jdbc.jar> rollback-count 10
```

## Why Liquibase, and why this exact structure
Liquibase is the team's standard migration tool across projects. This
repo mirrors the same master-XML + versioned-SQL-file convention used in
`ecm-backend` so the workflow is identical no matter which project you're
in — no Alembic, no separate migration system just for AURA.
