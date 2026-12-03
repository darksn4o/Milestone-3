_This project has been created as part of the 42 curriculum by gnogueir_

# Description

Fly-in is a drone routing simulator written in Python.  A fleet of
drones starts in a single start hub and must reach the end hub in as
few simulation turns as possible, while respecting a strict set of
movement rules:

- zones have a type (`normal`, `blocked`, `restricted`, `priority`)
  that changes movement cost and accessibility;
- every zone limits how many drones may occupy it at once
  (`max_drones`), and every connection limits how many drones may
  cross it at the same time (`max_link_capacity`);
- drones move simultaneously, but all moves of a turn are decided
  from the state at the start of that turn;
- entering a restricted zone costs exactly two turns: the drone
  occupies the connection during the first turn and must land on the
  next one.

The project implements the whole pipeline required by the subject:

1. a **parser** for the map file format described in the PDF;
2. a **graph and pathfinding module** built from scratch (graph
   libraries such as `networkx` or `graphlib` are forbidden);
3. a **simulation engine** that schedules the fleet turn by turn and
   prints the mandated `D<ID>-<zone>` output;
4. a **colored terminal visualization** of drone positions and zone
   states (mandatory visual representation, section VII.1).

The code is object-oriented (`Simulation`, `Zone`, `Connection`,
`SimulationStep`), fully type-annotated, checked by flake8 and
`mypy --strict`, and has no third-party runtime dependency.

# Instructions

## Requirements

- Python **3.10 or later** (no third-party package is needed to run
  the simulator);
- `flake8` and `mypy` for linting (development only);
- `make` (optional, for the convenience targets).

## Setup

```bash
git clone <your-repository-url>
cd fly-in
python3 -m venv .venv          # optional but recommended
source .venv/bin/activate      # Windows: .venv\Scripts\activate
make install                   # or: python3 -m pip install flake8 mypy
```

## Running the simulation

```bash
python3 fly_in.py                      # default map: maps/complex.map
python3 fly_in.py maps/basic.map       # choose a map file
py fly_in.py maps/basic.map            # Windows launcher
make run                               # same as: python3 fly_in.py
```

Options:

| Option        | Effect                                              |
|---------------|-----------------------------------------------------|
| `map`         | optional path to a map file (default `maps/complex.map`) |
| `--plain`     | print only the raw PDF-format simulation lines      |
| `--no-color`  | disable ANSI colors in the visualization            |
| `--help`      | show usage                                          |

The program always prints the raw simulation first, in the exact
format required by section VII.5 (one line per turn, moves separated
by spaces), then the colored visualization.  Use `--plain` when you
need only the raw lines, for example to pipe or grade the output:

```bash
python3 fly_in.py maps/basic.map --plain
```

Errors (missing file, invalid map, disconnected map, simulation
deadlock) are reported on standard error as a single human-readable
line and the process exits with status `1` — never with a traceback.
A successful run exits with status `0`.

## Map file format

```text
nb_drones: <positive_integer>
start_hub: <name> <x> <y> [metadata]
end_hub: <name> <x> <y> [metadata]
hub: <name> <x> <y> [metadata]
connection: <name1>-<name2> [metadata]
```

Metadata is optional and written in brackets, for example
`[zone=restricted color=red max_drones=2]` for zones and
`[max_link_capacity=2]` for connections.  Lines starting with `#` are
comments.  Zone names may not contain dashes or spaces.  See the
subject PDF (section VI) for the complete specification.

## Makefile targets

| Target         | What it does                                      |
|----------------|---------------------------------------------------|
| `make install` | installs the development dependencies (flake8, mypy) |
| `make run`     | runs the simulator on the default map             |
| `make debug`   | runs the simulator under Python's `pdb` debugger  |
| `make clean`   | removes `__pycache__` and `.mypy_cache`           |
| `make lint`    | runs `flake8 .` and the mandatory `mypy` command  |
| `make lint-strict` | runs `flake8 .` and `mypy . --strict`         |
| `make test`    | runs the unit test suite (`unittest`)             |

If `python3` is not on your `PATH` (common on Windows), override the
interpreter: `make run PYTHON=py`.

## Tests and linting

```bash
make test                        # or: python3 -m unittest discover -s tests -v
make lint                        # flake8 + mypy (PDF-mandated flags)
make lint-strict                 # flake8 + mypy --strict
```

# Resources

## References

- Python 3 documentation — https://docs.python.org/3/
- PEP 8, Style Guide for Python Code — https://peps.python.org/pep-0008/
- PEP 257, Docstring Conventions — https://peps.python.org/pep-0257/
- flake8 documentation — https://flake8.pycqa.org/
- mypy documentation — https://mypy-lang.org/
- E. W. Dijkstra, *A note on two problems in connexion with graphs*,
  Numerische Mathematik, 1959 (shortest paths).
- J. Y. Yen, *Finding the k shortest loopless paths in a network*,
  Management Science, 1971 (alternative routes).
- Python `argparse` tutorial —
  https://docs.python.org/3/library/argparse.html

## How AI was used

AI coding assistants were used throughout the project, always with
manual verification against the subject PDF, the linters and the test
suite.  Concretely:

- **Spec analysis and review**: cross-checking the implementation
  against every requirement of `flyin.pdf` (parser constraints,
  movement rules, output format, README contents) and producing the
  issue audit that guided the corrections.
- **Parser and data models** (`helper/parse.py`,
  `helper/models.py`): drafting the map-file parser for the PDF
  syntax and the dataclasses, including the error messages with line
  numbers.
- **Pathfinding and scheduling** (`helper/graph.py`,
  `helper/simulator.py`): designing and reviewing the Dijkstra +
  Yen's k-shortest-paths routing and the start-of-turn conflict
  resolution loop, including capacity and deadlock handling.
- **Visualization** (`helper/visualization.py`): designing the ASCII
  map renderer, the ANSI color palette and the color-support
  detection.
- **Tests and documentation** (`tests/`, this README): writing edge
  case maps and unit tests, and structuring the documentation.

Every AI suggestion was reviewed line by line, run through
`flake8`/`mypy`, and validated by executing the program on the
shipped maps before being kept.

# Algorithm and implementation strategy

## Pipeline

`parse_map()` turns a map file into a typed dictionary
(`nb_drones`, `start_hub`, `end_hub`, `zones`, `connections`);
`build_graph()` converts it into an adjacency map; the
`Simulation` class then advances the fleet one turn at a time until
every drone is delivered.  `simulate()` returns the raw PDF output,
`simulate_detailed()` returns structured `SimulationStep` snapshots
used by the visualization.

## Graph and pathfinding

- Blocked zones are **removed from the graph entirely**, so no route
  can ever enter or cross them.
- Edges are weighted by the cost of entering the neighbour zone:
  `priority` = 99, `normal` = 100, `restricted` = 200.  This makes
  Dijkstra naturally prefer cheap zones, avoid restricted ones when
  an alternative exists, and slightly prefer priority zones when
  costs tie.
- Shortest paths use Dijkstra's algorithm with a binary heap
  (`heapq`): `O((V + E) log V)` per query.

## Distributing drones over several paths

A single path funnels the fleet into a bottleneck, so the simulator
computes up to **k = 5 distinct candidate routes with Yen's
algorithm** (deviation paths around the cheapest solution) and
assigns drones to them **round-robin**.  Different maps therefore get
different traffic patterns instead of one shared column of drones.

## Turn scheduling

Every turn follows the same phases, matching section VII.3 of the
subject:

1. **Land arrivals first.**  Every drone that started a restricted
   crossing on the previous turn lands now: the connection slot is
   freed and the destination gains the drone exactly once.
2. **Propose.**  Each settled drone proposes its next route hop,
   computed from the state at the start of the turn — no proposal
   sees a half-updated world.
3. **Resolve conflicts.**  Proposals that would exceed a zone
   capacity, a connection capacity, or the room reserved for
   next-turn restricted arrivals are cancelled (highest drone id
   first, so low ids keep priority).  Cancelling only frees
   resources, so the loop terminates with a conflict-free move set.
4. **Commit simultaneously.**  All accepted moves are applied at
   once; drones that leave a zone free it for the same turn, which
   lets a single-file column advance one step per turn.

Restricted crossings reserve the connection at departure and must
land on the very next turn; the connection is freed exactly on the
arrival turn, so a waiting drone may start its own crossing the
same turn (section VII.3 example).

## Deadlock handling

If a whole turn produces no movement, every waiting drone re-plans
a fresh cheapest path from its current zone to the end hub (fixed
routes can deadlock, e.g. two drones meeting head-on on a
capacity-1 connection).  If the world still cannot move, the engine
raises `RuntimeError`, which `main()` reports as a clean error
message.  Disconnected maps are detected up front and reported as
`No valid route from <start> to <end>`.

## Complexity and memory

- Pathfinding: `O((V + E) log V)` per Dijkstra query; Yen's
  algorithm runs at most `k · |path|` queries, `k = 5` fixed.
- Per turn: collecting proposals is `O(D)`; conflict resolution is
  `O(D²)` worst case (one proposal cancelled per pass, at most
  `D` passes); committing is `O(D)`.
- Memory: `O(V + E)` for the graph plus `O(D · L)` for the stored
  routes (`D` drones, `L` hops each); the per-turn snapshot holds
  `O(V + D)` entries.

## Performance on shipped maps

The PDF requires staying within 25% of the optimum on the nine
benchmark maps.  On the maps shipped in this repository:

| Map              | Drones | Turns | Reference          |
|------------------|--------|-------|--------------------|
| `maps/basic.map` | 2      | **4** | PDF optimum for the linear 2-drone path: 4 turns |
| `maps/complex.map` | 3    | 7     | no PDF target for this map |

`python3 fly_in.py maps/basic.map --plain` reproduces the four
turns above, so the linear benchmark optimum is met exactly.  The
other PDF benchmark maps are not part of this repository, so their
turn counts could not be re-measured here.

# Visual representation

The mandatory visual representation (section VII.1) is a **colored
terminal view** built on the structured simulation steps, rendered by
`helper/visualization.py`.  It is printed after the raw output and
needs no external dependency — only ANSI escape sequences.

## Map grid

Each zone is drawn at its `x`/`y` coordinates; the x axis grows to
the right and the y axis grows upwards.  Connections are drawn as
ASCII lines between the zone cells, and in-flight drones appear as a
digit **on the connection** they are crossing.

```text
Map legend: S=start E=end N=normal R=restricted P=priority X=blocked
digit = drones in a zone (* = 10+); edge digit = drones in flight

Turn 2
moves: D1-gate-tunnel D2-gate
S0-P1-1--R0-E0
```

Here `S0` is the start hub with no drone left, `P1` the priority
gate holding one drone, the `1` on the line is drone D1 crossing the
`gate-tunnel` connection, and `R0`/`E0` are the restricted tunnel
and the end hub.

## Status panel

Under every grid, a table shows each zone's type, its load
(`occupied/maximum`, `inf` for the unlimited start and end hubs) and
the drones currently standing there, plus two extra lines when
relevant: `in flight:` (drones on connections) and `delivered:`
(drones that already reached the end hub).  The visualization ends
with a summary line:

```text
Zone    Type        Load   Drones
base    start       1/inf  D2
gate    priority    1/1    D1
tunnel  restricted  0/1    -
goal    end         0/inf  -
in flight: D1 on gate-tunnel
...
Simulation complete: 6 turns, 2 drones delivered.
```

## Colors and graceful degradation

- Zone colors follow the zone type: cyan = normal, yellow =
  restricted, green = priority, bright red = blocked, bold blue =
  start, bold magenta = end; in-flight digits are bold yellow.
- When a map specifies `color=<name>` metadata, that color is used
  for the zone instead, so the map author's intent is visible.
- Colors are enabled only when the output is an interactive
  terminal.  They are turned off automatically when output is piped
  or redirected, when `NO_COLOR` is set, or when `TERM=dumb`;
  `FORCE_COLOR` forces them on.  `--no-color` disables them
  explicitly, and `--plain` skips the visualization entirely.

This view makes the simulation state legible at a glance: you can
spot congestion (several digits in one cell), verify capacity limits
against the `Load` column, follow restricted two-turn crossings on
the connection, and confirm delivery progress without decoding the
raw move lines.

# Example input and expected output

## Input

Save the following as `example.map` (or use any map from `maps/`):

```text
nb_drones: 2
start_hub: base 0 0 [color=green]
hub: gate 1 0 [zone=priority]
hub: tunnel 3 0 [zone=restricted color=red]
end_hub: goal 4 0 [color=yellow]
connection: base-gate
connection: gate-tunnel
connection: tunnel-goal
```

## Output

```bash
python3 fly_in.py example.map
```

produces (colors are shown here as plain text because the output was
redirected; in a terminal the visualization is color-coded):

```text
=== Simulation output ===
D1-gate
D1-gate-tunnel D2-gate
D1-tunnel
D1-goal D2-gate-tunnel
D2-tunnel
D2-goal

=== Visual representation ===
Map legend: S=start E=end N=normal R=restricted P=priority X=blocked
digit = drones in a zone (* = 10+); edge digit = drones in flight

Turn 1
moves: D1-gate
S1-P1----R0-E0
Zone    Type        Load   Drones
base    start       1/inf  D2
gate    priority    1/1    D1
tunnel  restricted  0/1    -
goal    end         0/inf  -

Turn 2
moves: D1-gate-tunnel D2-gate
S0-P1-1--R0-E0
Zone    Type        Load   Drones
base    start       0/inf  -
gate    priority    1/1    D2
tunnel  restricted  0/1    -
goal    end         0/inf  -
in flight: D1 on gate-tunnel

Turn 3
moves: D1-tunnel
S0-P1----R1-E0
Zone    Type        Load   Drones
base    start       0/inf  -
gate    priority    1/1    D2
tunnel  restricted  1/1    D1
goal    end         0/inf  -

Turn 4
moves: D1-goal D2-gate-tunnel
S0-P0-1--R0-E1
Zone    Type        Load   Drones
base    start       0/inf  -
gate    priority    0/1    -
tunnel  restricted  0/1    -
goal    end         1/inf  -
in flight: D2 on gate-tunnel
delivered: D1

Turn 5
moves: D2-tunnel
S0-P0----R1-E1
Zone    Type        Load   Drones
base    start       0/inf  -
gate    priority    0/1    -
tunnel  restricted  1/1    D2
goal    end         1/inf  -
delivered: D1

Turn 6
moves: D2-goal
S0-P0----R0-E2
Zone    Type        Load   Drones
base    start       0/inf  -
gate    priority    0/1    -
tunnel  restricted  0/1    -
goal    end         2/inf  -
delivered: D1 D2

Simulation complete: 6 turns, 2 drones delivered.
```

The raw lines between `=== Simulation output ===` and the blank line
are the exact PDF-mandated output; `--plain` prints only those six
lines.
