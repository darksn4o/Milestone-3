*This project has been created as part of the 42 curriculum by <login>.*

# Codexion

## Description

Codexion is a small simulation of a team of coders written with POSIX threads.
Each coder is a thread. To work, a coder needs **two** shared USB dongles at the
same time. The loop is always the same:

1. wait for the two dongles,
2. compile while holding them,
3. give the dongles back,
4. debug,
5. refactor, then start again.

A separate thread, the **monitor**, watches the coders. It stops the simulation
when one coder burns out, or when every coder has reached the required number of
compiles.

Every state change is printed on one line, in this exact format:

```
<timestamp_in_ms> <coder_id> has taken a dongle
<timestamp_in_ms> <coder_id> is compiling
<timestamp_in_ms> <coder_id> is debugging
<timestamp_in_ms> <coder_id> is refactoring
<timestamp_in_ms> <coder_id> burned out
```

The timestamp is the number of milliseconds elapsed since the start of the
simulation. No other kind of line is printed, so the output is easy to read and
to check.

## Instructions

### Requirements

- a C compiler (`cc`) with POSIX threads (`-pthread`),
- a POSIX system (Linux or macOS), because the code uses `pthread.h` and
  `gettimeofday()`.

### Compilation and installation

Get the sources, then build the program from the project directory:

```
git clone <repository-url>
cd Codexion
make
```

The `Makefile` compiles every `.c` file with `-Wall -Wextra -Werror -pthread`
and links them into the `codexion` binary.

Other useful commands:

- `make clean` removes the object files,
- `make fclean` also removes the binary,
- `make re` rebuilds everything from scratch.

### Execution

The program takes eight arguments:

```
./codexion <coders> <burnout> <compile> <debug> <refactor> <compiles> <cooldown> <fifo|edf>
```

A complete example:

```
./codexion 4 1000 200 200 200 3 100 fifo
```

| Argument | Example | Meaning |
| --- | --- | --- |
| `coders` | `4` | Number of coder threads. Also the number of dongles. Must be positive. |
| `burnout` | `1000` | Deadline in ms: a coder burns out if it has not started a new compile within this time since its last compile start (or since simulation start for the first compile). |
| `compile` | `200` | Duration in ms of one compilation. |
| `debug` | `200` | Duration in ms of one debugging step. |
| `refactor` | `200` | Duration in ms of one refactoring step. |
| `compiles` | `3` | Number of compiles each coder must finish. When all coders reach it, the simulation ends. |
| `cooldown` | `100` | Time in ms a dongle must rest after being released, before anyone can take it again. |
| `fifo` / `edf` | `fifo` | Scheduling policy. `fifo` serves waiting coders in arrival order. `edf` serves the coder with the earliest deadline first. |

The scheduler must be written exactly in lowercase: `fifo` or `edf`.
Any other spelling (for example `FIFO` or `EDF`) is rejected.

### Example output

```
0 1 has taken a dongle
0 1 has taken a dongle
0 1 is compiling
...
```

The coder takes two dongles, so two `has taken a dongle` lines appear before
`is compiling`. Each line reports one dongle taken by one coder; the dongles are
given back before `is debugging` is printed.

## Blocking cases handled

### Deadlock prevention and Coffman's conditions

A deadlock needs four conditions at the same time:

1. **Mutual exclusion** - a dongle belongs to one coder only. This condition is
   required by the subject, so we keep it.
2. **Hold and wait** - a coder must not keep one dongle while waiting forever
   for the second one. Requests follow a fixed neighbour order, and a coder that
   cannot continue gives back what it already holds before it waits again.
   Waiting also uses a timed wait, so no thread can block forever.
3. **No preemption** - nobody steals a dongle from its owner. Owners release
   their dongles when they finish a cycle, and the monitor wakes every waiter
   when the simulation ends.
4. **Circular wait** - the fixed neighbour order prevents a cycle: one dongle
   is always taken second, so coders never build a chain of "I hold yours, you
   hold mine". With a single coder, the only dongle serves as both hands.

Because conditions 2 and 4 are broken, a deadlock cannot happen.

### Starvation prevention

`fifo` serves coders in the order of their requests, so a coder cannot be
overtaken forever. `edf` gives the dongles to the coder whose deadline is the
closest, so a coder that has been waiting a long time moves up the queue instead
of being forgotten. When a dongle is released, all sleepers are woken and they
re-check their turn; none of them can stay asleep by mistake.

### Cooldown handling

When a dongle is released, its cooldown is set to the current time plus the
`cooldown` argument. A request succeeds only if the dongle has no owner **and**
the cooldown is over. Waiters are woken when a dongle is released and re-check
the condition before taking it, so a dongle is never used during its rest time.

### Precise burnout detection

The monitor checks every millisecond. The deadline of a coder is
`last compile start + time_to_burnout`; for the very first compile it is
`simulation start + time_to_burnout`. This deadline is about **starting the next
compile**, so it also expires while a coder is waiting for dongles, debugging or
refactoring. When the deadline is reached, the monitor sets the state to
`BURNED_OUT`, prints `burned out` and ends the simulation. Coders that have
already reached `compiles_required` are no longer checked. The same deadline is
used by `edf` to order the waiting queue.

### Log serialization

All lines are printed while holding the log mutex. A whole line is written by
one thread at a time, so lines from two coders or from the monitor can never be
mixed together.

## Threads synchronization mechanisms

### `pthread_mutex_t`

- One **log mutex** protects the output. It guarantees one complete line per
  state change.
- One **state mutex** protects the coders' state, compile count and last compile
  start. These fields are read and written only through small getters and
  setters, so the monitor never reads a half-updated value.
- One **end mutex** protects the simulation-end flag and the burned-out coder
  id. All threads use the same function to read or set the end flag.
- One mutex **per dongle** protects its owner and its cooldown time. Two coders
  asking for the same dongle are therefore serialized: only one of them can set
  the owner.

### `pthread_cond_t`

Each dongle has its own condition variable. A coder that cannot get a dongle
sleeps on it instead of spinning in a busy loop. The release and the shutdown
path broadcast on that condition variable, which wakes every waiter. Each
waiter then re-checks the end flag, the owner and the cooldown. A condition is
always checked in a loop, never once, because a wake-up is not a promise that
the resource is free.

### Custom event and heap implementation

The waiting queue is a custom binary min-heap. Each waiting coder is stored with
a priority key:

- in `fifo` mode the key is the request time, so the oldest request wins;
- in `edf` mode the key is the deadline (last compile start + burnout time), so
  the coder closest to burnout wins.

Pushing and popping keep the heap ordered; taking from the head gives the next
coder to serve. The condition variable of a dongle acts as the event channel:
it carries the "something changed, check again" signal between a release and
the waiters. The heap handles *who* is next, the condition variable handles
*when* the coders wake up.

### How the parts work together

- Coders talk to the dongles through `request_dongle()` and
  `release_dongle()`; they never touch another dongle's fields directly.
- The monitor reads coder state through locked getters and talks to the coders
  through the end flag: `end_simulation()` sets the flag and broadcasts on every
  dongle, so a sleeping coder leaves its `cond_wait()` and stops.
- `start_coders()` creates the coder threads and the monitor, joins them all,
  and only then returns.

Examples of races that are prevented:

- two coders see a free dongle at the same time: the dongle mutex lets only one
  of them become the owner;
- the monitor reads a state while a coder changes it: both go through the state
  mutex, so the value read is always complete;
- the simulation ends while a coder is sleeping: the flag is protected by the
  end mutex and the broadcast wakes the sleeper;
- the monitor and a coder print at the same time: the log mutex keeps the lines
  whole.

There are **no global variables** and no signal handler. All shared data lives
in the `t_sim` structure, which is passed to the threads when they are created.
This makes the communication explicit and keeps the threads synchronized.

### Cleanup

`main()` calls `cleanup_simulation()` once after the threads have been joined,
and also if the threads could not be started. That function destroys the mutexes
and condition variables and frees the dongles, the coders and the heap, so the
program ends without leaking memory.

## Resources

Classic references used for the project:

- [POSIX Threads Programming - LLNL](https://hpc-tutorials.llnl.gov/posix/)
- [pthread_mutex_init / pthread_cond_wait man pages](https://man7.org/linux/man-pages/man3/pthread_mutex_init.3.html)
- Allen B. Downey, *The Little Book of Semaphores* (free book on synchronization)
- Abraham Silberschatz, Peter Galvin, Greg Gagne, *Operating System Concepts*
  (deadlocks and CPU scheduling chapters)
- [Earliest Deadline First scheduling](https://en.wikipedia.org/wiki/Earliest_deadline_first_scheduling)

## How AI was used

AI tools were used as a support, not as the author of the project:

- to review the code against the subject and point out rule violations, such as
  global variables, extra output lines and missing Makefile targets;
- to explain concurrency concepts (deadlock, Coffman's conditions, starvation,
  condition variables, heap-based scheduling);
- to help draft and structure this documentation in English.

Every AI-generated suggestion was read, checked and edited by the author. The
author made all final decisions and is responsible for the submitted code and
text.
