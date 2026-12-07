# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Entry point: one Cupcake at a time, then run."""

import ctypes

from cupcake.cat import Cat
from cupcake.config import IS_WIN


_MUTEX = None


def single_instance():
    """Only one Cupcake at a time. The installer also uses this mutex to see if she's running."""
    global _MUTEX
    if not IS_WIN:
        return True
    _MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "CupcakeSingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183   # ERROR_ALREADY_EXISTS


def main():
    if not single_instance():
        return
    app = Cat()
    app.root.mainloop()
