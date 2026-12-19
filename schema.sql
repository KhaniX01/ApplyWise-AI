-- Run in Supabase SQL Editor. Auth users are isolated by RLS.
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  created_at timestamptz default now()
);
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  file_name text not null, storage_path text not null,
  file_size bigint default 0, status text default 'uploaded',
  uploaded_at timestamptz default now()
);
create table if not exists public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete cascade,
  file_name text not null, page_number integer not null,
  content text not null, embedding jsonb not null
);
create table if not exists public.chat_history (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content text not null, created_at timestamptz default now()
);
create table if not exists public.saved_opportunities (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null, organization text, details text,
  created_at timestamptz default now()
);
create table if not exists public.applications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  opportunity_name text not null, organization text,
  deadline date, status text not null default 'Planning',
  notes text, updated_at timestamptz default now()
);

alter table public.profiles enable row level security;
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
alter table public.chat_history enable row level security;
alter table public.saved_opportunities enable row level security;
alter table public.applications enable row level security;

create policy "profile own rows" on public.profiles for all using (auth.uid() = id) with check (auth.uid() = id);
create policy "documents own rows" on public.documents for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "chunks own rows" on public.document_chunks for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "chat own rows" on public.chat_history for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "saved own rows" on public.saved_opportunities for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "applications own rows" on public.applications for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('user-documents','user-documents',false,15728640,array['application/pdf'])
on conflict (id) do nothing;
create policy "users upload own documents" on storage.objects for insert to authenticated
with check (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);
create policy "users read own documents" on storage.objects for select to authenticated
using (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);
create policy "users delete own documents" on storage.objects for delete to authenticated
using (bucket_id='user-documents' and (storage.foldername(name))[1]=auth.uid()::text);

-- Create a profile row automatically after signup.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles(id, full_name)
  values (new.id, new.raw_user_meta_data->>'full_name')
  on conflict (id) do nothing;
  return new;
end;
$$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
for each row execute procedure public.handle_new_user();
