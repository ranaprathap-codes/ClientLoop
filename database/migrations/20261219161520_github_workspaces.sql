set local search_path to clientloop, pg_catalog;

-- Existing team and demo organizations have no personal owner. The API cannot
-- set this field on an existing organization or add a member to someone else's.
alter table organizations add column personal_owner uuid unique;
grant insert (id,name,personal_owner) on organizations to clientloop_app;
-- The existing own_org policy also checks the fresh transaction-local org ID.
create policy personal_signup on organizations as restrictive for insert to clientloop_app
  with check (personal_owner=nullif(current_setting('clientloop.subject',true),'')::uuid);

grant insert (organization_id,auth_user_id,name,email,role) on users to clientloop_app;
create policy personal_owner_signup on users for insert to clientloop_app
  with check (
    role='admin'
    and auth_user_id=nullif(current_setting('clientloop.subject',true),'')::uuid
    and exists (
      select 1 from organizations o
      where o.id=users.organization_id and o.personal_owner=users.auth_user_id
    )
  );
