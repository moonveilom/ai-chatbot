-- Part 4, Database. Run in Supabase: SQL Editor. Safe to run again, no data is deleted.
create table if not exists chat_logs (
  id bigint generated always as identity primary key,
  session_id text,
  user_message text not null,
  bot_reply text,
  created_at timestamptz default now()
);

alter table chat_logs add column if not exists model text;
alter table chat_logs add column if not exists response_ms integer;

create index if not exists chat_logs_created_at_idx on chat_logs (created_at desc);

-- Row level security with no policies: only the backend's secret key can read or write
alter table chat_logs enable row level security;

notify pgrst, 'reload schema';
