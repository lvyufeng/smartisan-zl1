import unittest

from qa.framework import art_outcomes


class Outcomes(unittest.TestCase):
    def test_interleaved_and_repeated(self):
        warning = 'E art : Failed to find oatdata symbol at expected address'
        progress = 'V AndroidRuntime: --- registering native functions'
        rows = [(1, progress), (1, warning), (2, warning), (3, progress),
                (2, progress), (2, 'F libc : Fatal signal 11'),
                (4, warning), (4, warning), (4, progress)]
        log = '\n'.join(f'12-17 20:37:42.649 {pid} {pid} {msg}' for pid, msg in rows)
        self.assertEqual(art_outcomes(log), [1, 1, 2])

    def test_empty(self):
        self.assertEqual(art_outcomes(''), [0, 0, 0])
