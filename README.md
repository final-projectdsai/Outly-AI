# Outly AI: A* Route Optimization

<p align="center">
  <strong>Artificial Intelligence final project</strong><br>
  A practical A* search feature for an Android outing-planning app
</p>

<p align="center">
  <a href="#quick-start"><img alt="Quick start" src="https://img.shields.io/badge/quick-start-257DE0?style=for-the-badge"></a>
  <a href="#results"><img alt="A* results" src="https://img.shields.io/badge/results-optimal-22A06B?style=for-the-badge"></a>
  <a href="#run-the-project"><img alt="Flutter" src="https://img.shields.io/badge/Flutter-Android-02569B?style=for-the-badge&logo=flutter&logoColor=white"></a>
</p>

> **Outly** is an Android-only Flutter app for planning outings ("galas") with friends and family. This project adds an **Optimize route** feature that reorders a day's stops using A* search to reduce the total travel distance.

**Video presentation:** https://drive.google.com/file/d/1Jzw6GfLlUWvsp_9OPPSl7BbauxdV-XAe/view?usp=sharing  
**Flutter app fork:** [Outly `datasci-ai` branch](https://github.com/JobelynBandola/Outly/tree/datasci-ai)  
**Original 3rd-year repository:** [ShinHank/Outly](https://github.com/ShinHank/Outly)  
**Data Science repository:** https://github.com/JobelynBandola/Outly/tree/datasci-ai

| Team member | Role |
|---|---|
| Bajio, Sandara B.; Bandola, Jobelyn G.; De Los Reyes, Karylle L. | AI and Data Science |
| Alvendia, Marjol F.; Borillo, Benedict P.; Guial, Ron Emmanuel M. | Original Outly app partners |

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [The Problem](#the-problem)
3. [Why A*](#why-a)
4. [How It Works](#how-it-works)
5. [Implementation](#implementation)
6. [Results](#results)
7. [Run the Project](#run-the-project)
8. [Testing](#testing)
9. [Limitations](#limitations)
10. [Repository Structure](#repository-structure)
11. [References](#references)

---

## Project Overview

Before this project, Outly displayed stops in an order determined by day and time:

- Timed stops appeared in time order.
- Untimed stops stayed in the order the user added them.
- This could produce zigzag or unnecessarily long trips.

The new feature lets the user optimize a planned route with one tap.

### What the app adds

- A **Optimize route** button in the outing details screen.
- Exact route optimization for manageable outing sizes.
- Preservation of timed stops and their schedule order.
- Independent optimization for each day of a multi-day outing.
- A nearest-neighbor fallback for outings with too many free stops.
- A saved distance improvement message, such as `"Saved 28.1 km"`.
- Protection against unnecessary updates when the route is already optimal.

> [!NOTE]
> This project does **not** train a new machine learning model. It applies an established, classic search algorithm to a practical feature in an existing application, as required by the course.

### Key Outcome

Across 200 random outings per size:

- A* matched the brute-force optimum on every tested outing of **3 to 8 stops**.
- A* matched uniform cost search at every tested size.
- Routes were **22% to 50% shorter** than the original added order.
- Routes were **2% to 8.5% shorter** than nearest-neighbor.
- With 10 stops, A* examined **25 states** compared with **1,931** for uniform cost search.

---

## The Problem

An outing has a list of stops. Each stop contains:

- a name;
- latitude and longitude;
- an optional day;
- an optional 24-hour time.

The app sorts stops by day and time in [`lib/core/schedule.dart`](lib/core/schedule.dart). A stop with no time remains in the order in which it was added.

### Goal

Given the stops for one day, find the visiting order with the **least total travel distance** without changing the user's schedule constraints.

This is the **open Traveling Salesman Problem**:

- It has a fixed starting point.
- It has no required return trip.
- The goal is to visit every stop exactly once.

### Rules followed by the feature

| Rule | Behavior |
|---|---|
| Timed stops | Keep their time order because timed stops are displayed first |
| Untimed stops | May be reordered |
| Starting point | The last timed stop, or the first stop when no timed stop exists |
| Multi-day outings | Each day is optimized separately |
| Distance | Straight-line haversine distance already used in [`lib/core/geo.dart`](lib/core/geo.dart) |
| Search limit | Exact A* search is used for a maximum of 10 stops; larger cases use a nearest-neighbor fallback |

---

## Why A*

Several approaches could solve this problem, but they offer different tradeoffs:

| Approach | Finds the best route? | Work required |
|---|---:|---|
| Original stop order | No | None |
| Nearest-neighbor, or greedy search | No | Very small |
| Uniform cost search / Dijkstra's search | Yes | Large |
| **A* with a spanning-tree heuristic** | **Yes** | **Small** |
| Brute force | Yes | Grows as `(n - 1)!` |

A* is a graph-search algorithm of the type covered by the course. It finds the same answer as uniform cost search but evaluates far fewer states by using a heuristic to guide the search.

---

## How It Works

### 1. Form the search problem

| Search element | Definition |
|---|---|
| State | `(visited stop set, current stop)` |
| Start state | Only the starting/anchor stop has been visited |
| Action | Move to any stop that has not been visited |
| Step cost | Haversine distance between two stops, in kilometres |
| Goal | Every stop has been visited |
| `g(n)` | Distance travelled from the start to state `n` |
| `h(n)` | Weight of the minimum spanning tree over the current stop and every unvisited stop |
| `f(n)` | `g(n) + h(n)` |

### 2. Search with A*

```text
open  = priority queue ordered by f
best[(visited = {start}, current = start)] = 0
push start with f = h(start)

while open is not empty:
    n = pop state with the smallest f

    if n.g > best[n]:
        continue

    if every stop is visited:
        return n.route  # optimal route

    for each unvisited stop s:
        g' = n.g + distance(n.current, s)

        if g' < best[(visited + s, s)]:
            best[...] = g'
            parent[...] = n
            push state with f = g' + MST(s and remaining stops)
```

### 3. Use the minimum spanning tree as a heuristic

For a state, the heuristic:

1. Treats the current stop and all unvisited stops as graph nodes.
2. Computes the lightest spanning tree connecting those nodes.
3. Uses that tree's weight as the estimated remaining cost.

#### Why the heuristic is valid

- **Admissible:** Every complete remaining route is a spanning tree. The minimum spanning tree cannot be heavier than that route.
- **Consistent:** Moving to another stop can change the MST estimate by no more than the cost of the move.
- **Optimal:** With an admissible and consistent heuristic, A* is guaranteed to find the shortest route.

This implementation uses Prim's algorithm for the MST and a binary min-heap for the A* priority queue.

### 4. Apply scheduling constraints

```text
Group stops by outing day
  |
  +-- Sort timed stops by time
  |
  +-- Leave untimed stops available for optimization
  |
  +-- Choose anchor:
  |     last timed stop, or
  |     first stop if no timed stops exist
  |
  +-- Run A* on the anchor and movable stops
  |
  +-- Reassemble the final day order
```

### Search limits

There are at most `n × 2^n` states. The app searches exactly for up to 10 stops in a day, which requires only a few thousand states at most. For more than 10 movable stops, it uses the nearest-neighbor order to keep the phone responsive.

---

## Implementation

The app is written in **Flutter/Dart**, with a matching Python implementation for reproducible experiments.

### Source files

| File | Purpose |
|---|---|
| [`lib/core/route_planner.dart`](lib/core/route_planner.dart) | A* search, MST heuristic, heap, nearest-neighbor baseline, and outing-level optimization |
| [`lib/core/geo.dart`](lib/core/geo.dart) | Haversine distance and distance formatting |
| [`lib/core/schedule.dart`](lib/core/schedule.dart) | Day/time parsing and stop sorting |
| [`lib/screens/gala_detail_page.dart`](lib/screens/gala_detail_page.dart) | Optimize route button, route saving, and saved-distance message |
| [`test/route_planner_test.dart`](test/route_planner_test.dart) | Route planning unit tests |
| [`src/route_planner.py`](src/route_planner.py) | Python A*, uniform cost search, nearest-neighbor, and brute-force comparison |
| [`src/make_results.py`](src/make_results.py) | Benchmark CSV and chart generation |

### How a user sees it

1. Open an outing containing at least three stops.
2. The **Optimize route** button appears above the stop list.
3. Tap it to reorder untimed stops.
4. Map markers are renumbered and the improved distance is shown.
5. Tapping again shows **Already the shortest route** when no meaningful improvement remains.

#### Worked example

An outing containing **SM Cebu Seaside, SM Southmall, Batangas, and Palawa, Benguet** was reordered to:

```text
SM Cebu Seaside → SM Southmall → Batangas → Palawa, Benguet
```

The reported improvement was **556.9 km saved**.



### Screenshots

<p align="center">
  <img src="docs/screenshots/optimize-saved.png" alt="Optimize route saved 556.9 km" width="250">
  <img src="docs/screenshots/optimize-already-shortest.png" alt="Already the shortest route message" width="250">
</p>

*Left: an outing with stops in Batangas, SM Southmall, Palawa (Benguet) and SM Seaside City Cebu, where Optimize route reported 556.9 km saved. Right: tapping it again on an optimized outing.*

---

## Results

### Experimental method

- 200 random outings were generated for each size from 4 to 10 stops.
- Each outing used points scattered across a roughly 9 km × 9 km area around Batangas City.
- Python's random seed was fixed at **42**.
- A* was compared with:
  - the original stop order;
  - nearest-neighbor;
  - uniform cost search;
  - brute force for every instance up to 8 stops.

### Distance and state comparison

| Stops | Added order (km) | Nearest-neighbor (km) | **A* (km)** | Saved vs. added | Saved vs. greedy | A* states | Uniform cost states |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 13.51 | 10.71 | **10.49** | 22.4% | 2.1% | 4 | 10 |
| 5 | 18.22 | 13.48 | **12.97** | 28.8% | 3.7% | 6 | 24 |
| 6 | 22.78 | 15.74 | **14.87** | 34.7% | 5.5% | 8 | 62 |
| 7 | 27.75 | 17.21 | **16.19** | 41.7% | 5.9% | 10 | 147 |
| 8 | 32.25 | 18.89 | **17.53** | 45.7% | 7.2% | 14 | 350 |
| 9 | 36.70 | 20.69 | **19.19** | 47.7% | 7.3% | 18 | 836 |
| 10 | 41.77 | 22.68 | **20.76** | 50.3% | 8.5% | 25 | 1,931 |

<p align="center">
  <img src="results/distance_saved.png" alt="Distance saved by A*" width="800">
</p>

<p align="center">
  <img src="results/states_expanded.png" alt="States expanded by A* and uniform cost search" width="800">
</p>

### Interpretation

- The original-order comparison represents a worst-case baseline because users may already add stops in a sensible order.
- Nearest-neighbor is the fairer practical baseline. A* wins for every tested size.
- The advantage over nearest-neighbor grows from **2.1% at 4 stops** to **8.5% at 10 stops**.
- Uniform cost search grows from 10 to 1,931 states across the tested range.
- A* grows only from 4 to 25 states, showing the benefit of the MST heuristic.
- Raw benchmark values are in [`results/results.csv`](results/results.csv).

---

## Run the Project

### Quick start

#### Reproduce the Python experiments

Requirements:

- Python 3.9 or newer
- `matplotlib`

```bash
pip install matplotlib
python src/route_planner.py
python src/make_results.py
```

The first command prints benchmark and optimality results. The second rewrites the CSV and charts under [`results/`](results/).

#### Run the Android app

```bash
git clone https://github.com/JobelynBandola/Outly.git
cd Outly
git checkout datasci-ai
flutter pub get
flutter test test/route_planner_test.dart
flutter run
```

Requirements:

- Current Flutter SDK
- Dart 3.13.4 or newer
- Android emulator or Android phone
- Internet connection for location search and map tiles

---

## Testing

Run the route planner tests with:

```bash
flutter test test/route_planner_test.dart
```

The test suite covers:

- points on a straight line;
- equality with brute-force optimum for 3 to 7 stops;
- equality between A* and uniform cost search;
- fewer states expanded by A*;
- route quality compared with nearest-neighbor and the given order;
- nearest-neighbor fallback for more than 10 points;
- timed-stop preservation and displayed-order consistency;
- separate optimization for different days;
- fixed first-stop behavior;
- no optimization for days with fewer than two movable stops.

Expected route tests: **8 tests pass**.

---

## Limitations

- **Straight-line distance only:** Haversine distance does not account for roads, traffic, one-way streets, rivers, or travel time.
- **No routing service:** The app does not use road-distance APIs or real navigation data.
- **Timed-stop constraint:** Only untimed stops move, limiting improvement opportunities.
- **Fixed anchor:** The first stop or last timed stop does not move.
- **Exact-search limit:** More than 10 movable stops use nearest-neighbor without an optimality guarantee.
- **Open path:** The route does not return to the starting point.
- **Synthetic benchmarks:** Results use random Batangas-area points rather than real user history.
- **Hardware scope:** App and Dart tests were verified mainly on the author's computer and Android emulator.
- **Approximate screenshots:** Example screenshots should be added to [`docs/screenshots/`](docs/screenshots/) before final submission.

---

## Repository Structure

```text
Outly-AI/
├── README.md
├── requirements.txt
├── lib/
│   ├── core/
│   │   ├── geo.dart
│   │   ├── schedule.dart
│   │   └── route_planner.dart
│   ├── models/
│   ├── screens/
│   ├── services/
│   └── widgets/
├── src/
│   ├── route_planner.py
│   └── make_results.py
├── test/
├── results/
│   ├── results.csv
│   ├── distance_saved.png
│   └── states_expanded.png
└── docs/
    └── screenshots/
```

---

## References

1. Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik, 1*(1), 269–271. https://doi.org/10.1007/BF01386390
2. Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. *IEEE Transactions on Systems Science and Cybernetics, 4*(2), 100–107. https://doi.org/10.1109/TSSC.1968.300136
3. Held, M., & Karp, R. M. (1970). The traveling-salesman problem and minimum spanning trees. *Operations Research, 18*(6), 1138–1162. https://doi.org/10.1287/opre.18.6.1138
4. Prim, R. C. (1957). Shortest connection networks and some generalizations. *The Bell System Technical Journal, 36*(6), 1389–1401.
5. Russell, S., & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
6. Sinnott, R. W. (1984). Virtues of the haversine. *Sky and Telescope, 68*(2), 159.
7. United Nations. (n.d.). *Goal 8: Promote sustained, inclusive and sustainable economic growth, full and productive employment and decent work for all.* https://sdgs.un.org/goals/goal8
8. OpenStreetMap contributors. (n.d.). OpenStreetMap. https://www.openstreetmap.org
9. Flutter. (n.d.). *Flutter documentation.* https://docs.flutter.dev

> [!WARNING]
> Before final submission, verify each DOI, page range, author, and publication year, and add any further sources used for the presentation or report.
