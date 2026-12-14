-- The seats of the companies (spec 015, In scope 8). One row per key of the
-- table "companies" that has a seat: the city, the region, the country and
-- the postcode of the head office, who gave it, and why.
--
-- "by" is "SEC" for the business address in the SEC's JSON service, kept as
-- the SEC writes it: "region" is its code of the state or country, such as
-- "WA" or "L3", and "country" its name for it. "by" is "Claude" for a seat
-- Claude gave by hand, under docs/seats.md, with one sentence why. No row
-- holds a street or a phone number.
--
-- The key is not a foreign key, for the reason in 002_company_floors.sql.
--
-- "listed_as" is empty, unless the lists of page/geo/ do not find the SEC's
-- city: then Claude names the place of the lists that stands for it, and
-- "why" says why, in one sentence.
--
-- An empty value is stored as null, as in every table (database/tables.py).
--
-- Row Level Security on and no policy, as every table: only a secret key
-- reaches it.

create table company_seats (
    key text primary key,
    city text,
    region text,
    country text,
    postcode text,
    listed_as text,
    "by" text not null,
    why text
);

alter table company_seats enable row level security;
