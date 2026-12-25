"""Set Cover Blitz: exact minimum subsets, least CPU (stdlib only). Finisher pass: exactness re-verified.

Different route from a plain branch-and-bound: this solver asks the
decision question "can k subsets cover?" for k starting at a lower
bound and rising, so the first k that succeeds is the optimum and no
incumbent bookkeeping is needed. The decision search picks the
uncovered element contained in the fewest subsets and tries each of
those subsets in turn; a node dies when even a packing of pairwise
incompatible uncovered elements (no two sharing a subset) plus the
subsets already spent exceeds k. Subsets are int bitmasks, duplicates
and dominated subsets are removed up front, and failed
(uncovered, budget) states are memoised. Input is the sole /input
file; answers go to /output/<id>.out, -1 when uncoverable.
"""
import os
from pathlib import Path


class Instance:
    def __init__(self, size, subsets):
        self.full = (1 << size) - 1
        unique = sorted({s for s in subsets if s}, key=lambda s: -s.bit_count())
        self.subsets = [s for s in unique
                        if not any(s != o and s | o == o for o in unique)]
        self.by_element = {}
        self.reach = {}
        for s in self.subsets:
            rest = s
            while rest:
                bit = rest & -rest
                self.by_element.setdefault(bit, []).append(s)
                self.reach[bit] = self.reach.get(bit, 0) | s
                rest ^= bit
        self.widest = max((s.bit_count() for s in self.subsets), default=0)
        self.failed = set()

    def bound(self, uncovered):
        """Lower bound on subsets still needed for `uncovered`."""
        rest = uncovered
        packed = 0
        while rest:
            bit = rest & -rest
            packed += 1
            rest &= ~self.reach[bit]
        by_size = -(-uncovered.bit_count() // self.widest) if self.widest else 0
        return max(packed, by_size)

    def can_cover(self, uncovered, budget):
        if not uncovered:
            return True
        if budget <= 0 or self.bound(uncovered) > budget:
            return False
        key = (uncovered, budget)
        if key in self.failed:
            return False
        # Element with the fewest covering subsets branches least.
        rest = uncovered
        options = None
        while rest:
            bit = rest & -rest
            here = self.by_element[bit]
            if options is None or len(here) < len(options):
                options = here
                if len(here) == 1:
                    break
            rest ^= bit
        # Widest coverage of the uncovered part first; skip dominated tries.
        parts = {}
        for s in options:
            parts.setdefault(s & uncovered, s)
        tries = [s for part, s in parts.items()
                 if not any(part != other and part | other == other for other in parts)]
        tries.sort(key=lambda s: -(s & uncovered).bit_count())
        for s in tries:
            if self.can_cover(uncovered & ~s, budget - 1):
                return True
        self.failed.add(key)
        return False

    def optimum(self):
        union = 0
        for s in self.subsets:
            union |= s
        if union != self.full:
            return -1
        if not self.full:
            return 0
        k = self.bound(self.full)
        while not self.can_cover(self.full, k):
            k += 1
        return k


def main():
    in_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    name = sorted(p.name for p in in_dir.iterdir() if p.name.endswith(".in"))[0]
    numbers = iter(map(int, (in_dir / name).read_bytes().split()))
    total = next(numbers, 0)
    lines = []
    for _ in range(total):
        size, count = next(numbers), next(numbers)
        subsets = []
        for _ in range(count):
            k = next(numbers)
            mask = 0
            for _ in range(k):
                mask |= 1 << next(numbers)
            subsets.append(mask)
        lines.append(str(Instance(size, subsets).optimum()))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / (name[:-3] + ".out")).write_text("\n".join(lines) + ("\n" if lines else ""))


if __name__ == "__main__":
    main()  # deterministic entrypoint
