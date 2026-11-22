-- Align an existing documents table with BioVerse's source metadata schema.
ALTER TABLE public.documents
  ADD COLUMN IF NOT EXISTS title TEXT,
  ADD COLUMN IF NOT EXISTS source TEXT,
  ADD COLUMN IF NOT EXISTS source_id TEXT,
  ADD COLUMN IF NOT EXISTS url TEXT,
  ADD COLUMN IF NOT EXISTS scraped_at TIMESTAMPTZ DEFAULT now();

-- Existing document text and embeddings now live in the chunks table.
ALTER TABLE public.documents
  ALTER COLUMN content DROP NOT NULL,
  ALTER COLUMN embedding DROP NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS documents_source_source_id_key
  ON public.documents (source, source_id);

ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chunks ENABLE ROW LEVEL SECURITY;

CREATE OR REPLACE FUNCTION match_chunks(
  query_embedding vector(768),
  match_count int DEFAULT 5,
  match_threshold float DEFAULT 0.5
)
RETURNS TABLE (
  id uuid,
  document_id bigint,
  content text,
  similarity float
)
LANGUAGE sql STABLE AS $$
  SELECT
    c.id,
    c.document_id,
    c.content,
    1 - (c.embedding <=> query_embedding) AS similarity
  FROM public.chunks c
  WHERE c.embedding IS NOT NULL
    AND 1 - (c.embedding <=> query_embedding) > match_threshold
  ORDER BY c.embedding <=> query_embedding
  LIMIT match_count;
$$;
