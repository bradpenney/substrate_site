---
title: "Git Basics - Your First Repository"
---

Substrate. Dev Tools, Git and GitHub. Git Basics, Your First Repository.

[pause 1]

Operational scripts without version control drift into backup dot sh, backup v2 dot sh, and backup FINAL USE THIS ONE dot sh, until someone runs the wrong one in production and an hour goes into working out which version was actually deployed. Version control ends that.

The same holds for Bash scripts, Python automation, and infrastructure as code (IaC: Terraform, Ansible, Kubernetes manifests): every change gets an author, a date, a reason, and a way back. This page installs Git, creates a first repository, explains the three states a change moves through, covers the everyday undo and history commands, and closes with the mistakes worth preventing, starting with committed secrets.

## What Git Is (And Why You Need It).

Git is a distributed version control system. In plain English: it tracks every change you make to your files, who made it, when, and why. Think of it as an unlimited undo button combined with a time machine for your code.

Under the hood, Git manages these changes as a Directed Acyclic Graph (DAG) of commits. Each commit points to its parent(s) and is identified by a hash of its contents, so history is tamper-evident: change an old commit and every later hash changes. Committed work is hard to lose; uncommitted work is not, as the undo section below shows. Trees in the Computer Science section covers the structure (a commit's file snapshot is a tree; the history is a DAG).

For platform engineers, Git solves real problems:

No more file versioning chaos: One file, complete history, no script v2 final dot sh sprawl. Collaboration without overwriting: Multiple people can work on the same scripts, and Git flags genuine conflicts instead of silently keeping the last save. Audit trail: Know exactly who changed what configuration and when (critical for compliance and incident response).

Safe experimentation: Try changes in isolation, roll back if they break production. Sharing and backup: Your code lives on remote servers (GitHub, GitLab), not just your laptop.

## Quick Start: Your First Repository.

The fastest way in is to put one existing script under version control.

## Installation.

Git is in every major package manager; this page assumes Git 2.23 or later (for git restore), so check with git dash dash version.

## Configure Git (One-Time Setup).

Git needs to know who you are so it can attribute changes correctly:

Git config dash dash global user dot name Your Name. Your name appears in commit history; use your real name for professional work.

Your email links commits to your GitHub or GitLab account.

## Create Your First Repository.

With identity set, an existing script goes under version control in four commands:

Cd home slash scripts. Navigate to your scripts directory.

Git init dash B main. Initialize Git: creates a dot git folder to track history. dash B main names the first branch; without it, Git uses init dot default Branch from your config, or master with a hint if that's unset (set it once with git config dash dash global init dot default Branch main).

Git add backup dot sh. Stage the file: tell Git to include it in the next commit.

Commit: save a snapshot with a descriptive message.

The script is now version controlled, with one commit of history.

## Understanding What Just Happened: The Three States.

That took git add and then git commit: why two commands instead of one save?

Git moves changes through three distinct states, which gives precise control over what gets saved and when. The extra step is what lets related changes be staged together, reviewed before committing, and kept in a clean history.

What you just did:

git add backup dot sh: moved the file from Modified to Staged (marked it for inclusion). git commit: moved it from Staged to Committed (saved in history).

Each state has its own command and its own purpose:

In the figure: The three states of a change in Git. Modified: changes you made in the working directory. git add moves them to Staged, in the staging area, ready to commit. git commit moves them to Committed, saved in the repository's history. git checkout brings a committed version back into the working directory.

Modified.

What it means: You've changed a file but haven't told Git about it yet.

Git status.

In your workflow: You're editing deploy dot sh and making changes locally.

Staged.

What it means: You've marked changes to be included in the next commit.

In your workflow: You've finished editing and you're ready to save a snapshot.

Committed.

What it means: Changes are saved in Git's history.

In your workflow: You can return to this version at any time, as long as a branch or tag still leads to it.

## Common Scenarios for Platform Engineers.

Three situations come up constantly: tracking scripts, undoing mistakes, and reading history.

Tracking Script Changes.

You maintain a collection of operational scripts. Version control them properly:

Why per-file staging matters: You might have test files, credentials, or temporary scripts you don't want to commit.

Undoing Mistakes.

Git has a safe undo for each stage, and one of them deletes work for good:

Git restore backup dot sh. Throw away local edits and go back to the staged version, or the last commit if nothing is staged. This is permanent: changes that were never staged or committed were never stored in Git, so nothing can bring them back (the same goes for git reset dash dash hard and git checkout dash dash file).

Git restore dash dash staged secret dot env. Remove the file from the staging area but keep your local changes.

Git commit dash dash amend dash M Better message. Replace the most recent commit (new message, or more files). Only do this before pushing: it rewrites the commit, and anyone who already pulled it will diverge.

Git reset dash dash soft HEAD 1. Uncommit but keep the changes staged: useful after committing too early, again before pushing.

Viewing History.

Who changed the firewall rules last Tuesday? Git knows:

Git log. Shows commit history with messages, authors, dates.

Git log dash P. Shows actual code changes in each commit.

Git blame firewall-rules dot sh. Line-by-line attribution, most useful with teammates (more in Git Collaboration).

Find commits mentioning firewall, useful during incident investigation.

## Avoiding Common Pitfalls.

Three habits prevent most early Git trouble. The first matters most, because a committed secret can't be fully undone:

Never Commit Secrets.

The problem: Credentials, API keys, and passwords in Git history are readable by everyone who ever clones the repository.

The prevention: Use dot gitignore to keep secret files from being tracked, and a secret scanner such as gitleaks in a pre-commit hook to catch the ones that slip through.

Why this matters: Once committed, a secret stays in history even if the file is deleted later, and dot gitignore doesn't untrack a file that's already committed (git rm dash dash cached file stops tracking it). If a secret was committed, rotate it first: revoke it and issue a new one, because it must be assumed copied. Rewriting history afterward with git filter-repo removes it from the repository, but not from existing clones, forks, or caches (GitHub's guide).

Write Meaningful Commit Messages.

The problem: Fixed stuff doesn't help anyone, including the author six months later.

The format: First line is a summary of about 50 characters, the convention Git's own tools are built around. The body explains why the change was made. (The feat prefix follows Conventional Commits, a convention some teams use.)

Use.gitignore Strategically.

The problem: Temporary files, logs, and build artifacts don't belong in version control.

Key insight: If it's generated, temporary, or secret, it doesn't belong in Git.

## Key Takeaways.

Repository: What It Means, A project tracked by Git (the dot git folder); Why It Matters, Your scripts or configs have complete history.

Modified: What It Means, Changed files in working directory; Why It Matters, Unsaved edits: git restore discards them for good.

Staged: What It Means, Files marked for the next commit; Why It Matters, Precise control over what gets saved.

Committed: What It Means, Saved in Git history; Why It Matters, A snapshot you can return to.

Committed secret: What It Means, Stays in history after deletion; Why It Matters, Rotate it first; then rewrite history with git filter-repo.

Remote: What It Means, Repository on GitHub or GitLab or etc; Why It Matters, Collaboration and backup.

Clone: What It Means, Download a repository copy; Why It Matters, Get teammates' code with full history.

Pull: What It Means, Get latest changes from remote; Why It Matters, Stay in sync with team.

Push: What It Means, Send your commits to remote; Why It Matters, Share your work with team.
