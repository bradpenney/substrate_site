---
title: "GitHub CLI (gh): Workflow Automation"
heading: "GitHub CLI (gh): Workflow Automation"
description: "Manage pull requests, watch CI, and query the GitHub API from the shell with gh: scriptable, pipeable into jq, and authenticated with least privilege."
date: "2026-08-05 11:30"
level: Efficiency
---

Shipping a finished change through the browser means navigating to the repository, opening a pull request (PR) form, adding reviewers, then refreshing the Actions tab until CI finishes. **Every one of those steps has a terminal command.**

The GitHub CLI (`gh`) covers pull requests, GitHub Actions runs, and the full GitHub REST API from the shell, which also makes them scriptable. This page covers installation and authentication (including where the token lives and how much it can do), the create-watch-merge loop, common scenarios, and the three command groups that do most of the work.

## Installation

`gh` is packaged for every major platform:

::::tabs
:::tab[Linux]

```bash title="Install gh on Linux"
# Debian/Ubuntu: add GitHub's signed apt repository, then install
sudo mkdir -p -m 755 /etc/apt/keyrings
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
  | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null
sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
  | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update && sudo apt install gh

# Fedora (packaged in the distribution)
sudo dnf install gh
```

The Debian steps follow the [official Linux install guide](https://github.com/cli/cli/blob/trunk/docs/install_linux.md), which also covers RHEL and other distributions.
:::
:::tab[macOS]

```bash title="Install gh on macOS"
brew install gh
```
:::
:::tab[Windows]

```bash title="Install gh on Windows"
choco install gh
# or
winget install --id GitHub.cli
```
:::
::::

Then authenticate once with `gh auth login`, the first step of Quick Start below. The browser flow stores the token in the system credential store (macOS Keychain, Windows Credential Manager, or a Secret Service keyring on Linux), falling back to a plain-text file when none is available; `gh auth status` shows which, and the scopes the token holds. For a token pasted in or used in CI, grant the least it needs: a [fine-grained personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) limited to specific repositories, passed through the `GH_TOKEN` environment variable.

## Quick Start: Get Productive in 3 Minutes

Four commands cover a change from branch to merge:

1.  **Auth**: `gh auth login`
2.  **Create a PR**: `gh pr create --title "feat: add vpc logging" --body "Closes #123"`
3.  **Check CI**: `gh run watch` (follow the GitHub Actions run live)
4.  **Merge**: `gh pr merge --auto --squash` (merge once required reviews and checks pass)

Together they form a loop, with no browser tab required:

<figure>
<img src="/images/tools/github_cli/loop.svg" alt="The GitHub CLI loop: gh auth login, once per machine; gh pr create to open the pull request; gh run watch to follow CI live; gh pr merge to ship it; then back to gh pr create for the next change." loading="lazy">
<figcaption>Authenticate once, then loop: create, watch, merge.</figcaption>
</figure>

## Why GitHub CLI Matters for Platform Work

Platform teams often own dozens of repositories, and clicking through each one's PRs and Actions runs doesn't scale. `gh` turns those into commands that compose with scripts, aliases, [`jq`](/tools/essentials/jq_parsing_json/) and [`fzf`](/tools/efficiency/fzf_advanced/).

### Common Scenarios

Three routine tasks show the range:

::::tabs
:::tab[Tracking Deployments]

Instead of refreshing a browser tab, follow the deployment pipeline from the terminal:

```bash title="Watch Workflow"
gh run list --workflow deploy.yml --limit 5
gh run watch  # Pick a run in progress and follow its steps live
```
:::
:::tab[Mass PR Review]

Reviewing a batch of dependency updates from Dependabot:

```bash title="Review PRs"
gh pr list --app dependabot         # Open PRs from Dependabot
gh pr checkout 123                  # Check out the PR's branch locally to test
gh pr review --approve 123
```
:::
:::tab[Scripting GitHub]

`gh api` reaches the endpoints the built-in commands don't cover, returning JSON to filter with `jq`:

```bash title="Find Large Repos"
gh api --paginate /orgs/my-org/repos --jq '.[] | select(.size > 100000) | .name'
```

The API returns 30 results per page by default; without `--paginate`, the query silently checks only the first page. `--jq` applies the filter to each page as it arrives (`size` is in kilobytes, so this lists repositories over about 100 MB).
:::
::::

## Essential Commands

Three command groups cover nearly everything above:

:::grid

- **PR Management (`gh pr`)**

  **Why it matters:** Pull requests can be created, listed, viewed and merged without a mouse.

  ```bash title="Check a PR's Status and Diff"
  gh pr status        # (1)!
  gh pr diff 123       # (2)!
  ```

  1. Shows PRs relevant to you: created, review-requested, or assigned.
  2. Shows the actual code diff for PR #123, right in the terminal.

- **Actions Workflow (`gh run`)**

  **Why it matters:** It watches, reads and re-runs GitHub Actions runs (`gh workflow run` starts a new one), which makes failing pipelines quick to debug.

  ```bash title="Find and Read a Failed Run's Logs"
  gh run list --limit 5            # (1)!
  gh run view <run-id> --log-failed  # (2)!
  ```

  1. Recent runs, with status and run IDs.
  2. Only the log lines from failed steps; `--log` prints everything. Without a run ID, `gh` asks which run to show.

- **API Access (`gh api`)**

  **Why it matters:** It reaches the full GitHub REST API (and GraphQL) for anything the built-in commands don't cover, already authenticated with the `gh` token.

  ```bash title="Check Your Own Rate Limit"
  gh api rate_limit
  ```

:::

## Practice Problems

::::question[Practice Problem 1: Speeding Up Merges]{collapsed}

You've opened a PR and you know the CI will take 5 minutes. You don't want to wait around to click "Merge." What command can you run to tell GitHub to merge the PR as soon as the checks pass?

:::tip[Solution]{collapsed}

```bash title="Auto-Merge Once Checks Pass"
gh pr merge --auto --squash
```

The `--auto` flag enables auto-merge, which completes the merge once the required reviews and status checks pass. It needs auto-merge allowed in the repository settings, and branch protection with required checks on the target branch.
:::

::::

::::question[Practice Problem 2: Debugging Actions]{collapsed}

A GitHub Actions run failed, and you need the logs for the step that failed. How do you get them without the web interface?

:::tip[Solution]{collapsed}

```bash title="Read the Failed Steps' Logs"
gh run view <run-id> --log-failed
```

`--log-failed` prints only the failed steps' logs, prefixed with job and step names, so piping to `grep` narrows them further. Get the run ID from `gh run list`.
:::

::::

## Key Takeaways

| Command | Purpose |
|:--------|:--------|
| `gh pr create` | Open a new Pull Request |
| `gh run watch` | Monitor Actions in real-time |
| `gh pr checkout` | Pull a PR's branch locally |
| `gh repo clone` | Clone by `owner/repo`, using the configured protocol (SSH or HTTPS) |
| `gh run view --log-failed` | Only the failed steps' logs |
| `gh api --paginate` | Fetch every page, not just the first 30 results |
| `gh auth status` | Where the token is stored and which scopes it has |
| `gh alias set` | Create custom GitHub commands |

## What's Next

- **[Seeing API Traffic: curl -v and the Network Tab](/tools/essentials/web/inspecting_http_traffic/)** — the HTTP requests `gh api` makes for you, read on the wire with `curl -v`.
- **[FZF Mastery: The Interactive Glue](/tools/efficiency/fzf_advanced/)** — piping `gh pr list` or `gh run list` into an interactive picker.

## Further Reading

### Official Documentation

- [GitHub CLI Manual](https://cli.github.com/manual/) - Complete reference for every command.
- [Creating GitHub CLI extensions](https://docs.github.com/en/github-cli/github-cli/creating-github-cli-extensions) - Building your own `gh` subcommands.
- [Automatically merging a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/automatically-merging-a-pull-request) - The repository settings `--auto` depends on.

### Related Tools & Alternatives

- [glab](https://gitlab.com/gitlab-org/cli) - GitLab's official CLI, the equivalent for GitLab.
- [Octokit](https://github.com/octokit) - Official GitHub SDKs for building deeper integrations.

### Deep Dives

- [Seeing API Traffic: curl -v and the Network Tab](/tools/essentials/web/inspecting_http_traffic/) - The request/response anatomy `gh` automates underneath.
