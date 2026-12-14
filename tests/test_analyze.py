"""Tests for the Python cyberbullying classifier.

Run with:  python3 -m unittest discover -s tests -v
"""

import unittest

from textcheck.analyze import PRIORITY, analyse_text
from textcheck.examples import EXAMPLES
from textcheck.rules import CATEGORIES

BY_ID = {example.id: example for example in EXAMPLES}


class AnalyseTextTest(unittest.TestCase):
    def test_single_mild_insult_stays_low(self):
        result = analyse_text(BY_ID["mild"].text)
        self.assertEqual(result.level, "Low")
        self.assertLess(result.score, 30)
        self.assertTrue(any(c.id == "insult" and c.matches for c in result.categories))

    def test_harassing_example_is_medium_with_several_categories(self):
        result = analyse_text(BY_ID["harassing"].text)
        self.assertEqual(result.level, "Medium")
        self.assertGreaterEqual(result.score, 30)
        self.assertLess(result.score, 70)
        active = {c.id for c in result.categories if c.matches}
        for expected in ("insult", "exclusion", "shaming", "harassment"):
            self.assertIn(expected, active)

    def test_threatening_example_is_high_and_above_mild(self):
        threat = analyse_text(BY_ID["threatening"].text)
        mild = analyse_text(BY_ID["mild"].text)
        self.assertEqual(threat.level, "High")
        self.assertGreaterEqual(threat.score, 70)
        self.assertGreater(threat.score, mild.score)

    def test_doxxing_example_finds_contacts(self):
        result = analyse_text(BY_ID["doxxing"].text)
        self.assertEqual(result.level, "High")
        doxxing = next(c for c in result.categories if c.id == "doxxing")
        phrases = [match.phrase for match in doxxing.matches]
        self.assertTrue(any("07700 900123" in phrase for phrase in phrases))
        self.assertTrue(any("maple street" in phrase.lower() for phrase in phrases))
        self.assertTrue(any("Oakwood High School" in phrase for phrase in phrases))

    def test_harmless_text_has_no_flags(self):
        result = analyse_text("Hi, can you help me with the maths homework after class?")
        self.assertEqual(result.score, 0)
        self.assertEqual(result.level, "Low")
        self.assertEqual(result.flags, [])
        self.assertEqual(len(result.segments), 1)

    def test_term_does_not_match_inside_a_longer_word(self):
        result = analyse_text("The classic display was fine and nobody was dumbfounded.")
        self.assertEqual(result.flags, [])

    def test_highlight_offsets_rebuild_the_original_text(self):
        text = BY_ID["harassing"].text
        result = analyse_text(text)
        rebuilt = ""
        for segment in result.segments:
            if segment.category_id:
                self.assertEqual(
                    text[len(rebuilt):len(rebuilt) + len(segment.text)],
                    segment.text,
                )
            rebuilt += segment.text
        self.assertEqual(rebuilt, text)

    def test_detects_an_imperative_threat(self):
        result = analyse_text("If you tell the teacher, I'm gonna hurt you.")
        self.assertEqual(result.level, "High")
        threat = next(c for c in result.categories if c.id == "threat")
        self.assertGreater(len(threat.matches), 0)

    def test_terms_match_in_any_letter_case(self):
        result = analyse_text("YOU ARE SO STUPID AND PATHETIC.")
        self.assertEqual(result.level, "Low")
        insult = next(c for c in result.categories if c.id == "insult")
        phrases = {match.phrase.upper() for match in insult.matches}
        self.assertIn("STUPID", phrases)
        self.assertIn("PATHETIC", phrases)

    def test_every_category_has_a_highlight_priority(self):
        self.assertEqual({category.id for category in CATEGORIES}, set(PRIORITY))

    def test_empty_input(self):
        result = analyse_text("")
        self.assertEqual(result.score, 0)
        self.assertEqual(result.flags, [])
        self.assertEqual(result.words, 0)


if __name__ == "__main__":
    unittest.main()
