"""The Spanish and English pages must stay the same page in two languages."""
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = "https://trinaxcode.github.io/trinaxsystem/"
TRANSLATED = {"lang", "content", "href", "src", "srcset", "poster", "alt", "aria-label", "data-task", "data-from", "data-end", "hreflang", "style"}
ANCHORS = {"contenido": "content", "instalar": "install", "prueba": "try", "corrida": "run-recording"}


class Page(HTMLParser):
    def __init__(self, path: Path):
        super().__init__()
        self.path, self.shape, self.links, self.ids, self.lang = path, [], [], set(), None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "html":
            self.lang = values["lang"]
        if "id" in values:
            self.ids.add(values["id"])
            values["id"] = ANCHORS.get(values["id"], values["id"])
        self.links += [values[name] for name in ("href", "src", "poster") if name in values]
        self.shape.append((tag, *sorted((k, v) for k, v in values.items() if k not in TRANSLATED)))


class LandingTests(unittest.TestCase):
    def setUp(self):
        self.es, self.en = Page(DOCS / "index.html"), Page(DOCS / "en/index.html")

    def test_both_languages_have_the_same_structure(self):
        self.assertEqual((self.es.lang, self.en.lang), ("es", "en"))
        self.assertEqual(self.es.shape, self.en.shape)

    def test_local_links_and_files_exist(self):
        for page in (self.es, self.en):
            for link in page.links:
                if link.startswith("#"):
                    self.assertIn(link[1:], page.ids, page.path)
                elif not re.match(r"https?:|data:", link):
                    target = (page.path.parent / link).resolve()
                    self.assertTrue(target.exists(), f"{page.path}: {link}")

    def test_search_engines_can_pair_the_languages(self):
        for page, own in ((self.es, BASE), (self.en, BASE + "en/")):
            html = page.path.read_text(encoding="utf-8")
            self.assertIn(f'<link rel="canonical" href="{own}">', html)
            for language, url in (("es", BASE), ("en", BASE + "en/"), ("x-default", BASE)):
                self.assertIn(f'hreflang="{language}" href="{url}"', html)

    def test_structured_data_and_sitemap_point_to_real_files(self):
        sitemap = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
        for page, own in ((self.es, BASE), (self.en, BASE + "en/")):
            self.assertIn(f"<loc>{own}</loc>", sitemap)
            html = page.path.read_text(encoding="utf-8")
            data = json.loads(html.split('<script type="application/ld+json">')[1].split("</script>")[0])
            items = {item["@type"]: item for item in data["@graph"]}
            self.assertEqual(items["SoftwareApplication"]["url"], own)
            for key in ("thumbnailUrl", "contentUrl"):
                self.assertTrue((DOCS / items["VideoObject"][key].removeprefix(BASE)).exists(), key)

    def test_readmes_show_the_same_recordings_and_every_file_exists(self):
        shown = []
        for name, lang in (("README.md", "es"), ("README.en.md", "en")):
            text = (DOCS.parent / name).read_text(encoding="utf-8")
            images = re.findall(r'<img src="(docs/[^"]+)"', text)
            for image in images:
                self.assertTrue((DOCS.parent / image).exists(), f"{name}: {image}")
            anchors = {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in re.findall(r"^#+ (.+)$", text, re.M)}
            self.assertLessEqual(set(re.findall(r'(?:\(|href=")#([^)"]+)', text)), anchors, name)
            shown.append([image.replace(f"-{lang}.", ".") for image in images])
        self.assertTrue(shown[0])
        self.assertEqual(*shown)

    def test_script_has_the_same_texts_in_both_languages(self):
        script = (DOCS / "main.js").read_text(encoding="utf-8")
        keys = [re.findall(r"^      (\w+):", script.split(f"    {lang}: {{\n")[1].split("\n    },")[0], re.M) for lang in ("es", "en")]
        self.assertTrue(keys[0])
        self.assertEqual(*keys)


if __name__ == "__main__":
    unittest.main()
