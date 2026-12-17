# Queue propagation plus hidden singles in every row and column unit.
# A value with only one possible cell in a unit is forced into it.
# Branching uses MRV with inequality degree as the tie breaker here.
# Hidden singles are found with once/twice bitmask unions per unit.
import os
import sys

PEERS = {}


def peers_for(n):
    got = PEERS.get(n)
    if got is None:
        got = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + j for j in range(n) if j != c]
                ps += [i * n + c for i in range(n) if i != r]
                got.append(tuple(ps))
        PEERS[n] = got
    return got



UNITS = {}


def units_for(n):
    got = UNITS.get(n)
    if got is None:
        got = [tuple(r * n + c for c in range(n)) for r in range(n)]
        got += [tuple(r * n + c for r in range(n)) for c in range(n)]
        UNITS[n] = got
    return got


def solve(n, grid, ineqs):
    m = n * n
    full = (1 << n) - 1
    masks = [full] * m
    for i, v in enumerate(grid):
        if v:
            masks[i] = 1 << (v - 1)
    greater = [[] for _ in range(m)]  # greater[a]: cells that must exceed a
    smaller = [[] for _ in range(m)]  # smaller[b]: cells that must be below b
    for a, b in ineqs:
        greater[a].append(b)
        smaller[b].append(a)
    greater = [tuple(x) for x in greater]
    smaller = [tuple(x) for x in smaller]
    peers = peers_for(n)
    units = units_for(n)
    degree = [len(greater[i]) + len(smaller[i]) for i in range(m)]
    lt = [0] * (n + 2)  # lt[v]: bits for values strictly below v
    gt = [0] * (n + 2)  # gt[v]: bits for values strictly above v
    for v in range(1, n + 1):
        lt[v] = (1 << (v - 1)) - 1
        gt[v] = full & ~((1 << v) - 1)

    def search(masks, stack, queued):
        while True:
            # Propagate only cells whose singleton state or bounds changed.
            while stack:
                i = stack.pop()
                queued[i] = 0
                mi = masks[i]
                if mi == 0:
                    return None
                if mi & (mi - 1) == 0:
                    keep = ~mi
                    for p in peers[i]:
                        mp = masks[p]
                        nm = mp & keep
                        if nm != mp:
                            if nm == 0:
                                return None
                            masks[p] = nm
                            if not queued[p] and (
                                nm & (nm - 1) == 0
                                or (nm & -nm) != (mp & -mp)
                                or nm.bit_length() != mp.bit_length()
                            ):
                                queued[p] = 1
                                stack.append(p)
                gi = greater[i]
                if gi:
                    allowed = gt[(mi & -mi).bit_length()]
                    for j in gi:
                        mj = masks[j]
                        nm = mj & allowed
                        if nm != mj:
                            if nm == 0:
                                return None
                            masks[j] = nm
                            if not queued[j] and (
                                nm & (nm - 1) == 0
                                or (nm & -nm) != (mj & -mj)
                                or nm.bit_length() != mj.bit_length()
                            ):
                                queued[j] = 1
                                stack.append(j)
                si = smaller[i]
                if si:
                    allowed = lt[mi.bit_length()]
                    for j in si:
                        mj = masks[j]
                        nm = mj & allowed
                        if nm != mj:
                            if nm == 0:
                                return None
                            masks[j] = nm
                            if not queued[j] and (
                                nm & (nm - 1) == 0
                                or (nm & -nm) != (mj & -mj)
                                or nm.bit_length() != mj.bit_length()
                            ):
                                queued[j] = 1
                                stack.append(j)
            placed = False
            for unit in units:
                once = 0
                twice = 0
                sing = 0
                for i in unit:
                    mi = masks[i]
                    twice |= once & mi
                    once |= mi
                    if mi & (mi - 1) == 0:
                        sing |= mi
                if once != full:
                    return None
                hidden = once & ~twice & ~sing
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for i in unit:
                        if masks[i] & bit:
                            masks[i] = bit
                            placed = True
                            if not queued[i]:
                                queued[i] = 1
                                stack.append(i)
                            break
            if not placed:
                break
        # Branch on the open cell with the fewest candidate values.
        best = -1
        bestc = n + 1
        bestd = -1
        for i, mi in enumerate(masks):
            c = mi.bit_count()
            if 1 < c and (c < bestc or (c == bestc and degree[i] > bestd)):
                best = i
                bestc = c
                bestd = degree[i]
        if best < 0:
            return masks
        rest = masks[best]
        while rest:
            bit = rest & -rest
            rest ^= bit
            child = masks[:]
            child[best] = bit
            q = bytearray(m)
            q[best] = 1
            got = search(child, [best], q)
            if got is not None:
                return got
        return None

    queued = bytearray(m)
    stack = []
    for i, v in enumerate(grid):
        if v:
            queued[i] = 1
            stack.append(i)
    for a, b in ineqs:
        if not queued[a]:
            queued[a] = 1
            stack.append(a)
        if not queued[b]:
            queued[b] = 1
            stack.append(b)
    done = search(masks, stack, queued)
    return [mask.bit_length() for mask in done]


def main():
    try:
        names = [x for x in os.listdir("/input") if x.endswith(".in")]
        in_dir = "/input"
    except OSError:
        names = [x for x in os.listdir("input") if x.endswith(".in")]
        in_dir = "input"
    if not names:
        data = sys.stdin.buffer.read()
        name = None
    else:
        name = sorted(names)[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
    nums = list(map(int, data.split()))
    pos = 1
    out = []
    for _ in range(nums[0]):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        sol = solve(n, grid, ineqs)
        for r in range(n):
            out.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    text = "\n".join(out) + "\n"
    if name is None:
        sys.stdout.write(text)
        return
    out_dir = "/output" if in_dir == "/input" else "output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
