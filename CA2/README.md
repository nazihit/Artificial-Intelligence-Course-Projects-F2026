# Genetic search and adversarial game trees

[Artificial Intelligence](../) · CA2 · University of Tehran · Fall 2026 (پاییز ۱۴۰۵)

[Source](Source/) · [Assignment](Description/CA2-Assignment.pdf) · [Starter files](Description/Starter/) · [Completed notebook](Source/CA2_Genetic_Game.ipynb)

The [notebook](Source/CA2_Genetic_Game.ipynb) uses genetic search to recover substitution keys and game trees to choose moves in Quoridor.

**Skills practiced** · N-gram scoring · Permutation crossover · Minimax · Alpha-beta pruning · Expectimax

**Substitution ciphers.** A candidate key is a permutation of the alphabet. The solver scores decoded words with bigram, trigram and four-gram models trained on [the corpus](Source/Attachment/train.txt). It compares tournament, roulette-wheel and rank selection across [ten samples](Source/samples/). Order crossover, partially mapped crossover and swap mutation keep the keys valid.

**Quoridor.** The second half implements minimax, alpha-beta pruning and expectimax on the supplied [game engine](Source/quoridor_engine.py). The evaluations use shortest paths, remaining walls and board position. On the opening position at depth two, minimax and alpha-beta agreed on the value while visiting 1,145 and 163 nodes respectively.

## Try it

Run these commands from [Source](Source/) in a fresh Python environment.

```sh
python3 -m pip install jupyter numpy matplotlib
jupyter notebook CA2_Genetic_Game.ipynb
```

For a short comparison, start at the Quoridor setup cell, set `RUN_GUI = False` and run through `test_alphabeta()`. The genetic search has its own setup and can take longer. Reduce `SELECTED_SAMPLES` and `COMPARE_SAMPLES` for a trial run. The optional desktop board uses `pygame-ce` and needs a graphical session. The submitted agents are defined in the notebook.
