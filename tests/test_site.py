"""Invariant checks for the static site. Run: python3 -m unittest discover tests"""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "style.css").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")

PROJECT_STATUSES = {"Ongoing", "Beta", "Archived"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self.text = tag, dict(attrs), parent, [], ""

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def walk(self):
        yield self
        for c in self.children:
            if isinstance(c, Node):
                yield from c.walk()

    def full_text(self):
        return "".join(c if isinstance(c, str) else c.full_text() for c in self.children)


class Tree(HTMLParser):
    VOID = {"meta", "link", "br", "img", "input", "hr"}

    def __init__(self):
        super().__init__()
        self.root = Node("#root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in self.VOID:
            self.cur = node

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse():
    t = Tree()
    t.feed(HTML)
    return t.root


def by_class(root, cls):
    return [n for n in root.walk() if cls in n.classes]


def css_vars(block):
    return set(re.findall(r"(--[\w-]+)\s*:", block))


class ContentLifecycle(unittest.TestCase):
    def test_exactly_one_current_role_and_it_is_open_ended(self):
        roles = by_class(parse(), "current-role")
        self.assertEqual(len(roles), 1)
        text = roles[0].full_text()
        self.assertIn("present", text)
        self.assertIn("Current", text)

    def test_only_current_role_is_open_ended(self):
        for n in parse().walk():
            if n.tag == "li" and "current-role" not in n.classes:
                self.assertNotIn("present", n.full_text().lower())

    def test_meta_description_names_current_employer(self):
        role = by_class(parse(), "current-role")[0]
        employer = next(n for n in role.walk() if n.tag == "a").full_text().strip()
        desc = re.search(r'<meta name="description" content="([^"]+)"', HTML).group(1)
        self.assertIn(employer, desc)

    def test_project_statuses_are_from_known_set(self):
        for s in by_class(parse(), "status"):
            label = s.full_text().strip().lstrip("/").strip()
            self.assertIn(label, PROJECT_STATUSES)

    def test_stopped_project_is_marked_archived(self):
        # Regression: PrediBronx stopped on 2026-05-19 but showed no status.
        h3 = next(n for n in parse().walk() if n.tag == "h3" and "PrediBronx" in n.full_text())
        self.assertIn("Archived", h3.full_text())


class Markup(unittest.TestCase):
    def test_every_separator_is_preceded_by_whitespace(self):
        # Regression: "Mathematics<span class="separator">" rendered tighter than other entries.
        for m in re.finditer(r'(.)<span class="separator"', HTML):
            self.assertTrue(m.group(1).isspace(), HTML[max(0, m.start() - 40):m.end()])

    def test_skip_link_target_is_focusable(self):
        root = parse()
        skip = by_class(root, "skip-link")[0]
        target_id = skip.attrs["href"].lstrip("#")
        target = next(n for n in root.walk() if n.attrs.get("id") == target_id)
        self.assertEqual(target.attrs.get("tabindex"), "-1")

    def test_local_assets_exist_and_are_versioned(self):
        for ref in re.findall(r'href="\./([^"?]+)(\?v=[\w-]+)?"', HTML):
            path, token = ref
            self.assertTrue((ROOT / path).exists(), path)
            self.assertTrue(token, f"{path} has no ?v= cache token")


class ThemeStates(unittest.TestCase):
    def test_dark_mode_redefines_every_light_token(self):
        light = css_vars(CSS.split("@media", 1)[0])
        dark = css_vars(re.search(r"@media \(prefers-color-scheme: dark\)\s*{(.*?)\n}", CSS, re.S).group(1))
        self.assertEqual(light, dark)

    def test_print_overrides_surface_tokens(self):
        printed = css_vars(re.search(r"@media print\s*{(.*?)\n}", CSS, re.S).group(1))
        self.assertTrue({"--background", "--foreground", "--secondary"} <= printed)


class Docs(unittest.TestCase):
    def test_readme_names_only_organisations_on_the_page(self):
        # Regression: README still described "INY World" and a local-only chess mention.
        self.assertNotIn("INY World", README)
        self.assertNotIn("local project mention only", README)


if __name__ == "__main__":
    unittest.main()
