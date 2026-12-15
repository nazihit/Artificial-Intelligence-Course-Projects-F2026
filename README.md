# Artificial Intelligence

**University of Tehran** · Fall 2026 (پاییز ۱۴۰۵)

Three Python notebooks explore how to choose an action when the hard part is searching a large state space, anticipating an opponent, or learning from delayed rewards.

## Computer assignments

| Assignment | Focus | Materials |
| --- | --- | --- |
| [CA1 · Maze Paint](CA1/) | Find a short route that paints every open tile and compare the search effort of three heuristics. | [Notebook](CA1/Source/notebook.ipynb) · [Assignment](CA1/Description/CA1-Assignment.pdf) |
| [CA2 · Genetic search and Quoridor](CA2/) | Recover substitution keys from language statistics and compare minimax with alpha-beta pruning in Quoridor. | [Notebook](CA2/Source/CA2_Genetic_Game.ipynb) · [Assignment](CA2/Description/CA2-Assignment.pdf) |
| [CA3 · Lunar Lander](CA3/) | Train a landing policy near the pad and measure how it behaves when the starting height changes. | [Notebook](CA3/Source/lunar_lander.ipynb) · [Assignment](CA3/Description/CA3-Assignment.pdf) |

## Where to start

On the opening Quoridor board at depth two, minimax visited **1,145 nodes**. Alpha-beta pruning returned the same value after **163**. The [game-tree notebook](CA2/Source/CA2_Genetic_Game.ipynb) includes the comparison.

## Running the examples

Run Jupyter from the project’s `Source` directory so relative paths resolve. The exercises as distributed are in `Description/Starter`. The completed notebooks include the reports and recorded results. Use a separate environment for each project, especially the two that use different Pygame distributions.
