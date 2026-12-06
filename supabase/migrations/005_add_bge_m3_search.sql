BEGIN;

ALTER TABLE public.chunks ADD COLUMN IF NOT EXISTS embedding_bge_m3 vector(1024);

CREATE INDEX IF NOT EXISTS chunks_bge_m3_embedding_idx
  ON public.chunks USING hnsw (embedding_bge_m3 vector_cosine_ops);

CREATE OR REPLACE FUNCTION public.match_chunks_bge_m3(
  query_embedding vector(1024),
  match_count int,
  match_threshold float
)
RETURNS TABLE (id uuid, document_id bigint, content text, similarity float)
LANGUAGE sql STABLE SECURITY INVOKER AS $$
  SELECT c.id, c.document_id, c.content, 1 - (c.embedding_bge_m3 <=> query_embedding)
  FROM public.chunks c
  WHERE c.embedding_bge_m3 IS NOT NULL
    AND (c.embedding_bge_m3 <=> query_embedding) < 1 - match_threshold
  ORDER BY c.embedding_bge_m3 <=> query_embedding
  LIMIT match_count;
$$;

REVOKE EXECUTE ON FUNCTION public.match_chunks_bge_m3(vector, int, float) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.match_chunks_bge_m3(vector, int, float) TO service_role;

COMMIT;
