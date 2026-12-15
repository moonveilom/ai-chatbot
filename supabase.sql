create table if not exists chat_logs (
  id bigint generated always as identity primary key,
  session_id text,
  user_message text not null,
  bot_reply text,
  created_at timestamptz default now()
);

-- Cədvəli yalnız backend (service_role açarı) oxuyub yazsın
alter table chat_logs enable row level security;
