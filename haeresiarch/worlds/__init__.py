"""Bindings: the only place that knows a simulation.

load(name) imports haeresiarch.worlds.<name> and checks it against the contract
in README.md ("What a binding provides"). It raises WorldError, in plain words,
naming whatever is missing. worlds/toy.py is a complete binding to copy.
"""

import importlib

from haeresiarch.exam import FORMS

CALLABLES = ("owns", "trunk_command", "fork_command", "control_command", "read_life", "facts")
REQUIRED = ("NAME", "HELD_SEEDS", "HELD_NOTES", "QUESTIONS", "MEASURES") + CALLABLES
DIRECTIONS = ("lower", "higher", None)


class WorldError(ValueError):
    pass


def problems_of(module, name=None):
    """What a module lacks of the contract, as plain sentences (empty when sound)."""
    out = [f"the binding lacks {a}" for a in REQUIRED if not hasattr(module, a)]
    out += [f"the binding's {a} is not callable" for a in CALLABLES
            if hasattr(module, a) and not callable(getattr(module, a))]
    if name is not None and getattr(module, "NAME", name) != name:
        out.append(f"the binding's NAME is {module.NAME!r}, not {name!r}")
    for kind, q in (getattr(module, "QUESTIONS", None) or {}).items():
        if not (isinstance(q, dict) and isinstance(q.get("question"), str) and q.get("form") in FORMS):
            out.append(f"QUESTIONS[{kind!r}] needs a 'question' text and a 'form' of {', '.join(FORMS)}")
    for m, spec in (getattr(module, "MEASURES", None) or {}).items():
        if not (isinstance(spec, dict) and spec.get("better") in DIRECTIONS and "better" in spec
                and isinstance(spec.get("what"), str)):
            out.append(f"MEASURES[{m!r}] needs 'better' (lower, higher or None) and a 'what' line")
    return out


def load(name):
    if not isinstance(name, str) or not name.replace("_", "").isalnum():
        raise WorldError(f"{name!r} is not a binding name")
    full = f"haeresiarch.worlds.{name}"
    try:
        module = importlib.import_module(full)
    except ModuleNotFoundError as e:
        if e.name == full:
            raise WorldError(f"there is no binding named {name!r} (haeresiarch/worlds/{name}.py)") from None
        raise
    problems = problems_of(module, name)
    if problems:
        raise WorldError(f"binding {name!r} does not meet the contract: " + "; ".join(problems))
    return module
