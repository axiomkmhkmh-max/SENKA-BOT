"""Test helper: lets the suite run where aiogram, motor and pymongo are not installed (e.g. a bare CI box).
Import it FIRST in a test file. Only packages that really cannot be imported are replaced by permissive dummies;
when the real packages exist nothing is touched."""
import importlib
import importlib.abc
import importlib.machinery
import sys
import types

_ROOTS = ("aiogram", "motor", "pymongo")


class _Dummy:
    """Accepts any call, attribute, subclassing, decoration, await or iteration."""
    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k):
        if len(a) == 1 and callable(a[0]) and not k:
            return a[0]          # used as a bare decorator
        return _Dummy()
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return _Dummy()
    def __await__(self):
        return iter(())
    def __iter__(self): return iter(())
    def __or__(self, o): return self
    def __ror__(self, o): return self
    def __invert__(self): return self
    def __and__(self, o): return self
    def __eq__(self, o): return False
    def __hash__(self): return 0
    def __bool__(self): return True
    def __mro_entries__(self, bases): return (object,)


_CACHE = {}


class _Mod(types.ModuleType):
    __path__ = []
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        if n not in _CACHE:
            _CACHE[n] = self._make(n)
        return _CACHE[n]

    def _make(self, n):
        if n == "DuplicateKeyError":
            return type("DuplicateKeyError", (Exception,), {})
        if n == "ReturnDocument":
            return types.SimpleNamespace(AFTER=1, BEFORE=0)
        if n == "TelegramBadRequest" or n.endswith("Error") or n.endswith("Exception"):
            return type(n, (Exception,), {})
        return _Dummy()


class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in _ROOTS:
            return importlib.machinery.ModuleSpec(name, self, is_package=True)
    def create_module(self, spec):
        return _Mod(spec.name)
    def exec_module(self, module):
        pass


def _missing(root):
    """True when the real package is not installed (a fake another test left in sys.modules does not count)."""
    return importlib.machinery.PathFinder.find_spec(root) is None


if any(_missing(r) for r in _ROOTS) and not any(isinstance(f, _Finder) for f in sys.meta_path):
    sys.meta_path.append(_Finder())
