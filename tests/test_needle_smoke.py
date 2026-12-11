import unittest

from tools import needle_smoke as ns


def c(**k):
    base = {"invalid": 0, "cut_offs": 0, "particulars_mean": 0.5, "copied": 0, "thinking_chars_mean": 4000, "opens_like_a_diary": 0}
    return dict(base, **k)


L = c()


class Gate(unittest.TestCase):
    def test_a_clean_configuration_lives(self):
        self.assertEqual(ns.deaths(c(), L, True), [])

    def test_the_plans_kills(self):
        self.assertTrue(ns.deaths(c(invalid=2), L, True))
        self.assertTrue(ns.deaths(c(cut_offs=2), L, True))
        self.assertFalse(ns.deaths(c(invalid=1, cut_offs=1), L, True))
        self.assertTrue(ns.deaths(c(thinking_chars_mean=1999), L, True))
        self.assertFalse(ns.deaths(c(thinking_chars_mean=None), L, False))     # thinking off: not measured
        self.assertTrue(ns.deaths(c(particulars_mean=0.76), L, True))
        self.assertFalse(ns.deaths(c(particulars_mean=0.75), L, True))
        self.assertTrue(ns.deaths(c(copied=1), L, True))
        self.assertTrue(ns.deaths(c(copied=None), L, True))                    # a guard not run does not pass

    def test_a_loop_kills(self):
        self.assertTrue(ns.deaths(c(loops=1), L, True))
        self.assertFalse(ns.deaths(c(loops=0), L, True))
        para = "the universal will is at the same time a particular will in the state. "
        self.assertGreater(ns.repeated_share(para * 3), ns.LOOP)
        self.assertEqual(ns.repeated_share("one two three four five six seven eight nine ten"), 0.0)

    def test_when_L_has_no_particulars_the_slack_is_the_limit(self):
        base = c(particulars_mean=0.0)
        self.assertFalse(ns.deaths(c(particulars_mean=0.25), base, True))
        self.assertTrue(ns.deaths(c(particulars_mean=0.26), base, True))


class Pick(unittest.TestCase):
    def test_thinking_on_first_then_diary_then_particulars_then_dose(self):
        lives = [("X0-100n", 1.0, False, c(opens_like_a_diary=0)), ("X0-150t", 1.5, True, c(opens_like_a_diary=2)),
                 ("X0-075t", 0.75, True, c(opens_like_a_diary=1))]
        self.assertEqual(ns.pick(lives), "X0-075t")
        lives = [("X0-075t", 0.75, True, c()), ("X0-150t", 1.5, True, c(particulars_mean=0.1)), ("X0-100t", 1.0, True, c())]
        self.assertEqual(ns.pick(lives), "X0-150t")
        lives = [("X0-075t", 0.75, True, c()), ("X0-150t", 1.5, True, c()), ("X0-100t", 1.0, True, c())]
        self.assertEqual(ns.pick(lives), "X0-100t")
        lives = [("X0-075t", 0.75, True, c()), ("X0-125t", 1.25, True, c())]
        self.assertEqual(ns.pick(lives), "X0-075t")                           # equally near 1.0: the lower
        self.assertIsNone(ns.pick([]))

    def test_thinking_off_only_when_no_thinking_on_lives(self):
        self.assertEqual(ns.pick([("X1-100n", 1.0, False, c())]), "X1-100n")

    def test_sentence_mean(self):
        self.assertEqual(ns.sentence_mean("One two three. Four five!"), 2.5)
        self.assertIsNone(ns.sentence_mean(""))


if __name__ == "__main__":
    unittest.main()
