-- The floors of the companies (spec 015). One row per key of the table
-- "companies": the floor of the AI stack the company stands on, under the
-- rule in docs/floors.md, one sentence why, and who placed it.
--
-- The key is not a foreign key: in "companies" a key stands in one row per
-- way of writing the name, so it names no single row there. The check of the
-- page compares the two tables.
--
-- Row Level Security on and no policy, as every table: only a secret key
-- reaches it.

create table company_floors (
    key text primary key,
    floor text not null,
    why text not null,
    "by" text not null
);

alter table company_floors enable row level security;
