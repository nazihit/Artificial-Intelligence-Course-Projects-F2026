# Lunar Lander · tabular Q-learning

[Artificial Intelligence](../) · CA3 · University of Tehran · Fall 2026 (پاییز ۱۴۰۵)

[Source](Source/) · [Assignment](Description/CA3-Assignment.pdf) · [Starter files](Description/Starter/) · [Completed notebook](Source/lunar_lander.ipynb)

Can a table of state-action values learn a controlled descent? The [notebook](Source/lunar_lander.ipynb) discretizes the lander's continuous observations, trains an ε-greedy policy and selects checkpoints using validation flights. A wrapper starts the vehicle near the pad. The high-altitude experiment uses the standard Gymnasium reset.

**Skills practiced** · State discretization · Tabular Q-learning · Reward design · Held-out evaluation

## Recorded evaluation

| Starting condition | Landing rate | What changed |
| --- | ---: | --- |
| Near the pad, 100 held-out seeds | 73% | The policy achieved a mean environment return of 108.45. |
| Standard high start | 0% | Most encountered states were unseen during training. |

The main run used 600,000 steps. The reward experiments also track crashes and timeouts, since a bonus for staying airborne can increase the training return without improving landings.

## Run a short experiment

From [Source](Source/), run `jupyter notebook lunar_lander.ipynb` in a fresh Python environment. Run the setup cells for Gymnasium, Box2D, NumPy, pandas, Matplotlib and video support. Restart the kernel if the installer requests it.

In **Run settings**, set `RUN_MODE = "smoke"`, choose a new `RUN_DIR` such as `Path("runs/smoke")` and disable `RUN_EXPERIMENTS`, `RUN_BONUS`, `RUN_CHALLENGE`, `RUN_FINAL_TEST` and `MAKE_VIDEOS`. Run through the core checks and training cells. This uses 5,000 steps. The full settings reproduce the longer experiment and write checkpoints and plots under `runs/`.
