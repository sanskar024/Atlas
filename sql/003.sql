create index inbound on edges(tenant,target);
create view live with(security_invoker=true) as select * from resources where src in ('aws','k8s') and body->>'type'<>'delete';
create view visible with(security_invoker=true) as select e.* from edges e join live a using(tenant,id) join live b on e.tenant=b.tenant and e.target=b.id where expires is null or expires>now();
