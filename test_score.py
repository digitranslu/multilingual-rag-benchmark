import unittest

import score


class Retrieval(unittest.TestCase):
    def test_bm25(self):
        for config, expected in zip(score.CONFIGS, ((10, 9, 9, 15, 13, 12),
                                                     (11, 9, 9, 15, 13, 12),
                                                     (15, 10, 10, 19, 14, 13))):
            self.assertEqual(score.summarize(score.grade(score.bm25(config), config)), expected)

    def test_saved(self):
        observed = score.rows(score.ROOT / "observations/rankings.jsonl")
        for config, expected in zip(score.CONFIGS, ((12, 9, 9, 19, 16, 16),
                                                     (13, 11, 11, 19, 17, 16),
                                                     (18, 14, 14, 20, 18, 18))):
            rows = [r for r in observed if r["configuration"] == config
                    and r["system"] == "DigiRAG-hybrid-component"]
            pairs = score.grade(rows, config)
            self.assertEqual(score.summarize(pairs), expected)
            self.assertFalse(any(q.startswith("Q6") for q in pairs))

    def test_prevent_missing_queries_and_bad_ranks(self):
        rows = list(score.bm25("baseline"))
        for bad in [rows[:-1], rows + rows[:1]]:
            with self.assertRaises(ValueError):
                score.grade(bad, "baseline")
        rows[0]["ranking"][0] = rows[0]["ranking"][1]
        with self.assertRaises(ValueError):
            score.grade(rows, "baseline")

    def test_editorial_grades(self):
        saved = score.rows(score.ROOT / "observations/answers.jsonl")
        for setting, count in (("baseline", 17), ("current-and-headings", 16), ("table-diagnostic", 4)):
            responses = [r for r in saved if r["condition"] == setting]
            self.assertEqual(sum(bool(r["complete_or_correct_abstention"] and r["gold_cited"])
                                 for r in responses), count)


if __name__ == "__main__":
    unittest.main()
