# MallSoft

**MallSort** (in `mallsort/`): a sorting game for phones, one shop that grows forever. Plays at
https://szk5334.github.io/MallSoft/mallsort/ and offline once visited.

- Build: `python3 mallsort/tools/build.py` writes the website into `mallsort/` and the single file `mallsort/dist/`.
- Serve and test: from `mallsort/`, `npx http-server . -p 8765 -c-1 -s`, then
  `python3 tests/<suite>.py` (Playwright; `SR_URL` defaults to `http://localhost:8765/index.html`).
- Code notes: `mallsort/HANDOFF.md`.

License: all rights reserved, with exceptions for some media; see [LICENSE](LICENSE) and [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
