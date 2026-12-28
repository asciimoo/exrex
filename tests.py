#!/usr/bin/env python
# -*- coding: utf-8 -*-

# This file is part of exrex.
#
# exrex is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# exrex is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with exrex. If not, see < http://www.gnu.org/licenses/ >.
#
# (C) 2012- by Adam Tauber, <asciimoo@gmail.com>

from exrex import generate, count, getone, CATEGORIES, simplify
from os.path import dirname, join
from subprocess import Popen, PIPE
import re
try: 
    import re._parser as sre_parse
except ImportError: # Python < 3.11
    from re import sre_parse
from sys import executable, exit, version_info

IS_PY3 = version_info[0] == 3

RS = {
    '[ab](?:c|de|fg)': ['ac', 'ade', 'afg', 'bc', 'bde', 'bfg'],
    '[ab](?:c|de)(?:f|gh)': [
        'acf', 'acgh', 'adef', 'adegh', 'bcf', 'bcgh', 'bdef', 'bdegh'],
    '[ab]{1,2}(?:c|de)': [
        prefix + suffix for prefix in ['a', 'b', 'aa', 'ab', 'ba', 'bb']
        for suffix in ['c', 'de']],
    '(a|b)': ['a', 'b'],
    '[ab][cd]': ['ac', 'ad', 'bc', 'bd'],
    'a|ab': ['a', 'ab'],
    '[0-2]': ['0', '1', '2'],
    '[a-cb]': ['a', 'b', 'c'],
    '[a-cb-d]{2}': [x + y for x in 'abcd' for y in 'abcd'],
    '[\\w\\d]': CATEGORIES[sre_parse.CATEGORY_WORD],
    '(foo|bar)(20|)16': ['foo2016', 'foo16', 'bar2016', 'bar16'],
    '[12]{1,2}': ['1', '2', '11', '12', '21', '22'],
    '((hai){2}|world)!': ['haihai!', 'world!'],
    '[ab]{1,3}': ['a', 'b', 'aa', 'ab', 'ba', 'bb', 'aaa', 'aab', 'aba', 'abb', 'baa', 'bab', 'bba', 'bbb'],
    '\d': list(map(str, range(0, 10))),
    'a[b]?(c){0,1}': ['a', 'ac', 'ab', 'abc'],
    '(a(b(c(d(e(f))))))': ['abcdef'],
    '(a(b(c(d(e(f){1,2}))))){1,2}': ['abcdef', 'abcdeff', 'abcdefabcdef',
                                     'abcdefabcdeff', 'abcdeffabcdef', 'abcdeffabcdeff'],
    '[^a]': [x for x in CATEGORIES['category_any'] if x != 'a'],
    '[^asdf]': [x for x in CATEGORIES['category_any'] if x not in 'asdf'],
    'asdf': ['asdf'],
    '(as|df)': ['as', 'df'],
    '[áíő]': [u'á', u'í', u'ő'],
    '(a|b)(1|2)\\1\\2\\1\\2': ['a1a1a1', 'a2a2a2', 'b1b1b1', 'b2b2b2'],
    '(a)?b\\1': ['aba'],
    '(a|b)\\1{1,2}': ['aa', 'aaa', 'bb', 'bbb'],
    '(?=x)': ['x'],
    'a(?=$)': ['a'],
    'a(?:b(?=$))?': ['a', 'ab'],
    'a(?:b|(?=$))': ['ab', 'a'],
    'a((?!x))b': ['ab'],
    'a()\\1b': ['ab'],
    '\\da{2}': ['0aa', '1aa', '2aa', '3aa', '4aa', '5aa', '6aa', '7aa', '8aa', '9aa'],
    '\\w': CATEGORIES[sre_parse.CATEGORY_WORD],
    '\\W': CATEGORIES[sre_parse.CATEGORY_NOT_WORD]
}

BIGS = [
    '^a*$',
    '^[a-zA-Z]+$',
    '^(foo){3,}$',
    '^([^/]+)(.*)$',
    '^[^/]+(.*)$',
    '^([^/]+).*$',
    '^[^asdf]+$',
    '^a{5,}?',
    '^a[^bcd]*?e',
    '^([^0-9]{2,}|(a|s|d|f|g)+|[a-z]+)+$',
    '^([^ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz]|asdf)+$',
    '^(1[0-2]|0[1-9])(:[0-5]\d){2} (A|P)M$',
    '(.*)\\1'
]


def gen_test():
    for regex, result in RS.items():
        try:
            assert list(generate(regex)) == result
        except:
            print('[E] Assertion error! "%s"\n\t%r != %r' %
                  (regex, list(generate(regex)), result))
            return -1
    return 0


def count_test():
    for regex, result in RS.items():
        c = count(regex)
        l = len(result)
        try:
            assert c == l
        except:
            if IS_PY3:
                print('[E] Assertion error! "%s"\n\t%d != %d' % (regex, c, l))
                return -1
            else:
                print('[E] Assertion error! "%s"\n\t%d != %d' %
                      (regex.decode('utf-8'), c, l))
                return -1
    return 0


def getone_test(tries=200):
    for regex, _ in RS.items():
        for _ in range(tries):
            try:
                s = getone(regex)
                if IS_PY3:
                    assert re.match(regex, s, re.U)
                else:
                    assert re.match(regex, s.encode('utf-8'), re.U)
            except Exception:
                if IS_PY3:
                    print('[E] Assertion error! "%s"\n\t%s not match' %
                          (regex, s))
                    return -1
                else:
                    print('[E] Assertion error! "%s"\n\t%s not match' %
                          (regex.decode('utf-8'), s))
                    return -1
    for regex in BIGS:
        for _ in range(tries):
            try:
                s = getone(regex)
                if IS_PY3:
                    assert re.match(regex, s, re.U)
                else:
                    assert re.match(regex, s.encode('utf-8'), re.U)
            except:
                if IS_PY3:
                    print('[E] Assertion error! "%s"\n\t%s not match' %
                          (regex, s))
                    return -1
                else:
                    print('[E] Assertion error! "%s"\n\t%s not match' %
                          (regex.decode('utf-8'), s))
                    return -1
    return 0


def simplify_test():
    for regex, result in RS.items():
        new_regex = simplify(regex)
        if not IS_PY3:
            new_regex = new_regex.encode('utf-8')
        r = list(generate(new_regex))
        try:
            assert r == result
        except:
            print('[E] Assertion error! "%s"\n\t%r != %r' % (regex, r, result))
            return -1


def cli_test():
    if version_info < (3, 4):
        # The CLI's FileType(encoding=...) requires Python 3.4 (#66).
        print('[S] Command-line tests require Python 3.4 or newer')
        return 0
    cases = [
        (['-m', '0', '[ab]'], ''),
        ([r'[^\s\S]'], ''),
        (['[ab]'], 'a\nb\n'),
        (['-m', '-1', '[ab]'], 'a\nb\n'),
        (['-m', '1', '[ab]'], 'a\n'),
        (['-m', '2', '[ab]'], 'a\nb\n'),
        (['-m', '3', '[ab]'], 'a\nb\n'),
        (['-m', str(2 ** 64), '[ab]'], 'a\nb\n'),
        (['-d', '|', '[ab]'], 'a|b'),
        (['-d', '|', '-m', '0', '[ab]'], ''),
        (['-d', '|', '-m', '1', '[ab]'], 'a'),
        (['-d', '|', r'[^\s\S]'], ''),
        (['a{0}'], '\n'),
        (['-d', '|', 'a{0}'], ''),
        (['[ab]{0,1}'], '\na\nb\n'),
        (['-m', '1', '[ab]{0,1}'], '\n'),
    ]
    errors = 0
    for args, expected in cases:
        command = [executable, join(dirname(__file__), 'exrex.py')] + args
        process = Popen(command, stdout=PIPE, stderr=PIPE)
        stdout, stderr = process.communicate()
        if process.returncode or stdout != expected.encode('utf-8') or stderr:
            print('[E] CLI error! %r\n\tstatus=%r stdout=%r stderr=%r' %
                  (args, process.returncode, stdout, stderr))
            errors += 1
    return errors


if __name__ == '__main__':
    tests = {'generation': gen_test,
             'count': count_test,
             'random generation': getone_test,
             'simplification': simplify_test,
             'command line': cli_test}
    for i, (test_name, test) in enumerate(tests.items()):
        errors = test()
        if not errors:
            print('[+] {0} test passed'.format(test_name))
        else:
            print('[-] {0} test failed'.format(test_name))
            exit(i + 1)
