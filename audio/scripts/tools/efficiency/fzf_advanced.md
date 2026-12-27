---
title: "FZF Mastery: The Interactive Glue"
---

Substrate. Dev Tools, Living in the Terminal. FZF Mastery: The Interactive Glue.

[pause 1]

fzf is best known for fuzzy history search on Ctrl r, but that binding is one application of a more general tool: an interactive filter that sits in the middle of a pipeline. Any list goes in, the chosen line comes out.

fzf reads lines on standard input, narrows them as you type, and prints the selection, so it combines with any command that produces a list and any command that acts on one. This page covers installation and shell integration, the one-filter model, safe one-liners, platform scenarios, and the preview, multi-select and key-binding features.

## Installation.

Install the binary, then enable its shell integration, which provides the Ctrl r (history), Ctrl t (file) and Alt c (directory) key bindings:

The page covers this for Linux, macOS, and Windows.

For Linux, the commands are on the page.

Now, for macOS.

Brew install fzf.

For Windows, the commands are on the page.

Then add one line to the shell's startup file (fzf 0.48 and later):

The command is on the page.

Older distribution packages lack these flags (Ubuntu 24.04 ships fzf 0.44); apt show fzf names the key-bindings script to source instead, under slash usr slash share slash doc slash fzf slash examples. The examples below also use fd and bat, which Debian and Ubuntu install as fdfind and batcat.

## The Core Concept: One Filter, Many Lists.

The same primitive sits in front of almost any list you'd otherwise scroll through by hand:

In the figure: fzf as a hub. Any list on standard input, such as file names, the process list, git branches or pod names, flows into one fuzzy filter: type a few letters and pick. The selection is piped onward to an action: open in editor, kill the selected process, check out the branch, or tail the pod's logs.

Every alias and scenario below is the same shape: pipe a list in, get one selection out, hand it to the next command.

## Quick Start: The One-Liners.

Three shell functions show the pattern. Each does nothing if the picker is canceled with Esc:

dash dash header lines 1 keeps the ps column header pinned and unselectable. xargs dash R runs nothing if nothing was selected. Plain kill sends SIGTERM; reach for kill -9 only when a process ignores it.

the expression on the page lists bare branch names. Plain git branch prefixes the current branch with star, which would be passed to git as an argument.

## Why FZF Matters for Platform Work.

Platform work means acting on resources with long, generated names (pods, containers, branches, files) spread across many namespaces. fzf replaces copying a name from one command's output into the next with picking it from a list.

## Common Scenarios.

The same shape works for clusters, containers and data:

There are three to cover here: Interactive Pod Logs, Cleaning Up Containers, and Searching JSON with fzf.

First: Interactive Pod Logs.

Pick a pod from the current namespace and follow its logs:

The code is on the page.

Next: Cleaning Up Containers.

Select several stopped containers and remove them in one go (the command is identical with podman):

The code is on the page.

Listing only exited containers, and using docker rm without dash F, means a running container can't be removed by a stray Tab.

Last: Searching JSON with fzf.

Pick a top-level key from a large JSON file and print its value (requires jq):

The code is on the page.

jk config dot json previews each key's value as you move through the list. Passing the key with dash dash arg keeps names like log-level, which jq would read as subtraction in dot log-level, working.

## Advanced FZF Features.

Three flags turn a basic selector into a real interface:

The Preview Window.

It shows the contents of a file or the details of a resource before selection, instead of guessing from the name alone.

Multi-Select (dash M).

Tab marks several items, and Enter returns all of them, for bulk operations on a batch of files or services.

dash dash print0 and xargs -0 separate the selections with null bytes, so file names containing spaces arrive intact; dash dash stops a name starting with dash being read as an option.

Custom Bindings.

Keys bound inside fzf act on the highlighted item without leaving the selector.

## Key Takeaways.

Here are seven features and, for each one, the flag and the purpose.

Multi-select: flag, dash M or dash dash multi; purpose, Select multiple items with Tab.

Preview: flag, dash dash preview cmd; purpose, Run a command on the current item.

Prompt: flag, dash dash prompt text; purpose, Change the input prompt.

Header: flag, dash dash header text; purpose, Add a static header at the top.

Exact Match: flag, dash E; purpose, Use exact matching instead of fuzzy.

Header lines: flag, dash dash header lines N; purpose, Pin the first N input lines (column headers).

Safe hand-off: flag, xargs dash R, dash dash print0; purpose, Do nothing on cancel; keep names with spaces intact.
