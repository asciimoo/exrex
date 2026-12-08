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

    def test_lookarounds(self):
        cases = (
            (r'(?<=ab)c', ('abc', 'c', 'cab')),
            (r'(?<!ab)c', ('abc', 'c', 'cab')),
            (r'a(?=(b|cd))', ('ab', 'acd', 'ax')),
            (r'a(?!(b|cd))(.)', ('ab', 'acd', 'ax')),
        )
        for pattern, samples in cases:
            simplified = simplify(pattern)
            for sample in samples:
                expected = re.search(pattern, sample)
                actual = re.search(simplified, sample)
                self.assertEqual((actual.span(), actual.groups()) if actual else None,
                                 (expected.span(), expected.groups()) if expected else None,
                                 (pattern, simplified, sample))


if __name__ == '__main__':
    unittest.main()
