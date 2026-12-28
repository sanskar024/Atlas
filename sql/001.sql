create table inbox(tenant text,event text,seq bigserial,body jsonb not null, primary key(tenant,event));
create table quarantine(tenant text, reason text, at_time timestamptz default now());
alter table inbox enable row level security;
alter table quarantine enable row level security;
create policy isolation on inbox using(tenant=current_setting('atlas.tenant'));
create policy isolation on quarantine using(tenant=current_setting('atlas.tenant'));
