# Maze Paint · shortest paths on a sliding grid

[Artificial Intelligence](../) · CA1 · University of Tehran · Fall 2026 (پاییز ۱۴۰۵)

A move continues to the next wall and paints every cell along the way. The solver has to remember both the current position and the set of painted cells. Reaching the same spot with a different set can change the shortest remaining route.

[Assignment](Assignment.pdf) · [Results](results/)

**Skills practiced**  
Graph search · A* heuristic design · Transition caching · Benchmarking

The [notebook](notebook.ipynb) implements BFS, DFS, iterative deepening, A* and weighted A*. It caches slide transitions and compares three estimates of the remaining cost. [game.py](game.py) supplies the board mechanics.

## Run a map

From this directory, use Python 3 in a virtual environment.

```sh
python3 -m pip install -r requirements.txt
python3 main.py maps/map01.txt --algo BFS --no-render
python3 main.py maps/map01.txt --algo WEIGHTED_A_STAR --weight 1.5
```

BFS finds an eight-move route on the first map. The CLI reads solver definitions from the notebook. Open the notebook to choose a specific heuristic, run benchmarks or launch the browser playback.

## What changed the search?

On `map10` the slide-coverage bound processed 149,420 nodes. The farthest-unpainted-cell bound processed 3,556 and returned the same 24-move solution. Counting unpainted cells overestimates the cost of a long slide and produced a 31-move route in this experiment.

![Recorded comparison of the search algorithms on map 01](benchmark.png)

The [benchmark plots](results/) cover all ten maps. Each filename uses the same map number as its input board.
