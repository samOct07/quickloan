# Development Workflow

There are two Git repositories involved in documentation:

1. The main project repo (`quickloan.git`) contains code, tests, PRD, and the
   version-controlled Wiki source files under `docs/wiki/`.
2. The GitHub Wiki repo (`quickloan.wiki.git`) contains the pages displayed in
   the repository's Wiki tab, including `_Sidebar.md` for custom navigation. It
   has a separate history and remote.

Edit the `docs/wiki/` source pages in the main repository first, so changes are
reviewed and preserved with the project. Publish those Markdown pages to the
Wiki repository separately. Detailed initialization and copy/push commands
are in `docs/wiki-git-workflow.md` in the main repository.

## Main project Git workflow

From a clone of the main project:

```bash
git switch main
git pull --ff-only
git switch -c docs/update-wiki-topic
# Edit docs/wiki/*.md and/or project files.
git diff --check
python -m pytest
git add docs/wiki
git commit -m "Update QuickLoan wiki source"
git push -u origin docs/update-wiki-topic
```

Open a pull request to merge changes to the main branch. For a solo change
directly on `main`, review the staged diff before committing and push only
after tests pass.

## Publish Wiki pages

After the Wiki has been initialized on GitHub, clone its Git remote separately.
The `*.md` copy and add commands include `_Sidebar.md`:

```bash
git clone git@github.com:samOct07/quickloan.wiki.git ../quickloan-wiki
cp docs/wiki/*.md ../quickloan-wiki/
cd ../quickloan-wiki
git status
git add '*.md'
git commit -m "Update QuickLoan wiki"
git push origin master
```

If the Wiki remote uses `main` instead of `master`, push to its current default
branch (`git branch --show-current`). Confirm the branch before pushing.

Do not copy `.env`, databases, vector stores, or other generated files into the
Wiki repository. Only publish Markdown pages. Never force-push the Wiki; pull
and reconcile remote edits before publishing if Git reports a non-fast-forward
update.
