---
title: "GitHub CLI (gh): Workflow Automation"
---

Substrate. Dev Tools, Git and GitHub. GitHub CLI (gh): Workflow Automation.

[pause 1]

Shipping a finished change through the browser means navigating to the repository, opening a pull request (PR) form, adding reviewers, then refreshing the Actions tab until CI finishes. Every one of those steps has a terminal command.

The GitHub CLI (gh) covers pull requests, GitHub Actions runs, and the full GitHub REST API from the shell, which also makes them scriptable. This page covers installation and authentication (including where the token lives and how much it can do), the create-watch-merge loop, common scenarios, and the three command groups that do most of the work.

## Installation.

gh is packaged for every major platform:

The page covers this for Linux, macOS, and Windows.

Now, for Linux.

The Debian steps follow the official Linux install guide, which also covers RHEL and other distributions.

Now, for macOS.

Brew install gh.

For Windows, the commands are on the page.

Then authenticate once with gh auth login, the first step of Quick Start below. The browser flow stores the token in the system credential store (macOS Keychain, Windows Credential Manager, or a Secret Service keyring on Linux), falling back to a plain-text file when none is available; gh auth status shows which, and the scopes the token holds. For a token pasted in or used in CI, grant the least it needs: a fine-grained personal access token limited to specific repositories, passed through the GH TOKEN environment variable.

## Quick Start: Get Productive in 3 Minutes.

Four commands cover a change from branch to merge:

Auth: gh auth login. Create a PR: the expression on the page. Check CI: gh run watch (follow the GitHub Actions run live). Merge: gh pr merge dash dash auto dash dash squash (merge once required reviews and checks pass).

Together they form a loop, with no browser tab required:

In the figure: The Git Hub CLI loop: gh auth login, once per machine; gh pr create to open the pull request; gh run watch to follow CI live; gh pr merge to ship it; then back to gh pr create for the next change.

## Why GitHub CLI Matters for Platform Work.

Platform teams often own dozens of repositories, and clicking through each one's PRs and Actions runs doesn't scale. gh turns those into commands that compose with scripts, aliases, jq and fzf.

## Common Scenarios.

Three routine tasks show the range:

There are three to cover here: Tracking Deployments, Mass PR Review, and Scripting GitHub.

First: Tracking Deployments.

Instead of refreshing a browser tab, follow the deployment pipeline from the terminal:

The command is on the page.

Next: Mass PR Review.

Reviewing a batch of dependency updates from Dependabot:

The code is on the page.

Last: Scripting GitHub.

gh api reaches the endpoints the built-in commands don't cover, returning JSON to filter with jq:

The command is on the page.

The API returns 30 results per page by default; without dash dash paginate, the query silently checks only the first page. dash dash jq applies the filter to each page as it arrives (size is in kilobytes, so this lists repositories over about 100 megabytes).

## Essential Commands.

Three command groups cover nearly everything above:

PR Management (gh pr).

Pull requests can be created, listed, viewed and merged without a mouse.

Gh pr status. Shows PRs relevant to you: created, review-requested, or assigned.

Gh pr diff 123. Shows the actual code diff for PR 123, right in the terminal.

Actions Workflow (gh run).

It watches, reads and re-runs GitHub Actions runs (gh workflow run starts a new one), which makes failing pipelines quick to debug.

Gh run list dash dash limit 5. Recent runs, with status and run IDs.

Only the log lines from failed steps; dash dash log prints everything. Without a run ID, gh asks which run to show.

API Access (gh api).

It reaches the full GitHub REST API (and GraphQL) for anything the built-in commands don't cover, already authenticated with the gh token.

Gh api rate limit.

## Key Takeaways.

Here are eight commands and, for each one, the purpose.

gh pr create: Open a new Pull Request.

gh run watch: Monitor Actions in real-time.

gh pr checkout: Pull a PR's branch locally.

gh repo clone: Clone by owner slash repo, using the configured protocol (SSH or HTTPS).

gh run view dash dash log failed: Only the failed steps' logs.

gh api dash dash paginate: Fetch every page, not just the first 30 results.

gh auth status: Where the token is stored and which scopes it has.

gh alias set: Create custom GitHub commands.
