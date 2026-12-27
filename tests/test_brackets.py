import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml

from catalogue import ROOT
from working_fit import check
from working_laser import offsets,measure,LASER
from working_populate import definitions,definition,identity,WALLS,kit
from working_readmes import positions


class Brackets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = definitions()
        cls.designs = {identity(p["oobb_details"]):p["oobb_details"] for p in cls.items}

    def test_original_coverage(self):
        originals = {p.name for p in (ROOT/"scad_output").glob("oobb*") if (p/"3dpr.stl").is_file()}
        self.assertEqual(22,len(originals))
        self.assertEqual(set(self.designs),originals|{identity(kit(w)) for w in WALLS})

    def test_kit_is_complete(self):
        for wall in WALLS:
            key = identity(kit(wall))
            d = self.designs[key]
            pieces = d["printed_pieces"]
            self.assertEqual([p["role"] for p in pieces],["left","right","shelf"])
            selected = [self.designs[p["design"]] for p in pieces]
            self.assertEqual(selected[-1]["depth"],18)
            for bracket in selected[:2]:
                self.assertEqual(bracket["wall"],wall)
                self.assertEqual(positions(bracket),[22,52])
            if (ROOT/"parts"/key/"part_1/3dpr.stl").is_file():
                self.assertEqual(len(check(ROOT/"parts"/key,d)),27)

    def test_reject_changed_role(self):
        key = identity(kit("m3"))
        d = yaml.safe_load((ROOT/"config/part_details"/key/"working.yaml").read_bytes())
        d["printed_pieces"][1]["role"]="left"
        with TemporaryDirectory() as temp:
            p = Path(temp)/key/"working.yaml"
            p.parent.mkdir()
            p.write_text(yaml.safe_dump(d))
            with self.assertRaises(ValueError):
                definition(p)

    def test_drawing_offsets(self):
        holes = measure(ROOT/LASER/"working.dxf")
        self.assertEqual(2318,len(holes))
        self.assertEqual(offsets(5),[7,22])
        self.assertEqual(offsets(10),[22,37,52,67,82])
        self.assertEqual(offsets(11),list(range(22,158,15)))
        for w in (5,10,11):
            for at in offsets(w):
                self.assertIn((7,at,6),holes)

    def test_duplicate_underscores(self):
        styles = [k for k,d in self.designs.items() if d.get("mount") in ("under","m6")]
        self.assertEqual(len(styles),12)
        self.assertTrue(all("_depth__m" in k for k in styles))


if __name__=="__main__":
    unittest.main()
