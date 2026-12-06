import unittest
from hashlib import sha256
from unittest.mock import patch

from pipeline.store import DocumentRecord, MatchedChunk
from rag.citations import source_list


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.chunks = [
            MatchedChunk("a", 1, "first", 0.9),
            MatchedChunk("b", 2, "second", 0.8),
        ]
        self.documents = {
            1: DocumentRecord(1, "First book", "manual", "one", "https://example.com/one", "Author", "CC BY"),
            2: DocumentRecord(2, "Second book", "manual", "two", "https://example.com/two"),
        }

    def test_only_cited_sources_are_listed(self):
        result = source_list("An explanation [2]. More detail [2].", self.chunks, self.documents)
        self.assertIn("[2] [Second book](https://example.com/two)", result)
        self.assertNotIn("First book", result)
        self.assertEqual(result.count("Second book"), 1)

    def test_unknown_citations_and_missing_metadata_are_not_linked(self):
        self.assertEqual(source_list("Unknown [9].", self.chunks, self.documents), "")
        self.assertEqual(source_list("Missing [1].", self.chunks, {}), "")

    def test_lists_both_sources_in_a_grouped_citation(self):
        result = source_list("An explanation [1, 2, 9].", self.chunks, self.documents)
        self.assertIn("[1] [First book]", result)
        self.assertIn("[2] [Second book]", result)
        self.assertNotIn("[9]", result)

    def test_prints_publisher_section_and_start_page_for_matching_chunk(self):
        self.documents[1].source = "manual_markdown"
        digest = sha256(self.chunks[0].content.encode()).hexdigest()
        index = {
            "one": {
                "sections": [
                    {"section": "2.2 Light Stage", "url": "https://example.com/light-stage", "section_start_page": 30},
                    {"section": "2.3 Enzymatic Stage"},
                ],
                "chunks": {digest: [0, 1]},
            }
        }
        with patch("rag.citations._section_index", return_value=index):
            result = source_list("An explanation [1].", self.chunks, self.documents)
            self.assertIn("[2.2 Light Stage](https://example.com/light-stage) (section starts on p. 30)", result)
            self.assertIn("; 2.3 Enzymatic Stage", result)
            self.chunks[0].content = "different edition"
            result = source_list("An explanation [1].", self.chunks, self.documents)
            self.assertIn("[First book](https://example.com/one)", result)
            self.assertNotIn("Light Stage", result)

    def test_rejects_unsafe_urls_and_ignores_existing_markdown_links(self):
        self.documents[1].url = "javascript:alert(1)"
        self.assertEqual(source_list("A claim [1].", self.chunks, self.documents), "")
        self.assertEqual(source_list("[2](https://example.com)", self.chunks, self.documents), "")
        self.documents[1].url = "https://[invalid"
        self.assertEqual(source_list("A claim [1].", self.chunks, self.documents), "")
