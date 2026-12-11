import re
import sys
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

    def test_global_flags(self):
        cases = [
            ('(?im)^cat$', ('Cat', 'a\nCAT\nb', 'cats')),
            ('(?s)a.b', ('a\nb', 'a b', 'ab')),
            (r'(?x)a\ \# b', ('a #b', 'a#b')),
        ]
        if sys.version_info >= (3, 3):
            cases.append((r'(?a)^\w+$', (u'caf\u00e9', 'cafe')))
        for pattern, samples in cases:
            simplified = simplify(pattern)
            for sample in samples:
                self.assertEqual(bool(re.search(pattern, sample)),
                                 bool(re.search(simplified, sample)),
                                 (pattern, simplified, sample))
        self.assertEqual(simplify('abc'), 'abc')

    def test_lookarounds(self):
        cases = (
            (r'(?<=ab)c', ('abc', 'c', 'cab')),
            (r'(?<!ab)c', ('abc', 'c', 'cab')),
            (r'a(?=(b|cd))', ('ab', 'acd', 'ax')),
            (r'a(?!(b|cd))(.)', ('ab', 'acd', 'ax')),
            (r'(a)(?!\1[1])b', ('ab', 'aab', 'aa1b')),
        )
        if sys.version_info >= (3, 6):
            cases += (
                (r'(?<!(?i:aa|bb)c)d', ('AAcd', 'bbcd', 'aacd', 'd')),
                (r'(?=(?i:a(?-i:b)))..', ('Ab', 'AB')),
                (r'(?=(?x:a\ \#))...', ('a #', 'a#')),
            )
        if sys.version_info >= (3, 11):
            cases += (
                (r'(?!(?>x))y', ('y', 'xy', 'x')),
                (r'(?=(?>a|ab)c)', ('ac', 'abc')),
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
