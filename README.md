# 64-Maze Blitz — Fastest Python Solver

[![64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/renprayoga/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/renprayoga/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

One Python 3.13 program (`main.py`, standard library only, no network)
that solves batches of grid mazes as fast as possible.

Built for the make.fun bounty
[64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142):
for each maze, the fewest 4-directional steps from `S` to `E`, or `-1`
when `E` cannot be reached. Among entries that pass every hidden
test, the least CPU time wins.

## How it runs

The grader runs `main.py` once per test. It reads the batch from
`/input/<id>.in` and writes one answer line per maze to
`/output/<id>.out`. Standard input is closed and standard output is
not read, so the program uses the files. (When `/input` holds no
`.in` file it falls back to stdin/stdout, so you can try it locally
with `python3 main.py < input.in`.)

Input format: first line `T` (1..64), then per maze a line `R C`
(2..120 each) followed by `R` lines of `C` characters (`.` open,
`#` wall, `S` start, `E` exit). A test holds at most 250,000 cells;
each maze has exactly one `S` and one `E` on different cells.

## Method — hybrid bit-parallel BFS with a deque fallback

- **Bit-parallel BFS.** The whole grid is one Python big int (one
  bit per cell, rows laid out with a one-bit guard column so a shift
  left or right can never spill into the neighbouring row). One BFS
  layer is a handful of C-speed big-int ops: the frontier shifted
  left / right / up / down by one cell, masked with the open cells
  and with everything already visited. On open and roomy mazes a
  layer costs the same whatever the frontier size, so a 120x120 open
  maze finishes in ~240 layers instead of visiting ~14,000 cells one
  by one — about 4.5x faster than a flat padded-grid BFS there.
- **Deque fallback for corridors.** Serpentine, spiral and perfect /
  braided mazes defeat a pure bitset search: the frontier stays 1–4
  cells wide while the path runs to thousands of steps, so the
  bitset would pay a whole-grid operation per step. The search
  watches its own frontier: if at layer 160 it is still at most 32
  cells wide — or at layer 600 whatever its width — that maze
  restarts with a flat padded-grid deque BFS, which costs O(open
  cells) no matter how long the path is. The wasted bitset work is
  bounded (~160 layers); the restart is exact, so the answer is
  unchanged. On a 120x120 serpentine maze (path 7,259 steps) the
  hybrid runs within ~12% of a pure deque BFS, while a pure bitset
  search there is ~17x slower than the deque.
- **Fast parsing.** The whole input is split once with
  `bytes.split`; rows become a bit mask with `bytes.translate` +
  `int(s, 2)`; `S` / `E` are found with `bytes.find`.

## Verification

- All 3 public examples pass byte-for-byte: `ex1-brief`,
  `ex2-edges` (15 hand-made edge mazes), `p1-practice` (40 mazes,
  ~212,000 cells).
- 140 random mazes (2x2 to 80x80, random walls) cross-checked
  against an independent reference BFS: 0 mismatches.
- Edge cases: `S` adjacent to `E` (answer 1), maze with no `E`
  (answer -1), empty / malformed input (clean exit, no traceback).
- Speed on the practice test, in-process median: 22 ms vs 78 ms
  for a flat padded-grid BFS like the reference program (~3.6x
  faster). The file-I/O path (`/input` / `/output`) is exercised
  the same way the grader runs it.
