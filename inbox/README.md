# inbox

The fallback for working without a push: upload a `.tar.gz` here (on GitHub: Add file → Upload files, into
`inbox/`, under 25 MB) and commit it to `main`. The Inbox workflow unpacks it over the repository as plain files,
removes the tarball, commits the result, and deploys, so the repository never holds tarballs and normal pushes and PRs
carry on from there.

- Paths in the tarball start at the repository's root: `mallsort/src/main/app.js`, `mallsort/music/jazz/01.webm` …
- Files are added or replaced. To remove some, put a `DELETE` file at the tarball's root listing them, one per line.
- Built files (`index.html`, `game.js`, `sw.js` …) are made by the deploy; leave them out.
- Make one from a clone: `tar -czf inbox/update.tar.gz mallsort/src mallsort/tests` (only what changed).
