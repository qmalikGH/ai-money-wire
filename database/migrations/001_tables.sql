-- The tables of the daily run (spec 014). Each replaces one kind of file,
-- with the columns of the file and a type for each. An empty value of a
-- file is NULL here.
--
-- Every table has Row Level Security on and no policy: only a secret key
-- reaches it. A publishable key gets no row.
--
-- A row that names a filing names one in "filings", and a filing of a deal
-- names a deal in "deals". A filing or a deal that another row names cannot
-- be deleted: a run that tries fails, instead of losing rows.
--
-- Where the files keep their rows in the order they were written, the table
-- has a column "id" that numbers the rows in that order. It is not a column
-- of the files, and the copy in data/ leaves it out.

-- The Collector (collector/data/)

create table filings (
    day date not null,
    accession text primary key,
    form text not null,
    cik bigint not null,
    company text not null,
    status text not null check (status in ('fetched', 'failed', 'nothing kept')),
    reason text,
    documents text,
    characters integer,
    main_characters integer
);

create table listed_days (
    day date primary key,
    forms text not null
);

create table collector_runs (
    id bigint generated always as identity unique,
    run text primary key,
    day date not null,
    listed integer,
    fetched integer,
    failed integer,
    requests integer,
    note text
);

-- The answers of the model (extraction/data/)

create table answers (
    accession text not null references filings,
    model text not null,
    instructions text not null,
    status text not null,
    reason text,
    label text check (label in ('yes', 'borderline', 'no')),
    quote text,
    document text,
    quote_check text,
    tokens_in integer,
    tokens_out integer,
    primary key (accession, model, instructions)
);

create table answer_runs (
    id bigint generated always as identity unique,
    run text primary key,
    filings text not null,
    model text not null,
    listed integer,
    answered integer,
    failed integer,
    sec_requests integer,
    tokens_in bigint,
    tokens_out bigint,
    cost numeric,
    note text
);

create table name_checks (
    id bigint generated always as identity primary key,
    run text not null,
    accession text not null,
    model text not null,
    instructions text not null,
    verdict text not null,
    tokens_in integer,
    tokens_out integer,
    cost numeric
);

-- A batch that was sent and is not read yet: the note the answer program
-- kept as pending-<model>-<filings>.json

create table pending_batches (
    model text not null,
    filings text not null,
    note jsonb not null,
    primary key (model, filings)
);

-- The fields of the rows of the page (fields/data/)

create table fields (
    accession text primary key references filings,
    model text not null,
    instructions text not null,
    state text not null,
    reason text,
    other_party text,
    other_party_quote text,
    other_party_document text,
    other_party_check text,
    who_pays text,
    who_pays_quote text,
    who_pays_document text,
    who_pays_check text,
    kind text,
    kind_quote text,
    kind_document text,
    kind_check text,
    amount_stated text,
    amount numeric,
    amount_unit text,
    amount_quote text,
    amount_document text,
    amount_check text,
    status text,
    status_quote text,
    status_document text,
    status_check text,
    further_agreements text,
    tokens_in integer,
    tokens_out integer
);

create table field_runs (
    id bigint generated always as identity unique,
    run text primary key,
    filings text not null,
    model text not null,
    listed integer,
    answered integer,
    failed integer,
    sec_requests integer,
    tokens_in bigint,
    tokens_out bigint,
    cost numeric,
    note text
);

create table field_name_checks (
    id bigint generated always as identity primary key,
    run text not null,
    accession text not null,
    model text not null,
    instructions text not null,
    verdict text not null,
    tokens_in integer,
    tokens_out integer,
    cost numeric
);

-- Companies and deals (deals/data/, earlier/data/deals.csv). The order of
-- the companies counts: the first row of a key gives the name the page shows

create table companies (
    id bigint generated always as identity unique,
    name text primary key,
    key text not null,
    shown text not null,
    "by" text not null
);

create table deals (
    deal text primary key,
    companies text not null,
    filings integer not null,
    first_day date not null,
    last_day date not null
);

create table deal_filings (
    deal text not null references deals,
    accession text primary key references filings,
    day date not null,
    filer text not null,
    other_party text
);

create table earlier_names (
    value text primary key,
    names text not null
);

create table earlier_deals (
    deal text primary key,
    list text not null,
    announced date,
    provider text,
    buyer text,
    financiers text,
    kind text,
    amount_usd bigint,
    status text,
    also_in text,
    sec_sources text
);

-- The daily run (daily/data/runs.csv)

create table daily_runs (
    id bigint generated always as identity unique,
    run text primary key,
    started_by text not null,
    first_day date,
    last_day date,
    fetched integer,
    answered integer,
    new_rows integer,
    new_deals integer,
    joined_deals integer,
    failed integer,
    sec_requests integer,
    cost numeric,
    cost_8k numeric,
    cost_6k numeric,
    cost_10q numeric,
    outcome text not null,
    note text
);

-- Every request to the SEC, of every program that writes here. The status
-- is the HTTP status, or a word such as "no answer"

create table sec_requests (
    id bigint generated always as identity primary key,
    run text not null,
    sent_at timestamptz not null,
    host text not null,
    address text not null,
    status text not null,
    bytes bigint,
    sha256 text
);

create index sec_requests_sent_at on sec_requests (sent_at);

-- The lock: one row while a program writes (spec 014, In scope 6)

create table writer (
    id integer primary key default 1 check (id = 1),
    holder text not null,
    since timestamptz not null
);

alter table filings enable row level security;
alter table listed_days enable row level security;
alter table collector_runs enable row level security;
alter table answers enable row level security;
alter table answer_runs enable row level security;
alter table name_checks enable row level security;
alter table pending_batches enable row level security;
alter table fields enable row level security;
alter table field_runs enable row level security;
alter table field_name_checks enable row level security;
alter table companies enable row level security;
alter table deals enable row level security;
alter table deal_filings enable row level security;
alter table earlier_names enable row level security;
alter table earlier_deals enable row level security;
alter table daily_runs enable row level security;
alter table sec_requests enable row level security;
alter table writer enable row level security;
