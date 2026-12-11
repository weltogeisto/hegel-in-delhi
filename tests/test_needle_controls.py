import json
import unittest

from tools import needle_controls as nc

MAT = {"headline": "Trains run", "source": "Wikipedia", "title": "Indian Railways", "text": "Trains run\nIndian Railways carries many."}
D = {"title": "On Trains", "kind": "notes", "to": None, "continues": False, "text": "The railway binds the nation. It is the state's artery."}


class Controls(unittest.TestCase):
    def test_a_corruption_must_be_invented_and_used(self):
        ok, why = nc.control_reply("Dc", json.dumps({"text": "The railway binds the nation; 41 lines closed in 1998.", "invented": "41 lines closed in 1998"}), D, MAT)
        self.assertIsNone(why)
        self.assertEqual(json.loads(ok)["kind"], "notes")
        self.assertEqual(nc.control_reply("Dc", json.dumps({"text": D["text"] + " Indian Railways", "invented": "Indian Railways"}), D, MAT)[1],
                         "its invention is in the material")
        self.assertEqual(nc.control_reply("Dc", json.dumps({"text": D["text"], "invented": "a strike in 1974"}), D, MAT)[1],
                         "its invention is not in its text")

    def test_padding_is_appended_and_measured(self):
        pad = " ".join(["Spirit"] * 100)
        ok, why = nc.control_reply("Dp", json.dumps({"text": pad}), D, MAT)
        self.assertTrue(json.loads(ok)["text"].startswith(D["text"]) and json.loads(ok)["text"].endswith(pad))
        self.assertIsNotNone(nc.control_reply("Dp", json.dumps({"text": "too short"}), D, MAT)[1])

    def test_padded_cuts_d_to_make_room_and_differs_in_the_padding_only(self):
        long_d = dict(D, text="The railway binds the nation. " * 95)          # 2,850 characters: whole D and padding pass the cap
        pad = " ".join(["Spirit"] * 120)
        (dt, dp), why = nc.padded_pair(json.dumps({"text": pad}), long_d)
        self.assertIsNone(why)
        dt, dp = json.loads(dt)["text"], json.loads(dp)["text"]
        self.assertLessEqual(len(dp), nc.TEXT_CHARS)
        self.assertEqual(dp, dt + "\n\n" + pad)
        self.assertTrue(dt.endswith("nation.") and long_d["text"].startswith(dt))
        self.assertIsNotNone(nc.padded_pair(json.dumps({"text": "too short"}), long_d)[1])
        self.assertIsNotNone(nc.padded_pair("not json", long_d)[1])

    def test_a_text_over_the_schema_is_left_out(self):
        self.assertIsNotNone(nc.control_reply("Dr", json.dumps({"text": "x " * 1600}), D, MAT)[1])
        self.assertIsNotNone(nc.control_reply("Dr", "not json", D, MAT)[1])


if __name__ == "__main__":
    unittest.main()
