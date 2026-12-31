-- The exchange rates that turn an amount into US dollars (spec 025). One row
-- per filing day and currency that a deal needs: the units of the currency
-- and the US dollars for one euro, as the European Central Bank published
-- them on "rate_day", the filing day or the last working day before it. The
-- rule is docs/rates.md.
--
-- Row Level Security on and no policy, as every table: only a secret key
-- reaches it.

create table exchange_rates (
    day date not null,
    currency text not null,
    rate_day date not null,
    per_euro numeric not null,
    dollars_per_euro numeric not null,
    primary key (day, currency)
);

alter table exchange_rates enable row level security;
