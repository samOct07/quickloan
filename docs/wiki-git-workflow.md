# GitHub Wiki setup and Git workflow

QuickLoan uses two related but independent Git repositories for documentation:

- `quickloan` — code, tests, PRD, and the canonical Wiki page source under
  `docs/wiki/`.
- `quickloan.wiki` — the Markdown pages shown in the GitHub Wiki tab.

The GitHub Wiki feature is enabled. GitHub may not create the
`quickloan.wiki.git` remote until its first page is saved in the web interface.

## One-time initialization

1. Sign in to GitHub with an account that can administer
   [samOct07/quickloan](https://github.com/samOct07/quickloan).
2. Open the repository's **Wiki** tab:
   <https://github.com/samOct07/quickloan/wiki>.
3. Use GitHub's **Create the first page** action. Give the page a temporary
   title such as `Home` and save it. The maintained Home page is in
   `docs/wiki/Home.md`; the first page just initializes the Wiki repository.
4. From the main QuickLoan clone, verify the separate Wiki Git remote is now
   available:

   ```bash
   git ls-remote git@github.com:samOct07/quickloan.wiki.git
   ```

   If you use HTTPS instead of SSH, replace the URL with
   `https://github.com/samOct07/quickloan.wiki.git`.

## Publish the maintained pages

Run from the root of your main QuickLoan clone after the Wiki has been
initialized. The wildcard includes `_Sidebar.md`, which GitHub uses as the
Wiki's custom navigation:

```bash
git clone git@github.com:samOct07/quickloan.wiki.git ../quickloan-wiki
cp docs/wiki/*.md ../quickloan-wiki/
cd ../quickloan-wiki
git status
git add '*.md'
git commit -m "Add QuickLoan project wiki"
git branch --show-current
git push origin HEAD
```

`git push origin HEAD` pushes the checked-out Wiki branch without assuming its
name is `master` or `main`. Review `git status` before committing and ensure
only the intended Markdown pages are staged.

## Update the Wiki later

1. Edit and review the canonical page under `docs/wiki/` in the main
   repository.
2. Commit and push that change to the main repository using the normal project
   workflow. This makes the source change reviewable and preserves its history
   alongside code and tests.
3. Copy changed pages into the separate Wiki clone, then pull and inspect
   before committing:

   ```bash
   cd ../quickloan-wiki
   git pull --ff-only
   cp ../quickloan/docs/wiki/Architecture.md .
   git diff
   git add Architecture.md
   git commit -m "Update QuickLoan architecture wiki"
   git push origin HEAD
   ```

   Replace `Architecture.md` with the page you changed. For a new page, copy
   that page and add it. For a deleted page, remove the old page from the Wiki
   clone and commit the deletion explicitly.
4. Verify the rendered page in the GitHub Wiki.

The GitHub Wiki does not automatically sync with `docs/wiki/`; publishing is a
separate Git operation. Never copy `.env`, SQLite databases, vector stores,
API keys, or other generated/private files into the Wiki repository. Avoid
force-pushes; if a push is rejected, pull and reconcile the Wiki history.

## Troubleshooting

- **Wiki URL is not found:** confirm the Wiki feature is enabled, then save the
  first page using GitHub's Wiki UI before cloning the Wiki remote.
- **Repository not found during clone:** confirm GitHub login and SSH/HTTPS
  access, and make sure the Wiki has been initialized by saving its first page.
- **Non-fast-forward push:** run `git pull --ff-only`, review any concurrent
  edits, then commit and push. Do not overwrite another editor's Wiki changes.

See [Development Workflow](wiki/Development-Workflow.md) for the shorter
developer overview.
