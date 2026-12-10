#!/usr/bin/env python3
"""64-Maze Blitz -- fastest Python solver for batches of grid mazes.

Reads a batch of mazes from /input/<id>.in and writes one answer line
per maze to /output/<id>.out (falls back to stdin/stdout when /input
holds no .in file, so the same file can be exercised locally).
Standard library only, no network, one Python 3.13 program.

Method -- hybrid bit-parallel BFS with a deque fallback, chosen per
maze while the search is running:

* The whole grid is one Python big int (one bit per cell).  A BFS
  layer is a handful of C-speed big-int ops: the frontier shifted
  left / right / up / down by one cell, masked with the open cells
  and with everything already visited.  Rows are laid out with a
  one-bit guard column between them, so a shift left or right can
  never spill into the neighbouring row and no edge mask is needed.
  On open and roomy mazes a layer costs ~4 us whatever the frontier
  size, so a 120x120 open maze finishes in ~240 layers instead of
  visiting ~14,000 cells one by one.  This is what the top of the
  board converges on (bitset / bit-parallel BFS), and it is also
  what the reference program (flat padded-grid BFS) cannot do.
* Corridor mazes (serpentine, spiral, perfect / braided) defeat a
  pure bitset search: the frontier stays 1-4 cells wide while the
  path runs to thousands of steps, so the bitset pays one whole-grid
  operation per step.  The search therefore watches its own
  frontier: if at layer 160 the frontier is still at most 32 cells
  wide -- or at layer 600 whatever its width -- it restarts that
  maze with a flat padded-grid deque BFS, which costs O(open cells)
  no matter how long the path is.  The wasted bitset work is bounded
  (~160 layers, under a millisecond); the restart is exact, so the
  answer is unchanged.
* The deque BFS runs layer by layer over two plain lists on a grid
  padded with a one-cell wall border, so no bounds check is ever
  needed: a neighbour is open iff its byte is not '#'.

Parsing is C-speed throughout: the whole input is split once with
bytes.split, rows are turned into a bit mask with bytes.translate +
int(s, 2), and S / E are found with bytes.find.
"""

import os
import sys

# bytes.translate table: '#' (35) -> b'0', every other cell -> b'1'.
# The joined grid is reversed and parsed with int(s, 2), so bit
# r*C+c of the mask is 1 exactly when cell (r, c) is open: int(s, 2)
# takes bit k from s[len-1-k].
_TRANS = bytes(48 if i == 35 else 49 for i in range(256))

# Row-edge masks are unnecessary: rows are laid out with a one-bit
# guard column (stride C+1, guard bit always 0 in the open mask), so
# a shift left or right can never spill into the neighbouring row.


def _bfs_deque(rows, R, C, s, e):
    """Flat padded-grid BFS, layer by layer.  s, e are (row, col)."""
    W = C + 2
    pad = b"#" * W
    grid = pad + b"".join(b"#" + row + b"#" for row in rows) + pad
    sp = (s[0] + 1) * W + (s[1] + 1)
    ep = (e[0] + 1) * W + (e[1] + 1)
    vis = bytearray(len(grid))
    vis[sp] = 1
    cur = [sp]
    d = 0
    while cur:
        d += 1
        nxt = []
        ap = nxt.append
        for p in cur:
            q = p - 1
            if grid[q] != 35 and not vis[q]:
                if q == ep:
                    return d
                vis[q] = 1
                ap(q)
            q = p + 1
            if grid[q] != 35 and not vis[q]:
                if q == ep:
                    return d
                vis[q] = 1
                ap(q)
            q = p - W
            if grid[q] != 35 and not vis[q]:
                if q == ep:
                    return d
                vis[q] = 1
                ap(q)
            q = p + W
            if grid[q] != 35 and not vis[q]:
                if q == ep:
                    return d
                vis[q] = 1
                ap(q)
        cur = nxt
    return -1


def _solve_maze(rows, R, C):
    sr = sc = er = ec = -1
    for r, row in enumerate(rows):
        i = row.find(b"S")
        if i >= 0:
            sr, sc = r, i
        i = row.find(b"E")
        if i >= 0:
            er, ec = r, i
    if sr < 0 or er < 0:
        return -1
    if abs(sr - er) + abs(sc - ec) == 1:
        return 1

    # Bit layout: stride S = C+1, bit r*S+c is cell (r, c); bit
    # r*S+C is a guard column that is never open, so left/right
    # shifts cannot spill into the neighbouring row.
    S = C + 1
    open_mask = int(
        b"".join(row + b"#" for row in rows).translate(_TRANS)[::-1], 2
    )
    s_bit = 1 << (sr * S + sc)
    e_bit = 1 << (er * S + ec)

    visited = s_bit
    frontier = s_bit
    level = 0
    while frontier:
        if frontier & e_bit:
            return level
        level += 1
        nf = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << S)
            | (frontier >> S)
        ) & open_mask & ~visited
        if level == 160 and nf.bit_count() <= 32:
            # Corridor-like: the frontier never fanned out, so the
            # bitset would pay a whole-grid step per path step.
            # Restart with the deque BFS, which is O(open cells).
            return _bfs_deque(rows, R, C, (sr, sc), (er, ec))
        if level == 600:
            # Safety net: a long path with a wide frontier.
            return _bfs_deque(rows, R, C, (sr, sc), (er, ec))
        visited |= nf
        frontier = nf
    return -1


def solve_all(data):
    toks = data.split()
    if not toks:
        return []
    try:
        t = int(toks[0])
    except ValueError:
        return []
    pos = 1
    out = []
    ap = out.append
    for _ in range(t):
        try:
            R = int(toks[pos])
            C = int(toks[pos + 1])
            pos += 2
            rows = toks[pos:pos + R]
            pos += R
            if len(rows) != R:
                break
        except (ValueError, IndexError):
            break
        ap(_solve_maze(rows, R, C))
    return out


def main():
    in_name = None
    try:
        names = os.listdir("/input")
        ins = [n for n in names if n.endswith(".in")]
        if ins:
            in_name = ins[0]
    except OSError:
        pass
    if in_name is not None:
        with open("/input/" + in_name, "rb") as f:
            data = f.read()
        os.makedirs("/output", exist_ok=True)
        out_path = "/output/" + in_name[:-3] + ".out"
    else:
        data = sys.stdin.buffer.read()
        out_path = None
    res = solve_all(data)
    text = "\n".join(map(str, res))
    if text:
        text += "\n"
    if out_path is not None:
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
