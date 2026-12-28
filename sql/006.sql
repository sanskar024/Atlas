create table plans(tenant text,id text,resource text,digest text,before_doc jsonb,after_doc jsonb,state text,reviewer text,expires timestamptz default now()+interval '15 minutes',sandbox jsonb,primary key(tenant,id));
create table audit(tenant text,id text,actor text,state text,at_time timestamptz default clock_timestamp(),seq bigserial);
alter table plans enable row level security; create policy scope on plans using (tenant=current_setting('atlas.tenant'));
alter table audit enable row level security; create policy scope on audit using (tenant=current_setting('atlas.tenant'));
