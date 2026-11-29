-- D5 联调修复：
-- 1) 注册后自动创建 profiles 行（否则 tasks.creator_id 外键失败，发不了委托）
-- 2) 允许已登录用户接单：把 pending 且无人认领的委托 assignee_id 设为自己

-- 1. 自动建 profile
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, nickname, contact)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'nickname', split_part(new.email, '@', 1)),
    null
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user();

-- 回填已注册但缺 profile 的账号
insert into public.profiles (id, nickname)
select id, split_part(coalesce(email, 'user'), '@', 1)
from auth.users
on conflict (id) do nothing;

-- 2. 接单策略：pending 且无人认领的委托，允许登录用户把自己设为 assignee
drop policy if exists "authenticated can claim pending tasks" on public.tasks;
create policy "authenticated can claim pending tasks"
on public.tasks
for update
to authenticated
using (status = 'pending' and assignee_id is null)
with check (assignee_id = auth.uid());

-- 3. 授权（与 0001 之后的 GRANT 保持一致，幂等）
grant select on all tables in schema public to anon;
grant select, insert, update, delete on all tables in schema public to authenticated;
