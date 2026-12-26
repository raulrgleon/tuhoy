import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import translate_site as site


class TranslationTests(unittest.TestCase):
    def test_home_refresh_does_not_starve_articles_or_many_sections(self):
        paths = ["/"] + ["/tag/section-"+str(i)+"/" for i in range(30)] + ["/article/"]
        selected = site.scheduled_paths(paths, {"/": "2026-10-18"}, 12)
        self.assertEqual(selected[0], "/")
        self.assertIn("/article/", selected)
        self.assertEqual(len(selected), 12)
    def test_public_paths_only(self):
        for path in ["https://evil.test/", "//evil.test/", "/ghost/", "/api/key", "/members/", "/%67host/", "/foo/../ghost/", "/foo?token=secret", "/foo#token", "/foo%0a"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                site.safe_path(path)
        self.assertEqual(site.safe_path("/tag/politica/"), "/tag/politica/")

    def test_extract_matches_safe_dom_surface(self):
        doc = site.extract('''<html><head><title>TuHoy — Noticias</title><meta name="description" content="Metadata original"></head>
        <body><h1>Hoy &amp; mañana</h1><p>Una <strong>noticia</strong> real.</p>
        <img alt="Foto de Cuba"><input placeholder="Tu correo"><a aria-label="Compartir" href="/noticia/">Leer</a>
        <script>secret()</script><style>body {}</style><pre>no traducir</pre>
        <div translate="no"><span>Español</span></div><p data-today-date>fecha dinámica</p>
        <p data-share-status>Enlace copiado</p><iframe>tercero</iframe></body></html>''')
        self.assertEqual(doc.strings, {"TuHoy — Noticias", "Hoy & mañana", "Una", "noticia", "real.", "Foto de Cuba", "Tu correo", "Compartir", "Leer"})
        self.assertIn("/noticia/", doc.links)

    def test_noindex_and_members_content_rejected(self):
        for source in ['<meta name="robots" content="noindex"><body>Hola</body>', '<body><div class="gh-post-upgrade-cta">Private</div></body>']:
            with self.assertRaises(ValueError):
                site.extract(source)

    def test_translation_is_plain_strings_with_numeric_integrity(self):
        with patch.object(site.writer, "chat", return_value='["There are ⟦N_A⟧ stories"]'):
            self.assertEqual(site.translate_batch(["Hay 12 noticias"], {}), {"Hay 12 noticias": "There are 12 stories"})
        with patch.object(site.writer, "chat", return_value='["⟦N_A⟧ people"]'):
            self.assertEqual(site.translate_batch(["1.800 personas"], {}), {"1.800 personas": "1,800 people"})
        for response in ['["There are 13 stories"]', '["No number"]', '[{}]', '[]', '{"text":"bad"}']:
            with patch.object(site.writer, "chat", return_value=response), self.assertRaises(ValueError):
                site.translate_batch(["Hay 12 noticias"], {})

    def test_batch_size_is_bounded(self):
        batches = list(site.chunks(["x" * 900] * 65))
        self.assertTrue(all(sum(map(len, b)) <= 10000 and len(b) <= 60 for b in batches))
        self.assertEqual(sum(map(len, batches)), 65)
    def test_times_and_decimals_are_restored_without_model_conversion(self):
        with patch.object(site.writer, "chat", return_value='["At ⟦N_A⟧, ⟦N_B⟧ percent"]'):
            self.assertEqual(site.translate_batch(["A las 13:03, 1,5 por ciento"], {}), {"A las 13:03, 1,5 por ciento": "At 13:03, 1.5 percent"})
        for bad in ['["At 1:03 PM"]', '["At ⟦N_A⟧ and ⟦N_A⟧"]', '["At ⟦N_Z⟧"]']:
            with patch.object(site.writer, "chat", return_value=bad), self.assertRaises(ValueError):
                site.translate_batch(["A las 13:03"], {})

    def test_atomic_public_index_only_after_complete_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(path=["/"], max_pages=1, max_batches=1, daily_batches=2, dry_run=False, publish_dir=root / "public")
            with patch.object(site, "ROOT", root), patch.object(site, "fetch", return_value="<body><p>Noticias</p></body>"), patch.object(site.writer, "config", return_value={}), patch.object(site, "translate_batch", return_value={"Noticias": "News"}) as model:
                site.run(args)
                index = json.loads((args.publish_dir / "index.json").read_text())
                payload = json.loads((args.publish_dir / index["pages"]["/"]).read_text())
                self.assertEqual(payload["strings"], {"Noticias": "News"})
                site.run(args)
                self.assertEqual(model.call_count, 1, "cache must avoid repeat model calls")

    def test_failures_consume_budget_and_never_publish_partial_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(path=["/"], max_pages=1, max_batches=1, daily_batches=1, dry_run=False, publish_dir=root / "public")
            with patch.object(site, "ROOT", root), patch.object(site, "fetch", return_value="<body><p>Noticias</p></body>"), patch.object(site.writer, "config", return_value={}), patch.object(site, "translate_batch", side_effect=RuntimeError("private provider detail")) as model:
                site.run(args)
                site.run(args)
                self.assertEqual(model.call_count, 1)
                self.assertFalse((args.publish_dir / "index.json").exists())

    def test_dry_run_never_calls_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = argparse.Namespace(path=["/"], max_pages=1, max_batches=1, daily_batches=1, dry_run=True, publish_dir=None)
            with patch.object(site, "ROOT", Path(tmp)), patch.object(site, "fetch", return_value="<body>Noticias</body>"), patch.object(site.writer, "chat") as model:
                site.run(args)
                model.assert_not_called()
    def test_preview_keeps_previously_prepared_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(path=["/"], max_pages=1, max_batches=1, daily_batches=4, dry_run=False, publish_dir=None)
            with patch.object(site, "ROOT", root), patch.object(site, "fetch", return_value="<body>Noticias</body>"), patch.object(site.writer, "config", return_value={}), patch.object(site, "translate_batch", return_value={"Noticias": "News"}):
                site.run(args)
                args.path = ["/tag/politica/"]
                site.run(args)
                index = json.loads((root / "data/i18n/preview/index.json").read_text())
                self.assertEqual(set(index["pages"]), {"/", "/tag/politica/"})


if __name__ == "__main__":
    unittest.main()
