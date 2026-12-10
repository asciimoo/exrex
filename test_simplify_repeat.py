# -*- coding: utf-8 -*-
import re
import unittest

from exrex import simplify


class SimplifyRepeatTest(unittest.TestCase):

    def assert_same(self, regex, texts):
        s = simplify(regex)
        for text in texts:
            self.assertEqual(
                re.match('(?:%s)$' % regex, text) is not None,
                re.match('(?:%s)$' % s, text) is not None,
                '%r -> %r, text %r' % (regex, s, text))

    def test_repeated_sequence(self):
        texts = ('', 'a', 'ab', 'abb', 'abab', 'ababab', 'abc', 'c', 'ac')
        for regex in ('(?:ab)+', '(?:ab)*', '(?:ab){2}', '(?:ab){1,2}',
                      '(?:ab)+?', '(?:ab)?c', '((?:ab)+)', '(?:(?:ab))+'):
            self.assert_same(regex, texts)

    def test_open_upper_bound(self):
        self.assert_same('a{2,}', ('', 'a', 'aa', 'aaa'))
        self.assert_same('(?:ab){3,}', ('ab', 'abab', 'ababab', 'abababab'))

    def test_possessive_repeat(self):
        try:
            re.compile('a++')
        except re.error:
            return  # Possessive quantifiers require Python 3.11.
        texts = ('', 'a', 'aa', 'aaa', 'aaaa', 'b', 'ab', 'aab', 'abab')
        for regex in ('a++a', 'a*+b', 'a?+a', 'a{1,2}+a', 'a{2,}+b',
                      'a{2}+b', '(?:ab)++', '(?:a{2}+)+'):
            self.assert_same(regex, texts)

    def test_repeated_zero_width_atoms(self):
        quantifiers = ['+', '*?', '{1,2}']
        try:
            re.compile('a++')
        except re.error:
            pass
        else:
            quantifiers.extend(['++', '*+', '?+', '{1,2}+'])
        for quantifier in quantifiers:
            for pattern in (r'(?:\b)%sword', r'(?:^)%sword', r'a(?:|)%sb',
                            r'a(?:)%sb', r'(?:\B)%sb', r'(?:$)%s'):
                self.assert_same(pattern % quantifier,
                                 ('', 'word', 'b', 'ab', 'aab', 'sword'))

    def test_nested_repeat(self):
        texts = ('', 'a', 'aa', 'aaa', 'aaaa', 'aaaaaa', 'abc', 'abcbc', 'bc')
        for regex in ('(?:a{2}){3}', '(?:a*)?', '(?:a{2})+', '(?:a??)?',
                      '(?:a(?:bc)+)?', '(?:a+?)*'):
            self.assert_same(regex, texts)

    def test_repeated_branch_in_capture(self):
        texts = ('', 'a', 'bc', 'abc', 'bca', 'abcc', 'bcc')
        for regex in ('((?:a|bc)*)', '((?:a|bc)+?)', '(?:a|bc){2}'):
            self.assert_same(regex, texts)

    def test_atoms_are_not_wrapped(self):
        for regex in ('a+', '[ab]*', '(ab)+', '.*?', '(?:a)+'):
            self.assertFalse('(?:' in simplify(regex), regex)


if __name__ == '__main__':
    unittest.main()
