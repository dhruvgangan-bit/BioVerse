-- Keep attribution with every source imported into BioVerse.
ALTER TABLE public.documents
  ADD COLUMN IF NOT EXISTS author TEXT,
  ADD COLUMN IF NOT EXISTS licence TEXT;
