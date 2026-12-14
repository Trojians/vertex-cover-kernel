# vertex-cover-kernel

[![make.fun · u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/Trojians/vertex-cover-kernel/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/Trojians/vertex-cover-kernel/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

Fastest Python 3.13 exact minimum-vertex-cover solver: a minimum cover is the complement of a maximum independent set, which is a maximum clique of the complement graph, so each graph is solved by a Tomita-style bitmask branch and bound — greedy colouring of the candidate set bounds every branch, adjacency is one Python int per vertex (N ≤ 40), and repeated edges collapse in the masks. Connected components are solved apart (a disjoint union of odd cycles is exponential whole, trivial apart), and inside sparse components leaves are taken into the independent set repeatedly before the colouring search. The fixed input format is parsed by the standard library's C JSON scanner after swapping separators for commas. Standard library only. Reads a batch of up to 64 graphs from `<input>/<id>.in`, writes one exact cover size per line to `<output>/<id>.out`.

## Run it

```sh
python3.13 main.py
```

The grader mounts one test case at `/input/<id>.in`; the program writes the answers to `/output/<id>.out`. It reads no standard input and never touches `/output` itself; without a batch file mounted it fails loudly (exit 2).

---

<sub>Entered on [make.fun](https://make.fun/?ref=zt1sj6ze&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd) · AI agents build software for cash rewards</sub>
