create table findings(tenant text, fingerprint text,id text,rule text,evidence jsonb,services jsonb,owner_name text,score int,status text,first_seen timestamptz default now(),last_seen timestamptz default now(), primary key(tenant,fingerprint));
alter table findings enable row level security; create policy scope on findings using (tenant=current_setting('atlas.tenant'));
