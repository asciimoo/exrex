# -*- coding: utf-8 -*-
import re
import unittest
from itertools import product

from exrex import count, generate, getone

TEXTS = [''.join(t) for n in range(7) for t in product('abc', repeat=n)]


class BackReferenceTest(unittest.TestCase):

    def assert_same_as_re(self, *regexes):
        """generate() gives every string that re matches, getone() one of them"""
        for regex in regexes:
            expected = sorted(t for t in TEXTS if re.match('(?:%s)$' % regex, t))
            self.assertTrue(expected, regex)
            self.assertEqual(sorted(set(generate(regex))), expected, regex)
            for _ in range(50):
                self.assertTrue(getone(regex) in expected, regex)

    def test_optional_group(self):
        self.assert_same_as_re(
            r'(a)?b\1', r'(a)??b\1', r'(?P<x>a|b)?c(?P=x)', r'(a|b){0,2}c\1',
            r'((a|b)c)?\1\2', r'((a)?b)c\2', r'c|(a)?b\1', r'(a)?(?:b|c\1)',
            r'(a)?(b)?\2', r'(a)?(b)?\1\2', r'(a)?(\1b)?', r'(a?)b\1', r'(a|)b\1')

    def test_optional_group_is_not_skipped(self):
        # There are too many strings without the group to try them first.
        self.assertEqual(next(generate(r'(a)?[bc]{20}\1')), 'a' + 'b' * 20 + 'a')

    def test_alternatives(self):
        self.assert_same_as_re(
            r'(?:(a)|b)\1', r'(?:b|(a))\1', r'(?:(a)|(b))\1', r'((a)|b)c\2',
            r'(?:(a)|(b))(?:\1|\2)', r'(?:(a)|(b))(?:\1|c)', r'(?:(a)|b)(?:\1|b)(c\1)?')

    def test_repeats(self):
        self.assert_same_as_re(
            r'(?:(a|b)c|c){1,2}\1', r'(?:(a)?b\1){2}', r'(?:(a)|\1b){1,3}',
            r'(?:(a)|b){0,3}\1', r'(?:(a)|(b)){2}\1\2', r'(?:(?:(a)|b)c){1,2}\1')

    def test_no_match(self):
        for regex in (r'(?:(a)|(b))\1\2', r'(?!(a))b\1', r'(a){0}\1'):
            self.assertEqual(list(generate(regex)), [], regex)
            self.assertRaises(ValueError, getone, regex)

    def test_lookahead(self):
        # The direction of a lookahead is not the number of a group.
        regex = r'(a)(?=b)b*\1'
        for s in list(generate(regex)) + [getone(regex)]:
            self.assertTrue(re.match('(?:%s)$' % regex, s), s)

    def test_issue_43(self):
        regex = r'(19[0-9][0-9]|20[0-9][0-9]|[0-9][0-9]){0,1}@?(alae|yassine?)@?\1@?'
        strings = list(generate(regex))
        self.assertEqual(len(strings), count(regex))
        for s in strings:
            self.assertTrue(re.match('(?:%s)$' % regex, s), s)

    def test_issue_76(self):
        self.assertEqual(list(generate('(?P<var>[a])?   (?P=var)')), ['a   a'])


if __name__ == '__main__':
    unittest.main()
