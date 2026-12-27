---
title: "Git Collaboration - Working with Remote Repositories"
---

Substrate. Dev Tools, Git and GitHub. Git Collaboration, Working with Remote Repositories.

[pause 1]

On a platform team, the first request is often a repository link and a task: Clone the monitoring scripts repo and add a disk space check. That raises three practical questions: where the code goes, how to work on it without disturbing anyone, and how changes get back to the team.

Team scripts and infrastructure code live on shared hosts (GitHub, GitLab, Bitbucket), not on one laptop. This page builds on Git Basics: it explains remote repositories, the clone or pull or push cycle, a branch-based daily workflow, and how to recover when a pull conflicts or a push goes wrong.

## What Are Remote Repositories?

A remote repository is a copy of the project hosted on a server (GitHub, GitLab, an internal Git server) that the team treats as the shared source of truth.

Why remote repositories matter for platform engineers:

Collaboration: multiple people can work on the same scripts and infrastructure code. Backup: the code exists on a server, not just one laptop. Code review: teammates can review changes before they reach production. CI CD (continuous integration and delivery): automated testing and deployment on every push.

Audit trail: complete history of who changed what and when.

The workflow:

In the figure: The remote loop. A remote repository on Git Hub or Git Lab is the shared copy. git clone, once, and git pull, daily, bring it down to your local copy; git add and git commit turn your edits into local commits; git push sends them back up to the remote.

## Getting Started: Two Common Scenarios.

Platform engineers encounter two main scenarios with remote repositories:

There are two to cover here: Joining an Existing Project and Sharing Your Own Scripts.

First: Joining an Existing Project.

The situation: Your team already has a repository with scripts or configs. You need to get the code and start contributing.

What you do: Clone the repository to get a local copy.

Downloads the entire repository including all history.

Cd ops-scripts. Navigate into the cloned directory.

Ls dash L eh. See all the files: a complete working copy.

clone creates a new directory with the repository name. You get everything: files, history, branches.

Second: Sharing Your Own Scripts.

The situation: You've been working on scripts locally (using Git Basics). Now you want to share them with your team.

What you do: Create a remote repository and push your local work to it.

Link your local repo to the remote repository.

Git branch dash capital M main. Ensure your branch is named main (modern convention).

Git push dash U origin main. Push your code and set upstream tracking (initial push only; see the warning below).

A warning: After This Initial Push.

Pushing straight to main is only for this one-time setup of a new repository. Once teammates join, always work on branches and merge to main through pull requests (see the Daily Collaboration Workflow section below).

## Understanding Clone, Pull, and Push.

Three commands control collaboration:

The page has a table here of three commands. For each one, it gives the direction, what it does, and when you use it.

## Setting Up Remote Repositories.

The exact steps depend on where your team hosts its Git server, but only the web page for creating the repository changes. The git remote add and git push dash U commands are the same everywhere.

There are three to cover here: GitHub, GitLab, and Company Git Server.

First: GitHub.

Step 1: Create repository on GitHub.

Go to github.com and click New repository. Name it (for example, ops-scripts). Choose public or private. Don't initialize with README (you already have local commits). Click Create repository.

Step 2: Link your local repository.

SSH versus HTTPS: SSH URLs (git github dot com,) authenticate with an SSH key. HTTPS URLs authenticate with a personal access token (GitHub no longer accepts account passwords for Git), which a credential helper stores so it isn't requested on every push.

Next: GitLab.

Step 1: Create project on GitLab.

Go to gitlab.com and click New project. Choose Create blank project. Name it and set visibility (public or private). Uncheck Initialize repository with a README. Click Create project.

Step 2: Link your local repository.

Last: Company Git Server.

Your company likely has:

GitHub Enterprise (self-hosted GitHub). Self-hosted GitLab. Bitbucket Data Center. Azure DevOps Repos.

The process is the same:

The code is on the page.

Ask your team: What's the Git server URL? Do you need VPN access? Are there naming conventions?

## Daily Collaboration Workflow.

Team collaboration with Git follows a rhythm: sync main, create branch, work, commit, push branch, then review and merge:

In the figure: The daily collaboration cycle in seven steps around a loop: 1, sync main with git pull origin main; 2, create your branch with git checkout dash B feature slash name; 3, work and commit with git add and git commit; 4, push your branch with git push origin feature slash name; 5, open a pull request on Git Hub or Git Lab; 6, code review by teammates; 7, merge to main once approved. Then sync main again and start the next change.

A warning: Never Commit Directly to Main.

On a shared repository, all changes reach main through pull requests, and branch protection enforces it: a repository setting (on GitHub and GitLab alike) that rejects direct pushes and can require reviews and passing checks. It isn't on by default; someone has to configure it.

## Morning: Start with a Clean Sync.

Before you touch any code, get the latest changes from your team and create a branch for your work.

Git checkout main. Switch to main branch.

Git pull origin main. Get latest changes from the team.

Git checkout dash B feature slash disk-monitoring. Create a new branch for your work (branch names often use feature, fix, or chore prefixes).

What happens: git pull is git fetch (download new commits) followed by integrating them into the current branch. When local main has no commits of its own, which is the point of never committing to it, the integration is a fast-forward: Git just moves the branch pointer ahead. A typical pull looks like this (Git 2.56):

The page shows it.

A teammate changed five lines of backup dot sh (five lines removed, five added).

If local and remote both have new commits, the branches have diverged, and current Git refuses to guess: it stops with You have divergent branches and need to specify how to reconcile them. The choice is a setting, made once: git config dash dash global pull dot ff only refuses anything but a fast-forward (the safe default for main), pull dot rebase true replays local commits on top of the remote ones, and pull dot rebase false creates a merge commit.

## During the Day: Work on Your Branch.

On a branch of its own (feature slash disk-monitoring), work can be committed freely without affecting the team's main branch.

Git branch. Shows which branch you're on (should show star feature slash disk-monitoring).

Git status. Use the same review workflow from Git Basics: status, diff, add, commit.

Tip for teams: Commit more frequently than you would solo. Small, focused commits (Add monitoring function to Add threshold logic, then Add alerts) are easier for teammates to review than one giant Add disk monitoring commit.

## End of Day: Push Your Branch.

When you're ready to share your work, push your branch to the remote repository. Your teammates can then review it via a pull request before it gets merged to main.

Git push dash U origin feature slash disk-monitoring. Pushes your branch to the remote repository; dash U sets up tracking so future pushes can use just git push.

What happens next: After pushing your branch:

Open a pull request on GitHub or GitLab or and so on. Teammates review your code. Once approved, the PR gets merged to main. You delete your branch and start a new one for the next task.

Pushing the branch is the first step toward getting code into main; the GitHub CLI page covers opening and reviewing pull requests from the terminal.

## The Complete Daily Rhythm.

The full workflow fits on one screen:

The code is on the page.

Key habits:

Always work on a branch: main changes only through pull requests. Sync main before creating a branch: start with the latest code. Commit often: small, focused commits are easier to review. Push your branch regularly: it backs up work to the remote. Write clear commit messages: reviewers read them first.

## Common Collaboration Patterns.

Beyond the daily rhythm above, four situations come up often enough that the exact commands are worth having ready instead of reconstructing them mid-incident:

There are four to cover here: The Morning Sync, Checking Who Changed What, Checking Remote Status, and Getting Specific Versions.

First: The Morning Sync.

Start every day with git pull:

The code is on the page.

Why this matters: It prevents working on outdated code, and shows straight away whether teammates changed files you're about to edit.

Next: Checking Who Changed What.

Someone broke the deployment script. Who was it? Use the git log and git blame commands from Git Basics, but now for team investigation:

The code is on the page.

Next: Checking Remote Status.

Am I ahead or behind the team?

Git fetch origin. Updates remote tracking info (doesn't change your files).

Git status. Shows if you're ahead or behind or diverged from origin or main.

Last: Getting Specific Versions.

Need the version from last week for rollback?

Git log dash dash oneline. Find the commit hash from last week.

Replace the working copy of deploy dot sh with that commit's version (overwriting any uncommitted edits to it); git checkout abc1234 dash dash deploy dot sh is the older equivalent, which also stages it.

Git diff deploy dot sh. See what differs between that version and the current commit; commit it to make the rollback official.

## Understanding Remote Tracking.

When you clone or push with dash U, Git sets up remote tracking:

Git remote dash V. Shows all remote repositories linked to your local repo.

Git branch dash V V. Shows which remote branch your local branch tracks.

What dash U does in git push dash U origin main:

Sets origin slash main as the upstream for your local main branch. After this, you can use just git push instead of git push origin main. Git knows where to push and pull from automatically.

## Avoiding Common Mistakes.

Three habits prevent most why is my push rejected and how do I undo this moments once a team is involved:

Don't Push Broken Code.

The problem: Pushing code that doesn't work wastes reviewers' time and CI runs.

The solution: Test locally before pushing, and let CI repeat the checks on every push.

Don't Push Secrets.

Setup: Git Basics covers dot gitignore; set it up before the first push. Note that dot gitignore doesn't untrack a file that's already committed.

Pre-push check: review what's leaving, and let a scanner look for credentials:

The command is on the page.

A dedicated scanner such as gitleaks (or TruffleHog) knows hundreds of credential formats that a grep for password misses; run it automatically from a pre-commit hook so nobody has to remember.

If you pushed a secret: rotate the credential immediately. Once in remote history, deleting it doesn't help: anyone may already have pulled it.

Integrate Before Pushing.

The problem: If the remote branch has commits the local one doesn't (a teammate pushed to it, or the branch was pushed from another machine), Git rejects the push rather than discard them.

After rebasing a branch that was already pushed, its history differs from the remote copy, and the push needs git push dash dash force with lease: unlike dash dash force, it refuses if the remote branch moved since you last fetched, so it can't overwrite a teammate's work. Never force-push main.

## When Things Go Wrong.

Scenario: I pulled and now there are conflicts.

What this means: both sides changed the same or adjacent lines of the same file since they diverged, so Git can't tell which version to keep. Changes to different parts of a file, or to different files, merge automatically.

Resolution:

Open the file: Git marks each conflict with less than less than less than less than less than less than less than, equals equals equals equals equals equals equals, greater than greater than greater than greater than greater than greater than greater than. Edit to keep the correct version (yours, theirs, or a combination).

Remove the conflict markers. git add monitoring dot sh. git commit (Git pre-fills a merge message), or git rebase dash dash continue if the pull was a rebase. git push.

Git Workflows for Infrastructure covers the extra validation a conflict in YAML or other configuration needs before it's safe to merge.

Scenario: I pushed and realized I made a mistake.

Both safe options add a commit instead of rewriting history, so nothing breaks for teammates who already pulled.

Option 1: Fix it with a new commit (usual choice).

Option 2: Revert the commit (creates an inverse commit).

Don't rewrite pushed shared history with git push dash dash force: it replaces the remote branch with yours and silently drops anyone else's commits. On your own feature branch, after a rebase, use git push dash dash force with lease, which refuses if the remote moved unexpectedly.

## Key Takeaways.

Here are nine concepts and, for each one, the command and when to use.

Clone: command, git clone url; when to use, First time getting a repository.

Branch: command, git checkout dash B feature slash name; when to use, Create branch for your work.

Pull: command, git pull origin main; when to use, Sync main with team's latest changes.

Push: command, git push origin feature slash name; when to use, Share your branch with team.

Remote: command, git remote dash V; when to use, See configured remote repositories.

Fetch: command, git fetch origin; when to use, Update remote tracking (doesn't change files).

Divergent pull: command, pull dot ff only or pull dot rebase true; when to use, Decide once how git pull integrates.

Safe force-push: command, git push dash dash force with lease; when to use, Only on your own branch, after a rebase.

Status: command, git status; when to use, Check if ahead or behind remote.
