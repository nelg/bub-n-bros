"""Tests for common/py2sort.py."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, os.path.join(ROOT, 'common'))

from py2sort import py2key


class Thing:
    pass


class TestPy2Key(unittest.TestCase):

    def test_ties_do_not_depend_on_memory_addresses(self):
        # whichever object has the lower address, the list order is kept
        a, b = Thing(), Thing()
        for lst in ([(5, a), (5, b)], [(5, b), (5, a)]):
            self.assertEqual(sorted(lst, key=py2key), lst)

    def test_mixed_types(self):
        a = Thing()
        lst = [(5, a), (5, None), (3, a), (5, 'x'), (5, 2)]
        self.assertEqual(sorted(lst, key=py2key),
                         [(3, a), (5, None), (5, 2), (5, a), (5, 'x')])


if __name__ == '__main__':
    unittest.main()
