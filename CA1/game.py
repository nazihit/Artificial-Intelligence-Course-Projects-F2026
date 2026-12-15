import sys

"""
Map Class

this class takes the map as a string and parses it so that we save our game's essential information:
where the walls are, which cells are free (must be painted) and where the orange starts.

W -> wall
. -> free cell
S -> start cell (also a free cell)
"""

class Map:
    def __init__(self, map_string):
        """Takes the map as a string and extracts the needed information"""
        self.walls = set()
        self.free_cells = set()
        self.start = None
        self.width = 0
        self.height = 0
        self._parse(map_string)

    def _parse(self, map_string):
        rows = []
        for line in map_string.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            rows.append(line.split() if ' ' in line else list(line))

        self.height = len(rows)
        self.width = max((len(row) for row in rows), default=0)

        for r, row in enumerate(rows):
            for c in range(self.width):
                char = row[c] if c < len(row) else 'W'
                pos = (r, c)
                if char == 'W':
                    self.walls.add(pos)
                else:
                    self.free_cells.add(pos)
                    if char == 'S':
                        self.start = pos

    def is_free(self, pos):
        r, c = pos
        return 0 <= r < self.height and 0 <= c < self.width and pos not in self.walls


DIRECTIONS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}


def slide(board, pos, direction_key):
    """
    Slides from pos in the given direction until the next cell is a wall or outside the grid.
    returns (end_pos, cells_passed) where cells_passed includes both start and end cells.
    if the orange can't move at all, end_pos == pos and cells_passed == [pos].
    """
    dr, dc = DIRECTIONS[direction_key]
    r, c = pos
    cells = [pos]
    while board.is_free((r + dr, c + dc)):
        r, c = r + dr, c + dc
        cells.append((r, c))
    return (r, c), cells


"""
Game Class

1. reads map file and creates the game board using the above map class
2. reset function that restarts the game (reads map, clears painted cells and moves)
3. move function that slides the orange until it hits a wall and paints every cell on its way
4. get_state_dict function that returns game's current information
"""

class Game:
    DIRECTIONS = DIRECTIONS

    def __init__(self, map_file_path):
        self.reset(map_file_path)

    def reset(self, map_file_path):
        try:
            with open(map_file_path, 'r') as file:
                map_data = file.read()
        except FileNotFoundError:
            print(f"Error: Could not find the file '{map_file_path}'.")
            print("Please make sure the map file exists in the maps folder.")
            sys.exit(1)

        self.board = Map(map_data)
        if not self.board.start: raise ValueError("No start position (S) found!")

        self.map_file_path = map_file_path
        self.pos = self.board.start
        self.painted = {self.board.start}
        self.moves = 0
        self.last_path = [self.board.start]
        self.last_dir = None
        self.state = "WIN" if self.painted == self.board.free_cells else "PLAYING"

    def move(self, direction_key):
        if self.state != "PLAYING" or direction_key not in self.DIRECTIONS:
            return self.state

        end_pos, cells = slide(self.board, self.pos, direction_key)
        if end_pos == self.pos:
            return self.state

        self.pos = end_pos
        self.painted.update(cells)
        self.moves += 1
        self.last_path = cells
        self.last_dir = direction_key

        if self.painted == self.board.free_cells:
            self.state = "WIN"
        return self.state

    def get_state_dict(self):
        def to_list(items):
            return [[r, c] for r, c in items]

        return {
            "type": "state",
            "width": self.board.width,
            "height": self.board.height,
            "walls": to_list(self.board.walls),
            "player": list(self.pos),
            "painted": to_list(self.painted),
            "last_path": to_list(self.last_path),
            "last_dir": self.last_dir,
            "moves": self.moves,
            "painted_count": len(self.painted),
            "total_cells": len(self.board.free_cells),
            "state": self.state,
        }
