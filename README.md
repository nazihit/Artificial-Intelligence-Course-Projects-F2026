# Artificial Intelligence

**University of Tehran** · Fall 2026 (پاییز ۱۴۰۵) · Python and Jupyter

Three notebooks explore how an agent chooses its next action. The first searches a maze, the second evolves cipher keys and plans against an opponent, and the third learns a landing policy from rewards.

## One maze, two searches

![Map 01 at the start, after four moves and after eight moves. BFS visited 213 nodes and weighted A* visited 77.](CA1/Report/maze-route.png)

On [map 01](CA1/Source/maps/map01.txt), both breadth-first search and weighted A* (weight 1.5) painted all 18 tiles in **eight moves**. Both found `DLDLURDL`. The heuristic reduced the search from 213 to 77 visited nodes on this board.

## Projects and results

| Project | Experiment | Recorded result |
| --- | --- | --- |
| [CA1 · Maze Paint](CA1/) | Compare five search algorithms and three heuristics. | [Benchmarks on ten maps](CA1/Report/Results/) · [Notebook](CA1/Source/notebook.ipynb) |
| [CA2 · Genetic search and Quoridor](CA2/) | Recover substitution keys using n-gram scores, then compare adversarial search strategies. | On the opening board at depth two, alpha-beta visited **163 nodes** to minimax’s **1,145** and returned the same value. [Notebook](CA2/Source/CA2_Genetic_Game.ipynb) |
| [CA3 · Lunar Lander](CA3/) | Train a tabular Q-learning policy near the landing pad and test its response to higher starts. | The policy landed on **73 of 100** held-out near-pad trials. Its landing rate fell to **0%** from the standard high start. [Notebook](CA3/Source/lunar_lander.ipynb) |

## Reproduce the maze comparison

From the repository root, use a fresh Python environment.

```sh
cd CA1/Source
python3 -m pip install -r requirements.txt
python3 main.py maps/map01.txt --algo BFS
python3 main.py maps/map01.txt --algo WEIGHTED_A_STAR --weight 1.5
```

Each run prints the path, node count and progress after each move. The project guides link to the assignment briefs and starter files. Use separate environments for CA2 and CA3 because they depend on different Pygame distributions.
