create table dead_letters(tenant text,consumer text,seq bigint,primary key(tenant,consumer,seq));
alter table dead_letters enable row level security; create policy scope on dead_letters using (tenant=current_setting('atlas.tenant'));
