import unittest
from creative_bench.bench import screen,parse,SCHEMA,MODELS

def plan():
    return {"title":"Clock test","shots":[{"beat":f"Character discovers clue number {i}.","action":f"Character moves to position {i}.","reveal":f"The clock shows change {i}.","framing":f,"camera_motion":m} for i,(f,m) in enumerate([("wide","hold"),("close","push in"),("overhead","pan")])]}

class ScreenTests(unittest.TestCase):
    def test_valid(self): self.assertEqual(screen(plan())["flags"],[])
    def test_fragment(self):
        p=plan();p["shots"][1]["beat"]="Look at the"
        self.assertTrue(screen(p)["flags"])
    def test_repeat(self):
        p=plan();p["shots"]=[p["shots"][0]]*3
        self.assertIn("framing repetition",screen(p)["flags"])
    def test_enum(self):
        p=plan();p["shots"][0]["framing"]="unknown"
        with self.assertRaises(ValueError):screen(p)
    def test_duplicate(self):
        with self.assertRaises(ValueError):parse('{"title":"a","title":"b"}')

    def test_schema_and_validator_limits(self):
        self.assertEqual(SCHEMA["properties"]["title"]["maxLength"],100)
        p=plan()
        for field in ("beat","action","reveal"):
            spec=SCHEMA["properties"]["shots"]["items"]["properties"][field]
            self.assertEqual((spec["minLength"],spec["maxLength"]),(1,220))
            p=plan();p["shots"][0][field]="x"*221
            with self.assertRaises(ValueError):screen(p)
            p=plan();p["shots"][0][field]=" "*220+"a"
            with self.assertRaises(ValueError):screen(p)
        p=plan();p["title"]="x"*101
        with self.assertRaises(ValueError):screen(p)
    def test_short_label_not_editorial_pass(self):
        p=plan();p["shots"][0]["beat"]="Discovery."
        self.assertEqual(screen(p)["editorial_status"],"HEURISTIC_HOLD")
    def test_frozen_model(self):
        self.assertEqual(list(MODELS),["qwen7"])
        self.assertEqual(len(MODELS["qwen7"][1]),64)
