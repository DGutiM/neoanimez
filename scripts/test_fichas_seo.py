import json
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

from generar_fichas_seo import generate, ROOT, SITE, NS


class Tags(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.tags = []
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def values(self, tag, attr, **match):
        return [attrs.get(attr) for t, attrs in self.tags if t == tag
                and all(attrs.get(k) == v for k, v in match.items())]


class SeoPilot(unittest.TestCase):
    def test_static_pages_and_sitemap(self):
        directory = Tags((ROOT / "anime/index.html").read_text())
        routes = set(directory.values("a", "href")) - {"/", "/anime/"}
        self.assertEqual(len(routes), 30)
        locs = [e.text for e in ET.parse(ROOT / "sitemap.xml").iter(f"{{{NS}}}loc")]
        self.assertTrue({SITE + p for p in routes | {"/","/anime/"}} <= set(locs))
        self.assertEqual(len(locs), len(set(locs)))
        for key, slug, name, lead in json.loads((ROOT / "scripts/data/seo-piloto.json").read_text()):
            route = f"/anime/{slug}/"
            self.assertIn(route, routes)
            page = (ROOT / route.strip("/") / "index.html").read_text()
            tags = Tags(page)
            self.assertEqual(tags.values("link","href",rel="canonical"), [SITE + route])
            self.assertEqual(tags.values("meta","content",name="description"), [lead])
            self.assertEqual(len(tags.values("h1","id")), 1)
            self.assertIn(f"/#anime-{key}", tags.values("a","href"))
            self.assertIn("Sinopsis", page)
            for href in tags.values("a","href"):
                if href.startswith("/anime/"):
                    self.assertTrue((ROOT / href.strip("/") / "index.html").is_file())

    def test_regeneration_matches_published_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("anime-lista.json", "anime-relations.json", "anime-timeline-index.json", "scripts", "assets"):
                (root / name).symlink_to(ROOT / name)
            shutil.copy2(ROOT / "sitemap.xml", root / "sitemap.xml")
            generate(root)
            for path in [root / "sitemap.xml", *(root / "anime").rglob("index.html")]:
                self.assertEqual(path.read_bytes(), (ROOT / path.relative_to(root)).read_bytes())
