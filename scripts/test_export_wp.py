# -*- coding: utf-8 -*-
"""Unit tests for scripts/export_wp.py with a minimal SQL/Gutenberg fixture.

Run:  updraft/.venv/bin/python scripts/test_export_wp.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_wp  # noqa: E402


SQL_FIXTURE = """wp_posts-header

INSERT INTO `wp_posts`
VALUES
  (1,1,'2024-01-05 10:00:00','',41001,'Missionsföreningen',
   '', 'publish','open','closed','','missionsforeningen','','','2024-01-05','','',0,'https://efsvikbolandet.se/',0,'page');

INSERT INTO `wp_posts`
VALUES
  (2,1,'2024-01-06 10:00:00','',41001,'Nyhetsbrev nr 1','', 'publish','open','closed','','nyhetsbrev-nr-1','','','2024-01-06','','',0,'',0,'post'),
  (3,1,'2024-01-06 10:01:00','','','','inherit','open','closed','','fil-test-p','','','2024-01-06','','',2,'https://efsvikbolandet.se/wp-content/uploads/2024/01/brev.pdf',0,'attachment'),
  (4,1,'2024-01-06 10:02:00','','','','inherit','open','closed','','img-test-p','','','2024-01-06','','',1,'https://efsvikbolandet.se/wp-content/uploads/2024/01/bild.jpg',0,'attachment');
"""


class GutenbergParsing(unittest.TestCase):
    def test_nested_blocks_and_text(self) -> None:
        html = '<h1>Hej</h1>\n\n<p>Rubarb</p>'
        content = f'<!-- wp:cover -->\n{html}\n<!-- /wp:cover -->'
        blocks = export_wp.parse_gutenberg(content)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].name, "cover")
        self.assertIn("<h1>", blocks[0].html)

    def test_shortcode_block(self) -> None:
        content = '<!-- wp:shortcode -->\n[calendar id="9900"]\n<!-- /wp:shortcode -->'
        blocks = export_wp.parse_gutenberg(content)
        self.assertEqual(blocks[0].name, "shortcode")
        self.assertIn("9900", blocks[0].html)


class Mapping(unittest.TestCase):
    def setUp(self) -> None:
        self.ex = export_wp.Exporter.__new__(export_wp.Exporter)  # skip SQL parse
        self.ex.uploads_dir = None
        self.ex.ical_url = ""

    def test_cover_to_hero(self) -> None:
        page = ["0", "1", "2024-01-05 10:00:00", "", '<!-- wp:cover -->\n<h1>Bibelhelg</h1>\n<p>En helg</p>\n<!-- /wp:cover -->', "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        abandoned = page  # same shape
        blocks = self.ex.map_blocks(abandoned)
        self.assertEqual(blocks[0]["_template"], "hero")
        self.assertEqual(blocks[0]["headline"], "Bibelhelg")
        self.assertFalse(blocks[0]["starfield"])

    def test_columns_with_images_to_linkcard(self) -> None:
        col_html = (
            '<div><a href="/verksamhet/"><img src="https://efsvikbolandet.se/wp-content/uploads/2024/01/a.jpg" alt="Verksamhet"></a>'
            '<a href="/mission/"><img src="https://efsvikbolandet.se/wp-content/uploads/2024/01/b.jpg" alt="Mission"></a></div>'
        )
        page = ["0", "1", "2024-01-05", "", f'<!-- wp:columns -->\n{col_html}\n<!-- /wp:columns -->', "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        blocks = self.ex.map_blocks(page)
        self.assertEqual(blocks[0]["_template"], "linkcard")
        items = blocks[0]["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["link"], "/verksamhet/")
        self.assertTrue(items[0]["image"].startswith("/wp-content/uploads/"))

    def test_bibeln_script_to_bibelord(self) -> None:
        html = '<script src="https://www.bibeln.se/pren/syndikering.jsp"></script>'
        page = ["0", "1", "2024-01-05", "", f'<!-- wp:html -->\n{html}\n<!-- /wp:html -->', "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        blocks = self.ex.map_blocks(page)
        self.assertEqual(blocks[0]["_template"], "bibelord")

    def test_calendar_shortcode(self) -> None:
        page = ["0", "1", "2024-01-05", "", '<!-- wp:shortcode -->\n[calendar id="9900"]\n<!-- /wp:shortcode -->', "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        blocks = self.ex.map_blocks(page)
        self.assertEqual(blocks[0]["_template"], "calendar")
        self.assertEqual(blocks[0]["icalUrl"], "")

    def _run(self, content: str) -> list[dict]:
        page = ["0", "1", "2024-01-05", "", content.replace(export_wp.UPLOADS_URL_PREFIX, export_wp.UPLOADS_LOCAL_PREFIX), "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        export_wp.REPORT_LINES.clear()
        return self.ex.map_blocks(page)

    def test_kalender_buttons_not_junk(self) -> None:
        content = (
            '<!-- wp:buttons -->\n<div class="wp-block-buttons">'
            '<div class="wp-block-button"><a href="/a">Lägg till i Google Kalender</a></div>'
            '<div class="wp-block-button"><a href="/b">Lägg till i Apple Kalender</a></div>'
            '</div>\n<!-- /wp:buttons -->\n<!-- wp:shortcode -->\n[calendar id="9898"]\n<!-- /wp:shortcode -->'
        )
        blocks = self._run(content)
        bodies = [b.get("body", "") for b in blocks]
        self.assertTrue(all("</div" not in x for x in bodies), bodies)
        self.assertEqual(sum(1 for b in blocks if b["_template"] == "calendar"), 1)
        buttons_block = next(b for b in blocks if "Google Kalender" in b.get("body", ""))
        self.assertIn("[Lägg till i Google Kalender](/a)", buttons_block["body"])
        self.assertIn("[Lägg till i Apple Kalender](/b)", buttons_block["body"])

    def test_kontakt_columns_children(self) -> None:
        col = (
            '<!-- wp:columns -->\n<div class="wp-block-columns">'
            '<!-- wp:column -->\n<div><h3>Ordförande</h3><p>Anders Högberg b_anders.hogberg@telia.com 073-440 83 66</p></div>\n<!-- /wp:column -->'
            '<!-- wp:column -->\n<div><h3>Kassör</h3><p>Håkan Carlsson 072-370 09 11</p></div>\n<!-- /wp:column -->'
            '</div>\n<!-- /wp:columns -->'
        )
        blocks = self._run(col)
        texts = [b.get("body", "") for b in blocks if b["_template"] == "content"]
        self.assertIn("### Ordförande", "\n".join(texts))
        self.assertIn("Anders Högberg", "\n".join(texts))
        self.assertIn("Håkan Carlsson", "\n".join(texts))
        self.assertFalse(all("&lt;" in t for t in texts))  # ingen escape-leak

    def test_urls_rewritten(self) -> None:
        page = ["0", "1", "2024-01-05", "", '<!-- wp:paragraph -->\n<p>Bild <img src="https://efsvikbolandet.se/wp-content/uploads/2024/01/bild.jpg"></p>\n<!-- /wp:paragraph -->', "T", "", "publish", "o", "c", "", "slug"] + [""] * 10
        blocks = self.ex.map_blocks(page)
        self.assertNotIn("https://efsvikbolandet.se", json.dumps(blocks))


class BlogPost(unittest.TestCase):
    def test_pdf_attachment_link(self) -> None:
        rows = export_wp.wp_posts_rows_from_sql(SQL_FIXTURE)
        ex = export_wp.Exporter.__new__(export_wp.Exporter)
        ex.rows = rows
        ex.attachment_guid = {3: "https://efsvikbolandet.se/wp-content/uploads/2024/01/brev.pdf"}
        ex.attachment_parent = {3: 2}
        post = [r for r in rows if r[export_wp.COL_ID] == "2"][0]
        _path, text, uploads = export_wp.export_blog_post(ex, post)
        self.assertIn("/wp-content/uploads/2024/01/brev.pdf", text)
        self.assertIn(uploads[0], text)

    def test_page_export(self) -> None:
        rows = export_wp.wp_posts_rows_from_sql(SQL_FIXTURE)
        ex = export_wp.Exporter.__new__(export_wp.Exporter)
        ex.uploads_dir = None
        page = [r for r in rows if r[export_wp.COL_TYPE] == "page"][0]
        doc = export_wp.export_page(ex, page)
        self.assertIsNotNone(doc)
        _p, text, _u = doc
        self.assertIn("Missionsföreningen", text)


if __name__ == "__main__":
    unittest.main()
