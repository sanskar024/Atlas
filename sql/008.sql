alter table edges drop constraint edges_pkey;
alter table edges add column origin text not null default 'snapshot';
alter table edges add primary key(tenant,id,target,relation,origin);
create table aliases(tenant text,event text,primary key(tenant,event),foreign key(tenant,event) references inbox);
alter table aliases enable row level security;
create policy scope on aliases using(tenant=current_setting('atlas.tenant'));
