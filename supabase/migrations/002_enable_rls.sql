-- Apply this migration to existing Supabase projects that ran 001 before RLS
-- was enabled. The backend uses SUPABASE_SERVICE_KEY, which bypasses RLS;
-- browser and public API clients have no policies and therefore no data access.

ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chunks ENABLE ROW LEVEL SECURITY;
