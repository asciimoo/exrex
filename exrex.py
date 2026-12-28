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

try:
    from future_builtins import map, range
except:
    pass
from re import match, U
try:
    import re._parser as sre_parse
except ImportError: # Python < 3.11
    from re import sre_parse
from itertools import tee
from random import choice, randint
from types import GeneratorType

from sys import version_info
IS_PY3 = version_info[0] == 3
IS_PY36_OR_GREATER = IS_PY3 and version_info[1] > 5

if IS_PY3:
    unichr = chr

__all__ = (
    'generate',
    'CATEGORIES',
    'count',
    'parse',
    'getone',
    'sre_to_string',
    'simplify'
)

_ANCHORS = {
    sre_parse.AT_BEGINNING: '^',
    sre_parse.AT_END: '$',
    sre_parse.AT_BEGINNING_STRING: r'\A',
    sre_parse.AT_END_STRING: r'\Z',
    sre_parse.AT_BOUNDARY: r'\b',
    sre_parse.AT_NON_BOUNDARY: r'\B',
}

CATEGORIES = {
    sre_parse.CATEGORY_SPACE: sorted(sre_parse.WHITESPACE),
    sre_parse.CATEGORY_NOT_SPACE: [unichr(x) for x in range(256) if
                                   match(r'\S', unichr(x), U)],
    sre_parse.CATEGORY_DIGIT: sorted(sre_parse.DIGITS),
    sre_parse.CATEGORY_NOT_DIGIT: [unichr(x) for x in range(256) if
                                   match(r'\D', unichr(x), U)],
    sre_parse.CATEGORY_WORD: [unichr(x) for x in range(256) if
                              match(r'\w', unichr(x), U)],
    sre_parse.CATEGORY_NOT_WORD: [unichr(x) for x in range(256) if
                                  match(r'\W', unichr(x), U)],
    'category_any': [unichr(x) for x in range(32, 123)]
}


def _build_reverse_categories():
    reverse = {}
    for key, value in sre_parse.CATEGORIES.items():
        if not hasattr(value[1], '__iter__'):
            continue

        for vv in value[1]:
            if value[0] == sre_parse.IN and vv[0] == sre_parse.CATEGORY:
                reverse.update({vv[1]: key})

    return reverse


REVERSE_CATEGORIES = _build_reverse_categories()


def comb(g, i):
    for c in g:
        g2, i = tee(i)
        for c2 in g2:
            yield c + c2


def mappend(g, c):
    for cc in g:
        yield cc + c


def dappend(g, d, k):
    for cc in g:
        # A reference to a group that was skipped never matches.
        if d.get(k) is not None:
            yield cc + d[k]


def _in(d):
    # A single range has no overlapping items.
    if len(d) == 1 and d[0][0] == sre_parse.RANGE:
        return list(map(unichr, range(d[0][1][0], d[0][1][1] + 1)))
    ret = []
    neg = False
    for i in d:
        if i[0] == sre_parse.RANGE:
            subs = map(unichr, range(i[1][0], i[1][1] + 1))
            if neg:
                for char in subs:
                    try:
                        ret.remove(char)
                    except:
                        pass
            else:
                ret.extend(subs)
        elif i[0] == sre_parse.LITERAL:
            if neg:
                try:
                    ret.remove(unichr(i[1]))
                except:
                    pass
            else:
                ret.append(unichr(i[1]))
        elif i[0] == sre_parse.CATEGORY:
            subs = CATEGORIES.get(i[1], [''])
            if neg:
                for char in subs:
                    try:
                        ret.remove(char)
                    except:
                        pass
            else:
                ret.extend(subs)
        elif i[0] == sre_parse.NEGATE:
            ret = list(CATEGORIES['category_any'])
            neg = True
    # Items can overlap (eg.: [a-cb]), but each character matches only once.
    seen = set()
    return [c for c in ret if not (c in seen or seen.add(c))]


def prods(orig, ran, items, limit, grouprefs):
    for o in orig:
        for r in ran:
            if r == 0:
                yield o
            else:
                ret = [o]
                for _ in range(r):
                    ret = ggen(
                        ret, _gen, items, limit=limit, count=False, grouprefs=grouprefs)
                for i in ret:
                    yield i


def ggen(g1, f, *args, **kwargs):
    groupref = None
    grouprefs = kwargs.get('grouprefs', {})
    if 'groupref' in kwargs.keys():
        groupref = kwargs.pop('groupref')
    for a in g1:
        g2 = f(*args, **kwargs)
        if isinstance(g2, (GeneratorType, list)):
            for b in g2:
                # Undo the capture afterwards, the next string can skip the
                # group or keep its value from an earlier repetition.
                previous = grouprefs.get(groupref)
                grouprefs[groupref] = b
                yield a + b
                grouprefs[groupref] = previous
        else:
            yield g2


def concit(g1, seqs, limit, grouprefs):
    for a in g1:
        for s in seqs:
            for b in _gen(s, limit, grouprefs=grouprefs):
                yield a + b


def _is_referenced(items, d, grouprefs):
    """True if d has a back-reference to a group of items that is not set yet"""
    return any(op == sre_parse.SUBPATTERN and grouprefs.get(av[0]) is None
               and (sre_parse.GROUPREF, av[0]) in d for op, av in items)


def _gen(d, limit=20, count=False, grouprefs=None):
    """docstring for _gen"""
    if grouprefs is None:
        grouprefs = {}
    ret = ['']
    strings = 0
    literal = False
    for i in d:
        if i[0] == sre_parse.IN:
            subs = _in(i[1])
            if count:
                strings = (strings or 1) * len(subs)
            ret = comb(ret, subs)
        elif i[0] == sre_parse.LITERAL:
            literal = True
            ret = mappend(ret, unichr(i[1]))
        elif i[0] == sre_parse.CATEGORY:
            subs = CATEGORIES.get(i[1], [''])
            if count:
                strings = (strings or 1) * len(subs)
            ret = comb(ret, subs)
        elif i[0] == sre_parse.ANY:
            subs = CATEGORIES['category_any']
            if count:
                strings = (strings or 1) * len(subs)
            ret = comb(ret, subs)
        elif i[0] == sre_parse.MAX_REPEAT or i[0] == sre_parse.MIN_REPEAT:
            items = list(i[1][2])
            if i[1][1] + 1 - i[1][0] >= limit:
                r1 = i[1][0]
                r2 = i[1][0] + limit
            else:
                r1 = i[1][0]
                r2 = i[1][1] + 1
            # The back-reference never matches when its group is skipped.
            if r1 == 0 and _is_referenced(items, d, grouprefs):
                r1 = 1
            ran = range(r1, r2)
            if count:
                branch_count = 0
                for p in ran:
                    branch_count += pow(_gen(items, limit, True, grouprefs), p)
                strings = (strings or 1) * branch_count

            ret = prods(ret, ran, items, limit, grouprefs)
        elif i[0] == sre_parse.BRANCH:
            if count:
                branch_count = 0
                for x in i[1][1]:
                    branch_count += _gen(x, limit, True, grouprefs) or 1
                strings = (strings or 1) * branch_count
            ret = concit(ret, i[1][1], limit, grouprefs)
        elif i[0] == sre_parse.SUBPATTERN or i[0] == sre_parse.ASSERT:
            group, subexpr = i[1][0], i[1][1]
            if i[0] == sre_parse.ASSERT:
                group = None  # i[1][0] is the direction of the assertion
            elif IS_PY36_OR_GREATER:
                subexpr = i[1][3]
            if count:
                strings = (
                    strings or 1) * (sum(ggen([0], _gen, subexpr, limit=limit, count=True, grouprefs=grouprefs)) or 1)
            ret = ggen(ret, _gen, subexpr, limit=limit, count=False, grouprefs=grouprefs, groupref=group)
        # ignore ^ and $
        elif i[0] == sre_parse.AT:
            continue
        elif i[0] == sre_parse.NOT_LITERAL:
            subs = list(CATEGORIES['category_any'])
            if unichr(i[1]) in subs:
                subs.remove(unichr(i[1]))
            if count:
                strings = (strings or 1) * len(subs)
            ret = comb(ret, subs)
        elif i[0] == sre_parse.GROUPREF:
            literal = True
            ret = dappend(ret, grouprefs, i[1])
        elif i[0] == sre_parse.ASSERT_NOT:
            pass
        else:
            print('[!] cannot handle expression ' + repr(i))

    if count:
        if strings == 0 and literal:
            inc = True
            for i in d:
                if i[0] not in (sre_parse.AT, sre_parse.LITERAL, sre_parse.GROUPREF):
                    inc = False
            if inc:
                strings = 1
        return strings

    return ret


def _randone(d, limit=20, grouprefs=None):
    if grouprefs is None:
        grouprefs = {}
    """docstring for _randone"""
    ret = ''
    for i in d:
        if i[0] == sre_parse.IN:
            ret += choice(_in(i[1]))
        elif i[0] == sre_parse.LITERAL:
            ret += unichr(i[1])
        elif i[0] == sre_parse.CATEGORY:
            ret += choice(CATEGORIES.get(i[1], ['']))
        elif i[0] == sre_parse.ANY:
            ret += choice(CATEGORIES['category_any'])
        elif i[0] == sre_parse.MAX_REPEAT or i[0] == sre_parse.MIN_REPEAT:
            if i[1][1] + 1 - i[1][0] >= limit:
                min, max = i[1][0], i[1][0] + limit - 1
            else:
                min, max = i[1][0], i[1][1]
            items = list(i[1][2])
            if min < 1 <= max and _is_referenced(items, d, grouprefs):
                min = 1
            for _ in range(randint(min, max)):
                ret += _randone(items, limit, grouprefs)
        elif i[0] == sre_parse.BRANCH:
            ret += _randone(choice(i[1][1]), limit, grouprefs)
        elif i[0] == sre_parse.SUBPATTERN or i[0] == sre_parse.ASSERT:
            group, subexpr = i[1][0], i[1][1]
            if i[0] == sre_parse.ASSERT:
                group = None  # i[1][0] is the direction of the assertion
            elif IS_PY36_OR_GREATER:
                subexpr = i[1][3]
            subp = _randone(subexpr, limit, grouprefs)
            if group:
                grouprefs[group] = subp
            ret += subp
        elif i[0] == sre_parse.AT:
            continue
        elif i[0] == sre_parse.NOT_LITERAL:
            c = list(CATEGORIES['category_any'])
            if unichr(i[1]) in c:
                c.remove(unichr(i[1]))
            ret += choice(c)
        elif i[0] == sre_parse.GROUPREF:
            ret += grouprefs[i[1]]
        elif i[0] == sre_parse.ASSERT_NOT:
            pass
        else:
            print('[!] cannot handle expression "%s"' % str(i))

    return ret


def _is_atom(sre_obj):
    """True if a quantifier can directly follow the string of sre_obj"""
    if len(sre_obj) != 1:
        return False
    op, av = sre_obj[0]
    if op in (sre_parse.AT, sre_parse.MAX_REPEAT, sre_parse.MIN_REPEAT,
              getattr(sre_parse, 'POSSESSIVE_REPEAT', None)):
        return False
    if op == sre_parse.SUBPATTERN and not av[0]:
        return _is_atom(av[3] if IS_PY36_OR_GREATER else av[1])
    return True


def _repeated(sre_obj):
    ret = sre_to_string(sre_obj)
    if ret and _is_atom(sre_obj):
        return ret
    return '(?:{0})'.format(ret)


def _class_char(code):
    u = unichr(code)
    return '\\{0}'.format(u) if u in '\\]^-[' else u


def _class_to_string(items):
    """String of the items of a character class without the negation"""
    ret = u''
    for op, av in items:
        if op == sre_parse.LITERAL:
            ret += _class_char(av)
        elif op == sre_parse.RANGE:
            ret += '{0}-{1}'.format(_class_char(av[0]), _class_char(av[1]))
        elif op == sre_parse.CATEGORY:
            ret += REVERSE_CATEGORIES[av]
    return ret


def _flag_letters(mask):
    return ''.join(c for c in sorted(sre_parse.FLAGS) if sre_parse.FLAGS[c] & mask)


def sre_to_string(sre_obj, paren=True):
    """sre_parse object to string

    :param sre_obj: Output of sre_parse.parse()
    :type sre_obj: list
    :rtype: str
    """
    ret = u''
    for i in sre_obj:
        if i[0] == sre_parse.IN:
            prefix = ''
            if len(i[1]) and i[1][0][0] == sre_parse.NEGATE:
                prefix = '^'
            ret += u'[{0}{1}]'.format(prefix, _class_to_string(i[1]))
        elif i[0] == sre_parse.LITERAL:
            u = unichr(i[1])
            # Spaces and '#' are also special inside verbose-mode groups.
            if u in sre_parse.SPECIAL_CHARS or u in ' #\t\n\r\v\f':
                ret += '\\' + u
            else:
                ret += u
        elif i[0] == sre_parse.CATEGORY:
            ret += REVERSE_CATEGORIES[i[1]]
        elif i[0] == sre_parse.ANY:
            ret += '.'
        elif i[0] == sre_parse.BRANCH:
            # TODO simplifications here
            parts = [sre_to_string(x, paren=paren) for x in i[1][1]]
            if not any(parts):
                continue
            if i[1][0]:
                if len(parts) == 1:
                    paren = False
                prefix = ''
            else:
                prefix = '?:'
            branch = '|'.join(parts)
            # The enclosing parentheses may only be omitted when the branch
            # is the whole sequence; otherwise the alternation would also
            # swallow its sibling items (e.g. a common prefix).
            if paren or len(sre_obj) > 1:
                ret += '({0}{1})'.format(prefix, branch)
            else:
                ret += '{0}'.format(branch)
        elif i[0] == sre_parse.SUBPATTERN:
            subexpr = i[1][1]
            if IS_PY36_OR_GREATER:
                add_flags, del_flags, subexpr = i[1][1:]
                if add_flags or del_flags:
                    flags = _flag_letters(add_flags)
                    if del_flags:
                        flags += '-' + _flag_letters(del_flags)
                    ret += '(?{0}:{1})'.format(flags, sre_to_string(subexpr, paren=False))
                    continue
            if i[1][0]:
                ret += '({0})'.format(sre_to_string(subexpr, paren=False))
            else:
                ret += '{0}'.format(sre_to_string(subexpr, paren=paren))
        elif i[0] == sre_parse.NOT_LITERAL:
            ret += '[^{0}]'.format(_class_char(i[1]))
        elif i[0] in (sre_parse.MAX_REPEAT, getattr(sre_parse, 'POSSESSIVE_REPEAT', None)):
            if i[1][0] == i[1][1]:
                range_str = '{{{0}}}'.format(i[1][0])
            else:
                if i[1][0] == 0 and i[1][1] - i[1][0] == sre_parse.MAXREPEAT:
                    range_str = '*'
                elif i[1][0] == 1 and i[1][1] - i[1][0] == sre_parse.MAXREPEAT - 1:
                    range_str = '+'
                elif i[1][1] == sre_parse.MAXREPEAT:
                    range_str = '{{{0},}}'.format(i[1][0])
                else:
                    range_str = '{{{0},{1}}}'.format(i[1][0], i[1][1])
            if i[0] != sre_parse.MAX_REPEAT:
                range_str += '+'
            ret += _repeated(i[1][2]) + range_str
        elif i[0] == sre_parse.MIN_REPEAT:
            if i[1][0] == 0 and i[1][1] == sre_parse.MAXREPEAT:
                range_str = '*?'
            elif i[1][0] == 1 and i[1][1] == sre_parse.MAXREPEAT:
                range_str = '+?'
            elif i[1][1] == sre_parse.MAXREPEAT:
                range_str = '{{{0},}}?'.format(i[1][0])
            else:
                range_str = '{{{0},{1}}}?'.format(i[1][0], i[1][1])
            ret += _repeated(i[1][2]) + range_str
        elif i[0] == getattr(sre_parse, 'ATOMIC_GROUP', None):
            ret += '(?>{0})'.format(sre_to_string(i[1], paren=False))
        elif i[0] == sre_parse.GROUPREF:
            # Keep a following literal digit out of the group number.
            ret += '(?:\\{0})'.format(i[1])
        elif i[0] == sre_parse.AT:
            ret += _ANCHORS.get(i[1], '')
        elif i[0] in (sre_parse.ASSERT, sre_parse.ASSERT_NOT):
            direction, subexpr = i[1]
            behind = '<' if direction < 0 else ''
            operator = '=' if i[0] == sre_parse.ASSERT else '!'
            ret += '(?{0}{1}{2})'.format(behind, operator,
                                          sre_to_string(subexpr, paren=False))
        else:
            print('[!] cannot handle expression "%s"' % str(i))
    return ret


def simplify(regex_string):
    """Simplify a regular expression

    :param regex_string: Regular expression
    :type regex_string: str
    :rtype: str
    """
    r = parse(regex_string)
    return sre_to_string(r)


def parse(s):
    """Regular expression parser

    :param s: Regular expression
    :type s: str
    :rtype: list
    """
    if IS_PY3:
        r = sre_parse.parse(s, flags=U)
    else:
        r = sre_parse.parse(s.decode('utf-8'), flags=U)
    return list(r)


def generate(s, limit=20):
    """Creates a generator that generates all matching strings to a given regular expression

    :param s: Regular expression
    :type s: str
    :param limit: Range limit
    :type limit: int
    :returns: string generator object
    """
    return _gen(parse(s), limit)


def count(s, limit=20):
    """Counts all matching strings to a given regular expression

    :param s: Regular expression
    :type s: str
    :param limit: Range limit
    :type limit: int
    :rtype: int
    :returns: number of matching strings
    """
    return _gen(parse(s), limit, count=True)


def getone(regex_string, limit=20):
    """Returns a random matching string to a given regular expression

    :raises ValueError: if there is no matching string in 1000 tries
    """
    regex = parse(regex_string)
    for _ in range(1000):
        try:
            return _randone(regex, limit)
        except KeyError:
            # It skipped a group that has a back-reference.
            pass
    raise ValueError('no matching string found')


def argparser():
    import argparse
    from sys import stdout
    argp = argparse.ArgumentParser(
        description='exrex - regular expression string generator')
    argp.add_argument(
        '-o', '--output',
        help='Output file - default is STDOUT',
        metavar='FILE',
        default=stdout,
        type=argparse.FileType('w', encoding='utf-8')
    )
    argp.add_argument(
        '-l', '--limit',
        help='Max limit for range size - default is 20',
        default=20,
        action='store',
        type=int,
        metavar='N'
    )
    argp.add_argument(
        '-c', '--count',
        help='Count matching strings',
        default=False,
        action='store_true'
    )
    argp.add_argument(
        '-m', '--max-number',
        help='Max number of strings - default is -1',
        default=-1,
        action='store',
        type=int,
        metavar='N'
    )
    argp.add_argument(
        '-r', '--random',
        help='Returns a random string that matches to the regex',
        default=False,
        action='store_true'
    )
    argp.add_argument(
        '-s', '--simplify',
        help='Simplifies a regular expression',
        default=False,
        action='store_true'
    )
    argp.add_argument(
        '-d', '--delimiter',
        help='Delimiter - default is \\n',
        default='\n'
    )
    argp.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose mode',
        default=False
    )
    argp.add_argument(
        'regex',
        metavar='REGEX',
        help='REGEX string'
    )
    return vars(argp.parse_args())


def __main__():
    from sys import exit, stderr
    args = argparser()
    if args['verbose']:
        args['output'].write(
            '%r%s' % (parse(args['regex']), args['delimiter']))
    if args['count']:
        args['output'].write(
            '%d%s' % (count(args['regex'], limit=args['limit']), args['delimiter']))
        exit(0)
    if args['random']:
        args['output'].write(
            '%s%s' % (getone(args['regex'], limit=args['limit']), args['delimiter']))
        exit(0)
    if args['simplify']:
        args['output'].write(
            '%s%s' % (simplify(args['regex']), args['delimiter']))
        exit(0)
    try:
        g = generate(args['regex'], args['limit'])
    except Exception as e:
        stderr.write('[!] Error: %s\n' % e)
        exit(1)
    if args['max_number'] == 0:
        return
    separator = ''
    for s in g:
        args['output'].write(separator)
        args['output'].write(s)
        separator = args['delimiter']
        args['max_number'] -= 1
        if args['max_number'] == 0:
            break
    if separator == '\n':
        args['output'].write('\n')


if __name__ == '__main__':
    __main__()
