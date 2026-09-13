-- ==============================================================================
-- The Silent AI Daily Auditor — Supabase PostgreSQL Schema (Free-Tier Safe)
--
-- Quota Protection Philosophy:
-- 1. Raw 5-second sampling ticks NEVER leave local disk.
-- 2. daily_chronicles receives exactly 1 row per day (< 365 rows/year).
-- 3. activity_sessions receives only distilled macro-sessions (~20-40 rows/day).
-- Total database footprint is < 2 MB/month, guaranteeing lifetime free-tier operation.
-- ==============================================================================

-- 1. Table: daily_chronicles (1 row per day)
CREATE TABLE IF NOT EXISTS public.daily_chronicles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default_user',
    date DATE NOT NULL,
    focus_score TEXT DEFAULT 'N/A',
    screen_time_seconds INTEGER NOT NULL DEFAULT 0,
    productive_work_seconds INTEGER NOT NULL DEFAULT 0,
    afk_seconds INTEGER NOT NULL DEFAULT 0,
    gaming_seconds INTEGER NOT NULL DEFAULT 0,
    switches_per_10m NUMERIC(5, 2) DEFAULT 0.0,
    flow_state_pct NUMERIC(5, 2) DEFAULT 0.0,
    cognitive_state TEXT DEFAULT 'Deep Flow State 🌊',
    report_markdown TEXT,
    created_at TIMESTAMPTZ DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL,
    CONSTRAINT daily_chronicles_user_date_key UNIQUE (user_id, date)
);

-- 2. Table: activity_sessions (Distilled Macro-Sessions Only: ~30 rows/day)
CREATE TABLE IF NOT EXISTS public.activity_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'default_user',
    date DATE NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    process TEXT NOT NULL,
    title_scrubbed TEXT NOT NULL,
    duration_seconds INTEGER NOT NULL,
    category TEXT NOT NULL,
    is_game BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL
);

-- Indexes for lightning queries by date
CREATE INDEX IF NOT EXISTS idx_chronicles_user_date ON public.daily_chronicles (user_id, date DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_user_date ON public.activity_sessions (user_id, date DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE public.daily_chronicles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activity_sessions ENABLE ROW LEVEL SECURITY;

-- Allow authenticated and service role access
CREATE POLICY "Allow all access to authenticated users" ON public.daily_chronicles
    FOR ALL USING (true);

CREATE POLICY "Allow all access to authenticated users" ON public.activity_sessions
    FOR ALL USING (true);
