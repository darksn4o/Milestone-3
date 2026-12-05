# Fly-in Project Audit and Correction Guide

This document summarizes the issues found during the PDF-based review. The project source code was not changed.

## Verification summary

- The requirements were checked against `flyin.pdf`, especially sections:
  - III: General instructions
  - V: Constraints
  - VI: Map format
  - VII.1-VII.6: Mandatory behavior
  - VIII: README requirements
- The unit tests were run directly with:
  - `python3 -m unittest discover -s tests -v`
- Result: **2 tests passed**.
- The tests are currently too weak to prove correctness.
- Static tools were tested directly.
- `make test` currently fails because the Makefile uses spaces instead of tabs.
- A blocked-zone simulation was tested and incorrectly allowed entry into the blocked zone.

---

## Blocking problems

### 1. The parser does not match the PDF map syntax

PDF requirement:

```text
nb_drones: <positive_integer>
start_hub: <name> <x> <y> [metadata]
end_hub: <name> <x> <y> [metadata]
hub: <name> <x> <y> [metadata]
connection: <name1>-<name2> [metadata]
```

Current implementation:

- Recognizes `zone:` instead of `hub:`.
- Does not parse coordinates on `start_hub:` or `end_hub:` declarations.
- Does not accept or validate the full intended subject format.

Fix:

- Support `hub:` declarations.
- Support start/end declarations with names, coordinates, and optional metadata.
- Keep `zone:` support only if explicitly desired as backward compatibility, otherwise remove it.
- Create exactly one start and one end zone.
- Store all coordinates in each zone model.

Relevant file:

- `helper/parse.py`

### 2. Blocked zones are not inaccessible

PDF rule:

- A blocked zone must never be entered or crossed.
- Any route using a blocked zone is invalid.

Verification result:

A route from `S` to `G` through a blocked zone named `X` was accepted and produced:

```text
D1-X
D1-G
```

Fix:

- Exclude blocked zones from the graph completely.
- Do not allow a drone to select a blocked zone as a destination.
- Return a clear "no valid route" error if no route exists.

Relevant files:

- `helper/graph.py`
- `helper/simulator.py`

### 3. Connection capacity is parsed but ignored

PDF rule:

- `max_link_capacity` limits how many drones may traverse one connection simultaneously.
- The implementation must simulate connections turn by turn.

Current code:

- Parses `max_link_capacity`.
- Stores it in `Connection`.
- Never uses it while scheduling movement.

Fix:

- Store the number of drones currently on each connection.
- Before starting a crossing, check whether the connection is below its capacity.
- Reserve connection capacity for the whole transit.
- Free it exactly when the restricted drone arrives.
- Apply this rule for all connection movements, not only restricted zones.

Relevant files:

- `helper/models.py`
- `helper/simulator.py`

### 4. Restricted-zone movement is incorrectly implemented

PDF rule:

- Moving to a restricted destination costs two turns.
- The drone occupies the connection during the first turn.
- It must reach the destination on the next turn and cannot wait in transit.
- The origin zone's capacity is freed when the drone starts moving.
- A second drone may start on the connection only when connection capacity allows it.

Current problems:

- The origin zone is decremented when restricted travel starts and again when it arrives.
- Destination capacity is not checked before arrival.
- The connection name and capacity are not tracked as an actual graph connection.
- Multiple drones can incorrectly use the same restricted connection.

Fix:

- Model each restricted crossing as explicit transit state.
- At departure:
  - Remove one drone from the origin.
  - Occupy one slot on the connection.
  - Move no drone into the destination yet.
- At arrival:
  - Verify the destination can accept the drone.
  - Free the connection slot.
  - Add the drone to the destination exactly once.
- Do not decrement origin occupancy again at arrival.

Relevant file:

- `helper/simulator.py`

---

## High-priority problems

### 5. The routing algorithm is too simple

PDF requirements:

- Distribute drones across multiple paths.
- Schedule them to maximize throughput.
- Handle waiting and deadlocks.
- Consider zone costs, capacities, graph topology, and connection limits.
- Stay within 25% of the optimum on every shipped benchmark map.

Current implementation:

- Calculates one shortest path per drone.
- Uses the same path for every drone.
- Does not select alternative routes dynamically.
- Does not implement a turn-efficient scheduling strategy.
- Does not verify the final turn count against benchmarks.

Fix:

- Implement route candidates or a time-expanded routing approach.
- Distribute drones among valid routes.
- Evaluate capacity and conflicts before a move is committed.
- Decide the entire set of movements from the state at the start of each turn.
- Use waiting deliberately when moving would cause congestion.
- Test against the PDF benchmark targets.

Relevant files:

- `helper/graph.py`
- `helper/simulator.py`

### 6. Disconnected maps are not handled gracefully

PDF requirement:

- A disconnected graph is valid map syntax but unsolvable.
- The program must detect it and report it clearly.
- It must not run indefinitely or crash unpredictably.

Current implementation:

- `shortest_path()` raises `ValueError` for no route.
- `fly_in.py` does not catch that error and present a clear user message.

Fix:

- Detect missing routes during parsing/simulation setup.
- Raise a dedicated meaningful error or report:

```text
No valid route from <start> to <end>
```

- Catch it in `main()` and terminate cleanly.

Relevant files:

- `fly_in.py`
- `helper/graph.py`
- `helper/simulator.py`

### 7. The Makefile is broken

Observed result:

```text
Makefile:6: *** missing separator
```

Cause:

- Recipe lines use spaces instead of tabs.

Fix:

- Replace leading spaces in every Makefile recipe with a tab.
- Keep all required rules:
  - `install`
  - `run`
  - `debug`
  - `clean`
  - `lint`
  - `lint-strict` optional
  - `test`
- Add a newline at the end of the file.

Then verify:

```bash
make test
make run
make lint
make clean
```

Relevant file:

- `Makefile`

---

## Parser requirements still to implement

Check every item below in `helper/parse.py`:

- The first line must define a positive drone count.
- Exactly one `start_hub` is required.
- Exactly one `end_hub` is required.
- Zone names must be unique.
- Zone names cannot contain dashes or spaces.
- Zone coordinates must be valid integers.
- Connections may only reference previously declared zones.
- Connection names cannot contain dashes in a zone name.
- Duplicate connections are rejected, including `a-b` and `b-a`.
- `zone=normal|blocked|restricted|priority` is valid.
- Invalid zone types raise a clear parsing error.
- `max_drones` must be a positive integer.
- `max_link_capacity` must be a positive integer.
- Unknown metadata must follow the syntax documented by the subject.
- Any malformed bracket block must produce a clear parsing error.
- Every parsing error must include line number and cause.
- Capacity on start/end zones is ignored and must not cause an error.
- Comments beginning with `#` are ignored.
- Blank lines are allowed.
- A syntactically valid but unsolvable map must not be treated as a parser error.

---

## Medium-priority problems

### 8. The README is incomplete

PDF requirements:

- First line must be italicized and contain the 42 curriculum login(s).
- Include a `Description` section.
- Include an `Instructions` section.
- Include a `Resources` section.
- Describe how AI was used, including project parts and tasks.
- Describe algorithm choices and implementation strategy.
- Document visual representation features.
- Include example input and expected output.
- Write in English.

Current README problems:

- It has only placeholder-style headings.
- It omits detailed algorithm documentation.
- It does not explain dependencies or full setup.
- It has no example input and output.
- It does not document visual feedback.

Relevant file:

- `README.md`

### 9. Visual representation is missing

PDF requirement:

- Add colored terminal output or a graphical interface.
- This is mandatory as described in VII.1.

Current implementation:

- Prints only plain text simulation lines.

Choose one valid implementation:

- Colored terminal text showing drone positions and zone states.
- A graphical interface.
- Both, for enhanced functionality.

Relevant file:

- `fly_in.py` or a new output module

### 10. Test coverage is insufficient

Current tests only verify:

- A result is non-empty.
- Every output line contains `D`.

They do not verify correctness.

Add tests for:

- Parsing valid basic maps.
- Parsing valid complex maps.
- Invalid drone count.
- Missing start hub.
- Missing end hub.
- Duplicate zone names.
- Dashes or spaces in zone names.
- Undefined connection zones.
- Self connections.
- Duplicate connections.
- Invalid zone types.
- Zero or negative capacities.
- Malformed metadata.
- Blocked zones.
- Normal movement cost.
- Restricted movement cost.
- Priority routing preference.
- Start/end unlimited capacity exceptions.
- Zone capacity.
- Connection capacity.
- Simultaneous movement.
- Deadlock handling.
- Disconnected graphs.
- Exact output format.
- Benchmark turn counts where map files are available.

Relevant file:

- `tests/test_fly_in.py`

### 11. Flake8 fails

Direct verification found project issues including:

- Unused imports.
- Improper import ordering.
- Missing blank lines.
- Trailing whitespace.
- Whitespace around annotations.
- Long lines.
- Missing newline at the end of `models.py`.

In addition, checking `.` included the virtual environment. The virtual environment should be excluded or the lint command should run only on project Python files.

Fix:

- Remove unused imports.
- Follow PEP 8 and the project's 79-character lint style.
- Add or improve package structure.
- Use a `.gitignore` or lint configuration that excludes `.venv` and caches.
- Run the exact PDF/Makefile lint command again.

Relevant files:

- `helper/parse.py`
- `helper/graph.py`
- `helper/models.py`
- `helper/simulator.py`

### 12. Mypy is not passing

The direct project check reported:

```text
Source file found twice under different module names: "models" and "helper.models"
```

Because this stopped further checking, the remaining mypy results are not known.

Fix:

- Add a package initializer such as `helper/__init__.py` if appropriate.
- Keep imports consistent as package imports.
- Add a complete return type to every function.
- Add useful variable annotations.
- Avoid broad `dict[str, Any]` values where concrete structures can be used.
- Re-run the mandatory mypy command.

---

## Lower-priority problems

### 13. No command-line map selection

Current `fly_in.py` always loads:

```text
maps/complex.map
```

Fix:

- Accept an optional map path argument.
- Keep `maps/complex.map` as the default for convenience.
- Example:

```bash
python3 fly_in.py maps/basic.map
```

Relevant file:

- `fly_in.py`

### 14. Missing `.gitignore`

Add a `.gitignore` that excludes:

```text
__pycache__/
*.py[cod]
.mypy_cache/
.pytest_cache/
.venv/
venv/
*.log
```

The repository should not contain generated Python cache or virtual environment files.

### 15. Main entry point lacks graceful error handling

Fix:

- Catch `FileNotFoundError`.
- Catch parsing `ValueError` exceptions.
- Catch route/disconnected-map errors.
- Catch simulation deadlock/runtime errors.
- Print a clear error and exit without a traceback during normal invalid-input cases.

Relevant file:

- `fly_in.py`

### 16. Pylance reports unused imports

Pylance diagnostics reported unused imports in:

- `helper/parse.py`
- `helper/graph.py`
- `helper/simulator.py`

Fix:

- Remove imports that are not referenced.

### 17. Basic object-oriented design may be too weak

The project has dataclasses, but much of the parsing and simulation behavior remains dictionary-oriented.

Consider adding classes for:

- `Map`.
- `Drone`.
- `Graph`.
- `Simulation`.
- `RouteScheduler`.
- `Parser`.
- `TurnOutput`.

This may help satisfy the PDF requirement that the project be completely object-oriented.

---

## Recommended correction order

1. Rewrite or expand `helper/parse.py` for the PDF syntax.
2. Add blocked-zone filtering to `helper/graph.py`.
3. Replace the fragile occupancy/transit logic in `helper/simulator.py`.
4. Add connection capacity tracking.
5. Add a real route-scheduling strategy for multiple paths.
6. Implement graceful disconnected-map and invalid-input errors.
7. Fix the Makefile indentation and lint commands.
8. Add extensive unit tests.
9. Rewrite the README to meet every PDF requirement.
10. Add a visual representation.
11. Remove flake8, mypy, and Pylance issues.
12. Verify benchmark turn counts on every available map.

---

## Suggested verification checklist

After corrections, confirm every item:

- [ ] `make test` succeeds.
- [ ] `make run` succeeds.
- [ ] `make lint` succeeds.
- [ ] `python3 -m mypy . --strict` succeeds if strict lint is retained.
- [ ] No virtual environment or cache files are linted or submitted.
- [ ] Valid PDF-format maps parse correctly.
- [ ] Invalid maps fail with line-numbered, clear errors.
- [ ] Blocked zones are never entered or crossed.
- [ ] Restricted zones cost exactly two turns.
- [ ] Zone occupancy is never exceeded.
- [ ] Connection capacity is never exceeded.
- [ ] Disconnected graphs are reported clearly.
- [ ] No deadlocks occur on valid maps.
- [ ] All movements are decided using the start-of-turn state.
- [ ] Drone movements use the exact required output format.
- [ ] Multiple drones are distributed efficiently across routes.
- [ ] All benchmark map turn counts stay within 25% of the optimum.
- [ ] README contains every required section and correct first line.
- [ ] There is at least one visual representation feature.
- [ ] Test coverage includes parser, simulator, capacity, conflict, and error cases.
