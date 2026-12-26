import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import seguimiento
from report import report


class Tracking(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.url = "https://example.org/nota/"
        (self.root / "revision277.csv").write_text("URL,Prioridad\n" + self.url + ",1\n")
        context = patch.object(seguimiento, "base", self.root)
        context.start()
        self.addCleanup(context.stop)

    def test_rotation(self):
        pool = [("2026-01-01", str(i)) for i in range(1350)] + [("2025-01-01", self.url)]
        batch = seguimiento.elegir(pool, 0)
        self.assertEqual(len(set(batch)), 1000)
        self.assertEqual(batch[:200], pool[:200])
        self.assertIn(pool[-1], batch)
        self.assertNotEqual(batch, seguimiento.elegir(pool, 1))

    def test_report(self):
        (self.root / "pool").write_text(json.dumps([["2026-01-01", self.url]]))
        folder = self.root / "fase2"
        folder.mkdir()
        (folder / "after-1.json").write_text(json.dumps(dict(url=self.url, updated_at="2026-01-01T00:00:00Z")))
        results = self.root / "results"
        results.write_text("")
        with self.assertRaises(RuntimeError):
            report(self.root)
        results.write_text(json.dumps(dict(url=self.url, coverageState="OK", verdict="PASS",
                                           lastCrawlTime="2026-01-02T00:00:00Z")))
        report(self.root)
        counts = seguimiento.resumen(self.root)
        self.assertEqual(counts["editados"]["indexados"], 1)
        self.assertEqual(counts["nuevos_rastreos_de_editados"], 1)
