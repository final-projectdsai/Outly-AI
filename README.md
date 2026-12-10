# Outly AI: A* Route Optimization

Artificial Intelligence final project. It adds an **Optimize route** feature to **Outly**, an Android-only Flutter app for planning outings ("galas") with friends and family. The feature reorders an outing's stops with the **A\* search algorithm** so the trip covers the least distance.

> **Video presentation:** _[link to follow]_
> **App code (fork of the 3rd-year repo):** https://github.com/JobelynBandola/Outly/tree/datasci-ai
> **Original 3rd-year repo:** https://github.com/ShinHank/Outly
> **Data Science repo (same app, SDG 8 analytics):** _[link to follow]_

| Name | Role |
|---|---|
| _[Your name]_ | AI and Data Science |
| _[3rd-year partners: Alvendia, Marjol F.; Borillo, Benedict P.; Guial, Ron Emmanuel M.]_ | Outly app (original authors) |

## Contents
1. [Summary](#1-summary)
2. [The problem in the app](#2-the-problem-in-the-app)
3. [Why A\*](#3-why-a)
4. [How the algorithm works](#4-how-the-algorithm-works)
5. [Implementation in the app](#5-implementation-in-the-app)
6. [Results](#6-results)
7. [How to run](#7-how-to-run)
8. [Limitations](#8-limitations)
9. [Repository structure](#9-repository-structure)
10. [References](#10-references)

## 1. Summary

Outly lets a user add several stops to one outing. Before this project the stops were listed by time, and stops without a time stayed in the order the user added them, so a trip could zigzag across a city. This project adds an **Optimize route** button. It finds the visiting order with the **shortest total travel distance** and saves it.

The project does not train a new model. It applies a classic, established algorithm (A\* search, Hart, Nilsson & Raphael, 1968) to a practical feature in an existing app, as the course requires.

**Main results** (200 random outings per size, see [section 6](#6-results)):
- A\* found the shortest route every time. It matched a brute-force search on every instance of up to 8 stops, and matched uniform cost search (also optimal) at every size.
- Compared with the order the stops were added, routes were **22% to 50% shorter** (4 to 10 stops).
- Compared with the common greedy nearest-neighbor method, routes were **2% to 8.5% shorter**.
- The heuristic made the search far smaller: at 10 stops A\* examined **25 states instead of 1,931** (uniform cost search).

## 2. The problem in the app

An outing has a list of stops. Each stop has a name, latitude, longitude, an optional day and an optional time. The app sorts stops by day and time (`lib/core/schedule.dart`). A stop with no time keeps its position in the order it was added. So the route a user sees depends on the order they tapped, not on where the places are.

**Goal:** given the stops of one day, find the visiting order with the least total distance, without breaking the stops the user already scheduled.

Formally this is a shortest **open path** through a set of points with a fixed starting point. It is the Traveling Salesman Problem without the return trip.

**Rules the feature follows**
- Stops with a time keep their time order, because the app always shows timed stops first. Only stops without a time move.
- The route starts from the last timed stop of the day, or from the first stop if the day has no timed stops, so the starting point never changes.
- Each day of a multi-day outing is optimized separately.
- Distance is the straight-line (haversine) distance that the app already computes in `lib/core/geo.dart`.

## 3. Why A\*

| Option | Finds the best route? | Work done |
|---|---|---|
| Order the stops were added | No | None |
| Nearest-neighbor (greedy) | No, 2% to 8.5% longer in our tests | Very small |
| Uniform cost search (Dijkstra, 1959) | Yes | Large (1,931 states at 10 stops) |
| **A\* with a spanning-tree heuristic** | **Yes** | **Small (25 states at 10 stops)** |
| Brute force over all orders | Yes | Grows as (n-1)!, impractical past about 10 |

A\* is a pathfinding and graph traversal algorithm of the kind the course names. It returns the same answer as uniform cost search but looks at far fewer states because a heuristic guides it toward the goal.

## 4. How the algorithm works

**Search formulation**

| Element | Definition |
|---|---|
| State | (set of stops already visited, current stop) |
| Start state | only the starting stop visited |
| Action | travel to any stop not yet visited |
| Step cost | haversine distance between the two stops (km) |
| Goal | every stop visited |
| g(n) | distance travelled so far |
| h(n) | weight of the **minimum spanning tree (MST)** over the current stop and all unvisited stops |
| f(n) | g(n) + h(n) |

A\* repeatedly removes the state with the smallest f from a priority queue (a binary min-heap), and expands it. The first time a goal state is removed, its route is optimal.

**Why the heuristic is valid**
- **Admissible (never overestimates):** any path that visits all remaining stops, starting from the current stop, connects those points, so it contains a spanning tree. The MST is the lightest spanning tree, so its weight cannot exceed the path's length (Held & Karp, 1970).
- **Consistent:** moving from the current stop to a neighbor v changes the MST by at most the length of that step, so h(n) <= c(n, n') + h(n'). With a consistent heuristic, each state is finalized the first time it is expanded.

Because the heuristic is admissible and consistent, A\* is guaranteed to return an optimal route (Hart et al., 1968; Russell & Norvig, 2020).

**Cost and limit.** There are at most n x 2^n states. The app searches exactly for up to 10 stops in a day, which is a few thousand states at most. For a day with more than 10 free stops the code falls back to the nearest-neighbor order rather than slow the phone down.

**Pseudocode**
```
open  = priority queue ordered by f
best[(visited={start}, current=start)] = 0
push start with f = h(start)
while open is not empty:
    n = pop the smallest f
    if n.g > best[n]: continue              # stale entry
    if every stop is visited: return route  # optimal
    for each unvisited stop s:
        g' = n.g + distance(n.current, s)
        if g' < best[(visited + s, s)]:
            best[...] = g';  parent[...] = n
            push with f = g' + MST(s and the stops still unvisited)
```

## 5. Implementation in the app

The app is Flutter (Dart). The feature adds one file, one test file, and three small edits to one screen of the team's code. The work lives on the `datasci-ai` branch of the fork linked above.

| File | What it does |
|---|---|
| `lib/core/route_planner.dart` (new) | A\* search, MST heuristic, heap, nearest-neighbor baseline, and `optimizeStops()` which applies the rules in section 2 |
| `test/route_planner_test.dart` (new) | 8 unit tests |
| `lib/screens/gala_detail_page.dart` (edited) | imports the planner, adds `optimizeRoute()`, and adds the **Optimize route** button above the stops list |
| `android/` build files (edited) | Android Gradle Plugin 9.2.1, Gradle 9.5.0 and `compileSdk 37`, needed to build with the current Flutter |

The exact edit to `gala_detail_page.dart` is in [`app/gala_detail_page.patch`](app/gala_detail_page.patch). Copies of the new Dart files are in [`app/`](app/).

**How a user sees it**
1. Open an outing that has 3 or more stops. The **Optimize route** button appears above the list of stops.
2. Tap it. The stops are reordered, the map markers renumber, and a message shows the distance saved, for example _"Saved 28.1 km"_.
3. Tapping again shows _"Already the shortest route."_

**Worked example from the app.** An outing with stops Nuvali, Las Piñas, Batangas and Calamba was reordered to Nuvali, Las Piñas, Calamba, Batangas. The app reported **28.1 km saved**. _[Add before and after screenshots to `docs/screenshots/`.]_

**Python version.** [`src/route_planner.py`](src/route_planner.py) is the same algorithm in Python. It is used for the experiments below, so the results can be reproduced without building the app.

**Tests** (`flutter test test/route_planner_test.dart`, all 8 pass)
- points on a line are visited in order
- A\* distance equals the brute-force optimum (3 to 7 stops, seeded random points)
- A\* and uniform cost search return the same distance, and A\* expands fewer states
- A\* is never longer than nearest-neighbor or the given order
- more than 10 points fall back to nearest-neighbor
- timed stops stay first and in time order, and the displayed order matches the planned order
- days stay separate, and the first stop stays the starting point
- days with fewer than 2 movable stops are left alone

## 6. Results

**Method.** For each size from 4 to 10 stops, 200 random outings were generated with stops scattered over a roughly 9 km by 9 km area of Batangas City (random seed 42). For each outing we measured the total route length using the order the stops were added, nearest-neighbor, and A\*. The script also checks that A\* equals uniform cost search on every outing, and equals a brute-force search on every outing of up to 8 stops.

| Stops | Added order (km) | Nearest-neighbor (km) | **A\* (km)** | Saved vs. added order | Saved vs. nearest-neighbor | A\* states | Uniform cost states |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 13.51 | 10.71 | **10.49** | 22.4% | 2.1% | 4 | 10 |
| 5 | 18.22 | 13.48 | **12.97** | 28.8% | 3.7% | 6 | 24 |
| 6 | 22.78 | 15.74 | **14.87** | 34.7% | 5.5% | 8 | 62 |
| 7 | 27.75 | 17.21 | **16.19** | 41.7% | 5.9% | 10 | 147 |
| 8 | 32.25 | 18.89 | **17.53** | 45.7% | 7.2% | 14 | 350 |
| 9 | 36.70 | 20.69 | **19.19** | 47.7% | 7.3% | 18 | 836 |
| 10 | 41.77 | 22.68 | **20.76** | 50.3% | 8.5% | 25 | 1,931 |

![Distance saved](results/distance_saved.png)

![States expanded](results/states_expanded.png)

**Reading the results**
- Random stop order is a worst-case baseline, so the large savings against the added order are an upper bound. A real user may add stops in a more sensible order. The nearest-neighbor comparison is the fairer one, and A\* still wins at every size.
- The advantage over nearest-neighbor grows with the number of stops (2.1% at 4 stops to 8.5% at 10).
- Without a heuristic, the number of states grows roughly 2.4 times per added stop. With the MST heuristic it grows by about 1.4 times, so the search stays small.
- Raw numbers: [`results/results.csv`](results/results.csv).

## 7. How to run

**Reproduce the experiments (Python 3.9+)**
```bash
pip install matplotlib
python src/route_planner.py        # prints the results table and runs the optimality checks
python src/make_results.py         # rewrites results/results.csv and the two charts
```

**Run the feature in the app**
```bash
git clone https://github.com/JobelynBandola/Outly.git
cd Outly
git checkout datasci-ai
flutter pub get
flutter test test/route_planner_test.dart
flutter run
```
Building needs a current Flutter (Dart 3.13.4 or newer) and an Android emulator or phone.

## 8. Limitations
- **Straight-line distance.** Distances are haversine, not road distance or travel time, because the app has no routing service. A real road route can differ, especially around rivers, bays and one-way streets.
- **Only untimed stops move**, and the first stop (or the last timed stop) stays the starting point. This keeps the user's schedule safe, but it limits how much a day can be improved.
- **Exact search up to 10 stops per day.** Beyond that the planner uses nearest-neighbor and does not guarantee the best route.
- **Open path, no return trip.** The route does not return to the start.
- **Benchmarks use synthetic outings** (random points in Batangas City), not real user data, and the Dart tests and the app demo were run only on the author's own computer and Android emulator.

## 9. Repository structure
```
outly-ai/
├── README.md
├── requirements.txt
├── src/
│   ├── route_planner.py        # A*, UCS, nearest-neighbor, brute force, benchmark
│   └── make_results.py         # writes results/ files
├── app/
│   ├── route_planner.dart      # copy of lib/core/route_planner.dart
│   ├── route_planner_test.dart # copy of test/route_planner_test.dart
│   └── gala_detail_page.patch  # edit to the stops screen
├── results/
│   ├── results.csv
│   ├── distance_saved.png
│   └── states_expanded.png
└── docs/screenshots/           # app screenshots (add yours)
```

## 10. References

Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. _Numerische Mathematik, 1_(1), 269-271. https://doi.org/10.1007/BF01386390

Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. _IEEE Transactions on Systems Science and Cybernetics, 4_(2), 100-107. https://doi.org/10.1109/TSSC.1968.300136

Held, M., & Karp, R. M. (1970). The traveling-salesman problem and minimum spanning trees. _Operations Research, 18_(6), 1138-1162. https://doi.org/10.1287/opre.18.6.1138

Prim, R. C. (1957). Shortest connection networks and some generalizations. _The Bell System Technical Journal, 36_(6), 1389-1401. https://doi.org/10.1002/j.1538-7305.1957.tb01515.x

Russell, S., & Norvig, P. (2020). _Artificial intelligence: A modern approach_ (4th ed.). Pearson.

Sinnott, R. W. (1984). Virtues of the haversine. _Sky and Telescope, 68_(2), 159.

United Nations. (n.d.). _Goal 8: Promote sustained, inclusive and sustainable economic growth, full and productive employment and decent work for all._ https://sdgs.un.org/goals/goal8

OpenStreetMap contributors. (n.d.). _OpenStreetMap._ https://www.openstreetmap.org (map tiles and place search used by the Outly app)

Flutter. (n.d.). _Flutter documentation._ https://docs.flutter.dev

> Check each DOI and page range before submission, and add any further papers or pages you read while preparing the video.
