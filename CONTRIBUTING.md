# Contributing

Use Python 3.11+ and an isolated environment. Run `python -m pip install -e .`, then `python -m unittest discover -s tests -v`. Build with `python -m pip wheel . --no-deps -w dist` and check a clean output directory with `python scripts/smoke.py dist`.

Send small pull requests. Explain the operational failure, use synthetic data and add a regression test. For time arithmetic include adjacency, overlap, timezone and a counterexample. For matcher extensions document equivalence and worst-case cost. Keep both READMEs aligned. Changing the golden report requires explaining each changed decision. Follow [SECURITY.md](SECURITY.md) for private reports.
