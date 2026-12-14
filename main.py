"""Minimum Vertex Cover: fast exact graph kernel, Python 3.13,
standard library only.

Reads a batch of undirected graphs from <input>/<id>.in (the only
file in <input>) and writes one line per graph -- the exact size of
a minimum vertex cover -- to <output>/<id>.out, where <input> and
<output> are MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR when the
harness sets them and /input / /output otherwise.  Standard input
is closed and standard output is not read, so this program does
file I/O only; it fails loudly (exit 2) when no batch file is
mounted instead of blocking on stdin.

Method.  A minimum vertex cover is the complement of a maximum
independent set, and a maximum independent set of a graph is a
maximum clique of its complement graph, so each graph is solved
as a bitmask maximum-clique search (Tomita-style branch and
bound: greedy colouring of the candidate set gives an upper bound
per vertex, candidates are tried in reverse colour order, and a
branch dies as soon as depth + colour cannot beat the incumbent).
Adjacency is one Python int per vertex (N <= 40), so neighbourhood
intersections and colour-class extraction are single big-int
operations; repeated edges collapse in the masks for free.

Two reductions keep the search small.  The graph is split into
connected components first -- a disjoint union of odd cycles is
exponential for the clique search whole and trivial apart -- and
each component's answer is summed.  Inside a sparse component
(average degree at most 8), vertices of degree at most one are
taken into the independent set with their neighbour removed,
repeatedly (always safe: some maximum independent set contains
every leaf, and an isolated vertex belongs to all of them); if
that disconnects the rest, the pieces are solved apart again.
Dense components skip the leaf scan and go straight to the
colouring bound, which is strongest exactly there.

Parsing is the other half of the cost at up to 64 graphs.  The
input format is fixed (plain decimal integers, one space between
numbers, LF line ends), so the bytes become a JSON array by
swapping the two separator bytes for commas, and the standard
library's C JSON scanner (_json.make_scanner, the same scanner
json.loads uses, without the json package's import cost) reads
every integer exactly.  Any surprise in that path falls back to
map(int, data.split()).

The output file is written mode 0644; /output itself is never
chmod'ed.
"""

import gc
import os
import sys

BIT = [1 << i for i in range(64)]
IDX = {1 << i: i for i in range(64)}


def _parse(data):
    """Whole input file as bytes -> flat list of ints."""
    try:
        from _json import make_scanner

        class _Ctx:
            pass

        ctx = _Ctx()
        ctx.object_hook = None
        ctx.object_pairs_hook = None
        ctx.parse_int = int
        ctx.parse_float = float
        ctx.parse_constant = float
        ctx.strict = True
        ctx.memo = {}
        text = data.rstrip().replace(b"\n", b",").replace(b" ", b",")
        return make_scanner(ctx)("[" + text.decode() + "]", 0)[0]
    except Exception:
        return list(map(int, data.split()))


def _greedy_lb(comp, cand):
    """A greedy clique, as a lower bound that lets the branch and
    bound prune from the first node instead of discovering its
    incumbent deep in the search.  Vertices are tried in degree
    order (within cand); a vertex joins when it is adjacent to
    every vertex already chosen, which the masks test in one op."""
    verts = []
    m = cand
    while m:
        lsb = m & -m
        v = IDX[lsb]
        m ^= lsb
        verts.append(((comp[v] & cand).bit_count(), v))
    verts.sort(reverse=True)
    chosen = 0
    size = 0
    for _, v in verts:
        if chosen & ~comp[v] == 0:
            chosen |= BIT[v]
            size += 1
    return size


def _mcq(comp, cand):
    """Size of a maximum clique in the graph whose adjacency masks
    are comp (comp[v] includes v itself), restricted to cand."""
    best = _greedy_lb(comp, cand) if cand else 0

    def expand(depth, cand):
        nonlocal best
        items = []
        append = items.append
        color = 0
        rest = cand
        while rest:
            color += 1
            avail = rest
            while avail:
                lsb = avail & -avail
                v = IDX[lsb]
                append((color, v, lsb))
                rest &= ~lsb
                avail &= ~comp[v]
        for i in range(len(items) - 1, -1, -1):
            color, v, lsb = items[i]
            if depth + color <= best:
                return
            new = cand & comp[v] & ~lsb
            if new:
                expand(depth + 1, new)
            elif depth + 1 > best:
                best = depth + 1
            cand &= ~lsb

    if cand:
        expand(0, cand)
    return best


def _components(mask, adj):
    """Connected components of the subgraph induced by mask."""
    comps = []
    while mask:
        lsb = mask & -mask
        comp = lsb
        frontier = lsb
        while frontier:
            nb = 0
            m = frontier
            while m:
                l = m & -m
                nb |= adj[IDX[l]]
                m ^= l
            frontier = nb & ~comp & mask
            comp |= frontier
        comps.append(comp)
        mask &= ~comp
    return comps


def _alpha_comp(adj, n, comp_mask):
    """Maximum independent set size of one connected component."""
    comp = [0] * n
    degsum = 0
    m = comp_mask
    while m:
        lsb = m & -m
        v = IDX[lsb]
        m ^= lsb
        comp[v] = comp_mask & ~adj[v]
        degsum += (adj[v] & comp_mask).bit_count()
    if degsum > 8 * comp_mask.bit_count():
        return _mcq(comp, comp_mask)
    # Sparse: leaf/isolated reduction, then re-split if it fell apart.
    cand = comp_mask
    taken = 0
    while cand:
        mm = cand
        leaf = -1
        while mm:
            lsb = mm & -mm
            v = IDX[lsb]
            mm ^= lsb
            if (adj[v] & cand).bit_count() <= 1:
                leaf = v
                break
        if leaf < 0:
            break
        taken += 1
        cand &= ~(BIT[leaf] | adj[leaf])
    if not cand:
        return taken
    if taken:
        subs = _components(cand, adj)
        if len(subs) > 1:
            return taken + sum(_alpha_comp(adj, n, s) for s in subs)
    return taken + _mcq(comp, cand)


def _cover(adj, n):
    """Exact minimum vertex cover size of one graph."""
    mask = 0
    for i in range(n):
        if adj[i]:
            mask |= BIT[i]
    if not mask:
        return 0
    alpha = 0
    for comp_mask in _components(mask, adj):
        alpha += _alpha_comp(adj, n, comp_mask)
    return mask.bit_count() - alpha


def solve(data):
    """data: the whole input file as bytes.  Returns the answer text."""
    if not data.strip():
        return ""
    nums = _parse(data)
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        n = nums[i]
        m = nums[i + 1]
        i += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[i]
            v = nums[i + 1]
            i += 2
            adj[u] |= BIT[v]
            adj[v] |= BIT[u]
        out.append(str(_cover(adj, n)))
    return "\n".join(out) + "\n"


def main(argv=None):
    gc.disable()
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isfile(in_dir):
        in_path = in_dir
    else:
        try:
            names = os.listdir(in_dir)
        except OSError:
            names = []
        picked = None
        for name in names:
            if name.endswith(".in"):
                picked = name
                break
        if picked is None and len(names) == 1:
            picked = names[0]
        if picked is None:
            sys.stderr.write("vertex-cover-kernel: no batch file in %s\n" % in_dir)
            return 2
        in_path = os.path.join(in_dir, picked)
    with open(in_path, "rb") as fh:
        data = fh.read()
    out_text = solve(data)
    base = os.path.basename(in_path)
    if base.endswith(".in"):
        base = base[:-3]
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    out_path = os.path.join(out_dir, base + ".out")
    with open(out_path, "wb") as fh:
        fh.write(out_text.encode("ascii"))
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
