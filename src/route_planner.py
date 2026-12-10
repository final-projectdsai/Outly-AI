"""A* route optimization for Outly (AI subject).

Problem: given the stops of one outing day, find the visiting order with the
shortest total travel distance. Point 0 is the fixed start (the anchor).
The path is open: it does not return to the start.

Search formulation
  state : (set of visited stops, current stop)
  cost  : distance travelled so far, g (km, haversine)
  goal  : every stop visited
  h     : weight of the minimum spanning tree over {current} + unvisited.
          Any path that visits all of those points is a spanning tree, so the
          MST weight can never overestimate the remaining distance
          (admissible), and it is also consistent, so the first time the goal
          is popped the route is optimal.

Run this file to benchmark A* against uniform cost search (h = 0), the
nearest-neighbor heuristic, and the original stop order.
"""

import heapq
import itertools
import math
import random
import statistics

MAX_EXACT_STOPS = 10  # n * 2^n states; 10 stops is about 10k states


def haversine_km(a, b):
    r = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(h), math.sqrt(1 - h))


def dist_matrix(points):
    return [[haversine_km(p, q) for q in points] for p in points]


def route_km(d, order):
    return sum(d[a][b] for a, b in zip(order, order[1:]))


def mst_km(nodes, d):
    """Prim's algorithm over the given node indices."""
    k = len(nodes)
    if k < 2:
        return 0.0
    key = [math.inf] * k
    used = [False] * k
    key[0] = 0.0
    total = 0.0
    for _ in range(k):
        u = min((i for i in range(k) if not used[i]), key=lambda i: key[i])
        used[u] = True
        total += key[u]
        for v in range(k):
            if not used[v]:
                w = d[nodes[u]][nodes[v]]
                if w < key[v]:
                    key[v] = w
    return total


def astar(points, use_heuristic=True):
    """Return (order, distance_km, expanded_states). Point 0 stays first."""
    n = len(points)
    if n <= 1:
        return list(range(n)), 0.0, 0
    d = dist_matrix(points)
    full = (1 << n) - 1

    def h(mask, last):
        if not use_heuristic:
            return 0.0
        nodes = [last] + [i for i in range(n) if not mask >> i & 1]
        return mst_km(nodes, d)

    start = (1, 0)
    best = {start: 0.0}
    parent = {}
    tie = itertools.count()
    heap = [(h(1, 0), next(tie), 0.0, 1, 0)]
    expanded = 0
    while heap:
        _, _, g, mask, last = heapq.heappop(heap)
        if g > best.get((mask, last), math.inf) + 1e-12:
            continue  # stale entry
        expanded += 1
        if mask == full:
            order, cur = [], (mask, last)
            while True:
                order.append(cur[1])
                if cur not in parent:
                    break
                cur = parent[cur]
            order.reverse()
            return order, g, expanded
        for nxt in range(n):
            if mask >> nxt & 1:
                continue
            ng = g + d[last][nxt]
            nm = mask | (1 << nxt)
            if ng < best.get((nm, nxt), math.inf):
                best[(nm, nxt)] = ng
                parent[(nm, nxt)] = (mask, last)
                heapq.heappush(heap, (ng + h(nm, nxt), next(tie), ng, nm, nxt))
    raise RuntimeError("no route found")


def nearest_neighbor(points):
    d = dist_matrix(points)
    order, left = [0], set(range(1, len(points)))
    while left:
        nxt = min(left, key=lambda j: d[order[-1]][j])
        order.append(nxt)
        left.remove(nxt)
    return order, route_km(d, order)


def brute_force(points):
    d = dist_matrix(points)
    best = math.inf
    for perm in itertools.permutations(range(1, len(points))):
        best = min(best, route_km(d, [0, *perm]))
    return best


def random_outing(n, rng):
    # Around Batangas City. Stops are listed in the order the user added them.
    return [(rng.uniform(13.74, 13.82), rng.uniform(121.03, 121.11)) for _ in range(n)]


def benchmark(trials=200, seed=42):
    rng = random.Random(seed)
    rows = []
    for n in range(4, 11):
        orig, nn, opt, exp_a, exp_u = [], [], [], [], []
        for _ in range(trials):
            pts = random_outing(n, rng)
            d = dist_matrix(pts)
            orig.append(route_km(d, list(range(n))))
            nn.append(nearest_neighbor(pts)[1])
            _, cost, ea = astar(pts, True)
            _, cost_u, eu = astar(pts, False)
            assert abs(cost - cost_u) < 1e-9, "A* and UCS must agree"
            if n <= 8:
                assert abs(cost - brute_force(pts)) < 1e-9, "A* must be optimal"
            opt.append(cost)
            exp_a.append(ea)
            exp_u.append(eu)
        rows.append((n, statistics.mean(orig), statistics.mean(nn), statistics.mean(opt),
                     statistics.mean(exp_a), statistics.mean(exp_u)))
    return rows


if __name__ == "__main__":
    rows = benchmark()
    print(f"{'stops':>5} {'original':>9} {'nearest':>9} {'A*':>9} {'saved vs orig':>14} "
          f"{'saved vs NN':>12} {'A* states':>10} {'UCS states':>11}")
    for n, o, nn, a, ea, eu in rows:
        print(f"{n:>5} {o:>8.2f}k {nn:>8.2f}k {a:>8.2f}k {100*(o-a)/o:>13.1f}% "
              f"{100*(nn-a)/nn:>11.1f}% {ea:>10.0f} {eu:>11.0f}")
    print("\nA* matched brute force on every instance up to 8 stops.")
