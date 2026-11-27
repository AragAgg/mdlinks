import os
import tempfile
import unittest
import mdlinks as m


def write(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


class Tests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(m.slugify("Hello, World! `x`"), "hello-world-x")
        self.assertEqual(m.slugify("[Docs](a.md) & More"), "docs--more")

    def test_good_and_bad_links(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "other.md", "# Intro\n## Intro\n<a name=\"old\"></a>\n")
            a = write(d, "a.md", (
                "# Top\n[ok](other.md#intro) [dup](other.md#intro-1) [html](other.md#old)\n"
                "[self](#top) [web](https://example.com/x) [mail](mailto:a@b.c)\n"
                "[gone](nope.md) [bad](other.md#zzz) [badself](#nothing)\n"
                "`[code](skipped.md)`\n```\n[fenced](skipped.md)\n```\n"
                "[ref]: sub/page.md\n![img](pic.png)\n"))
            res = m.check_file(a, {})
            self.assertEqual([(r[1], r[2]) for r in res], [
                ("nope.md", "missing file"), ("other.md#zzz", "missing anchor"),
                ("#nothing", "missing anchor"), ("sub/page.md", "missing file"),
                ("pic.png", "missing file")])
            self.assertEqual(len(m.check_file(a, {}, check_anchors=False)), 3)

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "ok.md", "# A\n[x](#a)\n")
            self.assertEqual(m.main([d, "-q"]), 0)
            write(d, "docs/bad.md", "[x](missing.md)\n")
            self.assertEqual(m.main([d, "-q"]), 1)
            self.assertEqual(m.main([d, "-q", "--exclude", "docs"]), 0)


if __name__ == "__main__":
    unittest.main()
