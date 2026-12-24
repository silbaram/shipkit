"""Deterministic draws keyed by ship seed and face address."""
import hashlib
import random as R

_current = None


def bind(generator):
    """Route the original add-on's draws through the currently selected stream."""
    generator.random = lambda: _current.random()
    generator.uniform = lambda a, b: _current.uniform(a, b)
    generator.randint = lambda a, b: _current.randint(a, b)
    generator.randrange = lambda *args: _current.randrange(*args)


def stream(seed, key):
    return R.Random(int(hashlib.sha256(f'{seed}|{key}'.encode()).hexdigest()[:16], 16))


def use(seed, key):
    global _current
    _current = stream(seed, key)
    return _current
