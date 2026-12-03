"""jc2mouse.

Compatibility note: dbus-next 0.2.3 imports ``typing.no_type_check_decorator``,
which was removed in Python 3.13. Install a drop-in replacement before any
``dbus_next`` import happens so the package works on modern Python.
"""

import sys
import typing

if sys.version_info >= (3, 13) and not hasattr(typing, "no_type_check_decorator"):
    from functools import wraps

    def _no_type_check_decorator(decorator):
        @wraps(decorator)
        def wrapped_decorator(*args, **kwargs):
            return typing.no_type_check(decorator(*args, **kwargs))

        return wrapped_decorator

    typing.no_type_check_decorator = _no_type_check_decorator
