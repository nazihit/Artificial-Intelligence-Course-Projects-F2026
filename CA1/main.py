import sys
import os
import argparse
import time
from game import Game, DIRECTIONS

# CLI Runner for Maze Paint
# Allows running algorithms directly from terminal, e.g.:
# python main.py maps/map01.txt --algo BFS
# python main.py maps/map01.txt --algo WEIGHTED_A_STAR --weight 1.5

def main():
    parser = argparse.ArgumentParser(description="Maze Paint AI - Terminal Runner")
    parser.add_argument("map", nargs="?", default="maps/map01.txt", help="Path to map file (e.g. maps/map01.txt)")
    parser.add_argument("--algo", default="A_STAR", choices=["BFS", "DFS", "IDS", "A_STAR", "WEIGHTED_A_STAR"], help="Algorithm to use")
    parser.add_argument("--weight", type=float, default=1.0, help="Weight for Weighted A* (default: 1.0)")
    parser.add_argument("--no-render", action="store_true", help="Do not render step-by-step board")
    args = parser.parse_args()

    if not os.path.exists(args.map):
        print(f"Error: Map file '{args.map}' not found.")
        sys.exit(1)

    try:
        import json
        with open("notebook.ipynb", "r", encoding="utf-8") as f:
            nb = json.load(f)

        code_to_exec = []
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                src = "".join(cell["source"])
                if src.lstrip().startswith("%") or any(x in src for x in ["handler(", "run_ui(", "show_path(", "render_notebook(", "solve_maze(", "run_benchmark("]):
                    continue
                code_to_exec.append(src)

        env = {}
        for c in code_to_exec:
            exec(c, env)

        solve_bfs = env.get("solve_bfs")
        solve_dfs = env.get("solve_dfs")
        solve_ids = env.get("solve_ids")
        solve_a_star = env.get("solve_a_star")
        h_optimal = env.get("h_optimal_cover") or env.get("heuristics", [None])[0]
        DFS_limit = env.get("DFS_limit", None)
        IDS_max_depth = env.get("IDS_max_depth", 60)

    except Exception as e:
        print(f"Error loading solver logic: {e}")
        sys.exit(1)

    game = Game(args.map)
    print("=" * 60)
    print(f"Maze Paint AI Terminal Runner")
    print(f"Map: {args.map} ({game.board.width}x{game.board.height}, {len(game.board.free_cells)} free cells)")
    print(f"Algorithm: {args.algo}" + (f" (weight={args.weight})" if "WEIGHTED" in args.algo or args.weight != 1.0 else ""))
    print("=" * 60)

    t0 = time.perf_counter()
    if args.algo == "BFS":
        moves, visited = solve_bfs(game)
    elif args.algo == "DFS":
        moves, visited = solve_dfs(game, DFS_limit)
    elif args.algo == "IDS":
        moves, visited = solve_ids(game, IDS_max_depth)
    elif args.algo == "A_STAR":
        moves, visited = solve_a_star(game, h_optimal, 1.0)
    elif args.algo == "WEIGHTED_A_STAR":
        moves, visited = solve_a_star(game, h_optimal, args.weight)
    dt = (time.perf_counter() - t0) * 1000

    status = "SUCCESS" if moves else "FAILED / TIMEOUT"
    print(f"Status: {status}")
    print(f"Cost (Moves): {len(moves)}")
    print(f"Visited Nodes: {visited}")
    print(f"Execution Time: {dt:.2f} ms")
    if moves:
        moves_list = list(moves)
        print(f"Path (List): {moves_list}")
        print(f"Path (String): {''.join(moves)}")
    print("=" * 60)

    if moves and not args.no_render:
        replay = Game(args.map)
        print("\nStep-by-step playback:")
        for step, m in enumerate(moves, 1):
            replay.move(m)
            print(f"Step {step:2d} | Move: {m} | Painted: {len(replay.painted)}/{len(replay.board.free_cells)}")

if __name__ == "__main__":
    main()
