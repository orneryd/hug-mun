"""Offline checks for the screened import and retry path."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from arxiv_import import append, download, metadata
from embed import catalog_entries, digest

V = "2601.00001v1"


def html(version):
    return f"""
    <meta property="og:url" content="https://arxiv.org/abs/{version}">
    <meta name="citation_arxiv_id" content="{version.split("v")[0]}">
    <meta name="citation_author" content="A, B">
    <meta name="citation_author" content="C, D">
    <meta name="citation_title" content="Time &amp; Space">
    <meta name="citation_abstract" content="Evidence">
    """


def fixture(version):
    data = version.encode()
    return metadata(version, html(version)) | {
        "pages": "1",
        "sha256": digest(data),
    }, data


class ScreenedImport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "papers").mkdir()

    def test_untrusted_input(self):
        with patch("arxiv_import.fetch") as get:
            for bad in ["../" + V, V + "?x=1", "2601.00001", V + "/", V[:-1] + "0"]:
                with self.assertRaises(ValueError):
                    append(self.root, [V, bad])
            get.assert_not_called()
        for bad in [
            html(V + "0"),
            html(V).replace("Evidence", "Withdrawn"),
            "",
            html(V).replace("2601", "2602"),
        ]:
            with self.assertRaises(ValueError):
                metadata(V, bad)

    def test_version_stamp(self):
        import pymupdf

        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((50, 50), "arXiv:" + V)
            data = doc.tobytes()
        with patch("arxiv_import.fetch", side_effect=[html(V).encode(), data]):
            self.assertEqual(download(V)[0]["sha256"], digest(data))
        v2 = V[:-1] + "2"
        with (
            patch("arxiv_import.fetch", side_effect=[html(v2).encode(), data]),
            self.assertRaises(ValueError),
        ):
            download(v2)

    def test_resume(self):
        baseline = list(catalog_entries(self.root))
        v2 = V[:-1] + "2"
        with (
            patch("arxiv_import.download", side_effect=[fixture(V), TimeoutError]),
            self.assertRaises(TimeoutError),
        ):
            append(self.root, [V, v2])
        with patch("arxiv_import.download", side_effect=fixture) as call:
            append(self.root, [V, v2, v2])
            call.assert_called_once_with(v2)
        rows = list(catalog_entries(self.root))
        self.assertEqual(rows[:-2], baseline)
        self.assertEqual([r["version"] for r in rows[-2:]], [V, v2])
        self.assertEqual(rows[-1]["author"], "A, B; C, D")
        self.assertEqual(rows[-1]["title"], "Time & Space")
        with patch("arxiv_import.download") as call:
            append(self.root, [baseline[1]["version"], V, v2])
            call.assert_not_called()

    def test_conflicts(self):
        path = self.root / "papers" / (V + ".pdf")
        path.write_bytes(b"preserve")
        with patch("arxiv_import.download", side_effect=fixture):
            with self.assertRaises(ValueError):
                append(self.root, [V])
            self.assertEqual(path.read_bytes(), b"preserve")
        path.write_bytes(V.encode())
        with patch("arxiv_import.download", side_effect=fixture):
            append(self.root, [V])
        target = self.root / "additions.csv"
        with target.open("a") as f:
            f.write(target.read_text().splitlines(keepends=True)[1])
        with self.assertRaises(ValueError):
            list(catalog_entries(self.root))
