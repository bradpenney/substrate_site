---
title: "Git Workflows for Infrastructure"
---

Substrate. Dev Tools, Git and GitHub. Git Workflows for Infrastructure.

[pause 1]

A change to a Kubernetes manifest sits on a feature branch while a colleague merges a change to the same file into main. The result is a merge conflict in a 500-line YAML file that, resolved carelessly, still parses and deploys the wrong thing. A workflow decides whether that's caught in review or in production.

On platform teams, Git coordinates changes to live environments, not just source code. This page covers the feature-branch workflow for infrastructure as code (IaC), the protections that make it enforceable rather than a convention, validating YAML after a conflict, and reverting safely under pressure. It assumes Git itself (commits, branches, remotes) is comfortable; Git Basics covers that, and Git Collaboration covers pulling, pushing and conflicts.

## The Feature Branch Workflow (IaC Edition).

Feature branches are a widely used pattern for infrastructure changes: every change gets peer review and automated testing (continuous integration, CI) before it reaches production. The main alternative, trunk-based development, has everyone commit small changes to main (or branches that live a day or less) behind strong automated checks; it suits teams with mature CI, and the review steps below apply to it too.

In the figure: The feature branch workflow for infrastructure. A branch, feature slash fix-lb-rule, is created from main with git checkout dash B and collects commits. A pull request shows the plan for peer review; on approval it merges to main, and CD applies it to production. The plan is reviewed in the PR; only a merge to main can apply it.

## Quick Start: The 5-Step Workflow.

Five steps take a change from an up-to-date main to a pull request:

Sync: git switch main double ampersand git pull dash dash ff only (fast-forward only: local main never has commits of its own). Branch: git switch dash C feat slash add-logging. Work: Make changes, git add, and the expression on the page. Update: git fetch origin double ampersand git rebase origin slash main (replay the branch on the latest main).

Push: git push dash U origin feat slash add-logging and open a pull request. After rebasing a branch that's already pushed, use git push dash dash force with lease, which refuses if someone else pushed to it.

## Why Workflows Matter for Platform Work.

A bad workflow in application development might delay a feature. In platform engineering, the same mistake can change a load balancer, a firewall rule, or a whole cluster at once, so the workflow is where changes get checked before they reach shared infrastructure.

## Common Scenarios.

Three practices come up on every infrastructure team:

There are three to cover here: Resolving YAML Conflicts, Linear History with Rebasing, and Atomic Infrastructure Commits.

First: Resolving YAML Conflicts.

YAML is indentation-sensitive. When Git shows a conflict, it can be hard to see where the indentation broke, and a resolution can be valid YAML that means something different.

Use a visual merge tool or an editor's conflict resolution view. git diff dash dash check reports any conflict markers (less than less than less than less than less than less than less than) left behind. yq. config dot yaml greater than slash dev slash null confirms the file still parses as YAML (yq exits non-zero if not).

For Kubernetes manifests, a schema validator such as kubeconform catches a field indented under the wrong parent, which parses fine but isn't a valid resource. Then read the resolved section in the diff: the checks prove it's well-formed, not that it's the intended change.

Next: Linear History with Rebasing.

Many platform teams prefer rebase over merge for updating feature branches. It keeps the history linear, which makes it easier to see when a specific infrastructure change was introduced.

git fetch origin double ampersand git rebase origin slash main replays the branch's commits on top of the latest main (rebasing onto a local main that hasn't been pulled uses a stale base). It avoids Merge branch 'main' into feature commits in the log. Rebase only branches you own: rebasing rewrites commits, and a teammate building on the old ones has to recover by hand.

Last: Atomic Infrastructure Commits.

Each commit should represent a single, logical change to the infrastructure.

Bad: git commit dash M updated stuff (Changes firewall, DNS, and IAM in one go). Good: the expression on the page (focused, and easy to revert on its own).

## Core Workflow Patterns.

Three habits separate a workflow that scales to a team from one that only works solo:

Pull Request (PR) Culture.

For infrastructure, the PR reviews the effect as well as the code. Including the terraform plan or kustomize build output shows reviewers what will change in production, not just the text diff.

Read the plan before posting it: Terraform redacts only values marked sensitive, so a plan can contain passwords, keys or internal addresses, and anyone who can read the PR can read them. Many teams have CI post the plan instead, with output masking configured. GitHub CLI (gh) covers gh pr create in more depth.

Protected Branches.

The workflow only holds if main can't be changed outside it. Branch protection is a repository setting, off by default, that blocks direct pushes and requires approvals and passing CI before a merge; it can also require signed commits, so every change on main is cryptographically tied to its author (git config commit dot gpgsign true, with a GPG or SSH signing key).

Classic branch protection. A 404 (Branch not protected) means none is configured; reading it needs admin access to the repository.

Repository rulesets, the newer mechanism. An empty list square brackets means no ruleset applies; main is protected if either command shows rules.

Revert Strategy.

If an infrastructure change causes an incident, the fastest way back is often git revert, not a hand-rolled fix. Practice it before it's needed under pressure.

The revert goes through a pull request like any other change; branch protection usually allows a fast-tracked review, and the CI checks still run.

revert creates a new commit that undoes the change; the bad commit stays in history, which is what an incident review needs.

## Key Takeaways.

Here are seven actions and, for each one, the command or strategy.

Syncing main: git switch main double ampersand git pull dash dash ff only.

Branching: git switch dash C type slash description.

Updating a branch: git fetch origin double ampersand git rebase origin slash main.

Cleaning: git commit dash dash amend (for fixups, before pushing).

Validating: git diff dash dash check, yq dot less than file greater than, kubeconform.

Protecting main: Branch protection or rulesets: reviews, CI, signed commits.

Undoing: git revert, through a pull request.
