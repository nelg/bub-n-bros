"""The single-file server (packing/pyinstaller/server_main.py) must list
every standard module that the game's modules import: PyInstaller cannot
see those imports, and a module it leaves out stops the packaged server."""

import ast, glob, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# modules that run in the packaged server and its web launcher
SOURCES = ('common/*.py', 'bubbob/*.py', 'bubbob/ext*/*.py',
           'bubbob/levels/*.py', 'http2/*.py', 'metaserver/*.py',
           'display/modes.py', 'display/dpy_native.py',
           'display/snd_native.py', 'display/snd_off.py')
NOT_NEEDED = {
    'profile',      # only for a developer's option of bb.py
}


def imports(filename):
    with open(filename, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            result.add(node.module)
    return result


class PackagedImportsTest(unittest.TestCase):

    def test_all_listed(self):
        listed = imports(os.path.join(ROOT, 'packing', 'pyinstaller',
                                      'server_main.py'))
        missing = {}
        for pattern in SOURCES:
            for filename in glob.glob(os.path.join(ROOT, pattern)):
                for name in imports(filename) - listed - NOT_NEEDED:
                    if name.split('.')[0] in sys.stdlib_module_names:
                        missing.setdefault(name, []).append(
                            os.path.relpath(filename, ROOT))
        self.assertEqual(missing, {})


if __name__ == '__main__':
    unittest.main()
