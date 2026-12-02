"""The Haeresiarch: a room where adapters train under gravity.

The universal part of the room. It calls no model and trains nothing: it checks
declarations, writes exact commands, reads lives, draws and marks exams, computes
standing and keeps a hash-chained passport. A simulation joins by writing one
binding, haeresiarch/worlds/<name>.py (see README.md and worlds/toy.py).
"""

VERSION = "0.1.0"
FORMAT = 1  # the "haeresiarch" number an attempt file must carry

# (rank name, gravity in days of one unbroken life)
LADDER = (("bulma", 1), ("trunks", 10), ("goku", 100), ("vegeta", 1000))

# the class every trunk belongs to, declared before its first call
CLASSES = ("training", "development", "sealed")
