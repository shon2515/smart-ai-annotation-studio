from core import *
import unittest
from openpyxl import load_workbook


class Checks(unittest.TestCase):
    def test_import(self):
        data, names, issues = load([("input.zip", demo("QC challenge"))], [])
        self.assertEqual((len(data), len(issues)), (49, 6))
        self.assertEqual(
            load_workbook(BytesIO(report(data, issues)))["Import issues"].max_row, 7
        )

    def test_export(self):
        for kind in ["Traffic", "Fruit"]:
            data, names, issues = load([("input.zip", demo(kind))], [])
            self.assertFalse(issues)
            with ZipFile(BytesIO(export(data, names, issues))) as z:
                self.assertIsNone(z.testzip())
                for split, count in [("train", 40), ("val", 5), ("test", 5)]:
                    c = json.loads(z.read(f"coco/{split}.json"))
                    self.assertEqual(len(c["annotations"]), count * 2)
                self.assertEqual(
                    sum(p.startswith("masks/") for p in z.namelist()),
                    50 if kind == "Fruit" else 0,
                )
                fmt = "segment" if kind == "Fruit" else "detect"
                files = [
                    (p, z.read(p)) for p in z.namelist() if p.startswith(fmt + "/")
                ]
                d, n, q = load(files, [])
                self.assertFalse(q)
                self.assertEqual(sum(len(r["ann"]) for r in d), 100)

    def test_ui(self):
        from streamlit.testing.v1 import AppTest

        a = AppTest.from_file("app.py", default_timeout=15).run()
        for page in ["Quality control", "Export", "Annotate"]:
            a.radio[0].set_value(page).run()
            self.assertFalse(a.exception)


if __name__ == "__main__":
    unittest.main()
