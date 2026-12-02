"""Bindings: the only place that knows a simulation.

load(name) imports haeresiarch.worlds.<name> and checks it against the contract
in README.md ("What a binding provides"). It raises WorldError, in plain words,
naming whatever is missing. worlds/toy.py is a complete binding to copy.
"""

import importlib
import inspect
import math

from haeresiarch.exam import FORMS

CALLABLES = ("owns", "trunk_command", "fork_command", "control_command", "read_life", "facts")
REQUIRED = ("NAME", "HELD_SEEDS", "HELD_NOTES", "QUESTIONS", "EXAM_BOOKS", "MEASURES") + CALLABLES
BOOKS = ("closed", "open")
DIRECTIONS = ("lower", "higher", None)
ARMED = ("trunk_command", "fork_command", "control_command")     # these take arm= ("base" or "resident")


class WorldError(ValueError):
    pass


def problems_of(module, name=None):
    """What a module lacks of the contract, as plain sentences (empty when sound)."""
    out = [f"the binding lacks {a}" for a in REQUIRED if not hasattr(module, a)]
    out += [f"the binding's {a} is not callable" for a in CALLABLES
            if hasattr(module, a) and not callable(getattr(module, a))]
    for a in ARMED:
        fn = getattr(module, a, None)
        if callable(fn) and "arm" not in inspect.signature(fn).parameters:
            out.append(f"the binding's {a} takes no arm (the plan asks it for both arms of every scouted fork)")
    if callable(getattr(module, "control_command", None)) and "prologue" not in inspect.signature(
            module.control_command).parameters:
        out.append("the binding's control_command takes no prologue (the folder the first morning is pinned in)")
    if name is not None and getattr(module, "NAME", name) != name:
        out.append(f"the binding's NAME is {module.NAME!r}, not {name!r}")
    for kind, q in (getattr(module, "QUESTIONS", None) or {}).items():
        if not (isinstance(q, dict) and isinstance(q.get("question"), str) and q.get("form") in FORMS):
            out.append(f"QUESTIONS[{kind!r}] needs a 'question' text and a 'form' of {', '.join(FORMS)}")
    books = getattr(module, "EXAM_BOOKS", ())
    if hasattr(module, "EXAM_BOOKS") and not (isinstance(books, tuple) and books and all(b in BOOKS for b in books)
                                              and len(set(books)) == len(books)):
        out.append(f"EXAM_BOOKS must be a tuple out of {BOOKS}: the books the binding can ask")
    for m, spec in (getattr(module, "MEASURES", None) or {}).items():
        if not (isinstance(spec, dict) and spec.get("better") in DIRECTIONS and "better" in spec
                and isinstance(spec.get("what"), str)):
            out.append(f"MEASURES[{m!r}] needs 'better' (lower, higher or None) and a 'what' line")
        elif str(m).startswith("exam_"):
            out.append(f"MEASURES[{m!r}]: the names that begin 'exam_' are the room's own (the exam's marks)")
        elif "best" in spec and not (isinstance(spec["best"], (int, float)) and not isinstance(spec["best"], bool)
                                     and math.isfinite(spec["best"])):
            out.append(f"MEASURES[{m!r}]: a 'best' is a finite number")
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
