import re
import unittest

from exrex import simplify


class SimplifyAnchorTest(unittest.TestCase):

    def test_string_anchors_and_word_boundaries(self):
        cases = (
            (r'\Acat', ('catfish', 'a cat', '\ncat')),
            (r'cat\Z', ('tomcat', 'catfish', 'cat\n')),
            (r'\bcat\b', ('a cat!', 'bobcat', 'cats')),
            (r'\Bcat\B', ('scattered', 'cat!', 'a catfish', 'bobcat')),
        )
        for pattern, samples in cases:
            simplified = simplify(pattern)
            for sample in samples:
                self.assertEqual(bool(re.search(pattern, sample)),
                                 bool(re.search(simplified, sample)),
                                 (pattern, simplified, sample))


if __name__ == '__main__':
    unittest.main()
