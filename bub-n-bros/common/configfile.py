"""Where the options chosen in the web page are saved.

The web launcher (http2/httppages.py) writes them in ~/.bubnbros; before
2.4.0 they were in http2/config.txt, which is still read when there is no
~/.bubnbros yet.  The meta-server client reads its address from there.
"""

import os


def path(sourcedir):
    """The configuration file of the game installed in 'sourcedir'."""
    home = os.path.join(os.path.expanduser('~'), '.bubnbros')
    old = os.path.join(sourcedir, 'http2', 'config.txt')
    if not os.path.exists(home) and os.path.exists(old):
        return old
    return home
