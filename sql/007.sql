alter table findings add column acknowledged boolean not null default false;
create function reset_ack() returns trigger language plpgsql as $$
begin
if old.status<>new.status or old.evidence->'actual' is distinct from new.evidence->'actual' then new.acknowledged=false; end if;
return new;
end $$;
create trigger reset_ack before update on findings for each row execute function reset_ack();
