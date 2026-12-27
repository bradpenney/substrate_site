---
title: "Run This Everywhere"
---

Substrate. Python, Useful First Scripts. Run This Everywhere.

[pause 1]

A deploy isn't done until the service is confirmed healthy on every app server. The same shape of task comes up constantly: check disk space on every node before a storage migration, or verify that a new config file landed on every host.

In bash, the loop is easy. The hard part is what happens when one server fails, times out, or is unreachable, and the report has to say which one. This page builds a Secure Shell (SSH) fleet check that can't hang, reads its inventory from a file, collects per-server output, and then runs in parallel.

## The Bash Loop and Its Gaps.

The bash version is three lines:

The code is on the page.

This runs the command on each server. What it doesn't do well:

Collecting which servers passed and which failed. Handling SSH timeouts without hanging, or a password prompt that waits forever. Producing a summary you can act on. Exiting with a useful code for a pipeline.

You end up grepping through interleaved stdout, or writing to temp files, or losing track of which output came from which host.

## The Python Version.

The Python version wraps each SSH call so that every way it can go wrong becomes a result instead of a hang:

Note one. Batch Mode equals yes makes SSH fail immediately instead of prompting. Without it, a host that wants a password or a passphrase leaves the script waiting at a prompt nobody will answer. Automation should authenticate with keys loaded in ssh-agent (or a dedicated, restricted automation key), never a password.

Note two. Strict Host Key Checking equals accept-new trusts a host's key the first time you connect but refuses to connect if a known host's key ever changes: a changed key is the signature of a machine-in-the-middle. Never use equals no, which silently accepts changed keys too and erases that protection. The strongest option for fleet tooling is a known hosts file distributed by your configuration management; accept-new is the acceptable automation baseline.

Note three. timeout equals cmd timeout is the Python-level timeout on the whole subprocess dot run call: if SSH connects but the remote command hangs, this catches it. Connect Timeout only covers the connection.

Note four. systemctl is-active dash dash quiet reports through its exit status and prints nothing, so a failure with no error text would otherwise show an empty reason.

Exit status 3 is systemctl saying the unit isn't active. An unreachable host would report SSH's own message instead (for example Permission denied publickey.), and a hung one no result within 10s.

## Reading the Server List From a File.

Hardcoding servers in the script is fine for one-off tasks. For anything you run regularly, keep the list in a file:

The page shows it.

Skip blank lines and lines starting with hash. This lets you comment out servers temporarily in the inventory file without editing the script.

## Collecting Per-Server Output.

Sometimes the output from each server matters, not just pass or fail. The same check server function returns it:

df dash dash output pcent slash prints a header and the percentage used on the root filesystem, nothing else, which keeps the output simple to parse. dash dash output is a GNU coreutils option, so it's on every mainstream Linux distribution but not on macOS or BSD.

Bash can produce this output. Python lets you sort it, flag the worst offenders, and format it clearly, without awk and sort pipelines.

## Adding Parallelism for Large Fleets.

The sequential version waits for each server before moving to the next. For 15 servers that's fine. For 150, with one unreachable host costing up to 10 seconds each, it's slow. Python's concurrent dot futures runs checks in parallel without you managing threads yourself:

In the figure: Checking three servers, app-01, app-02 and app-03, with illustrative timings. Sequentially, each check waits for the one before, and the total is the sum. With a Thread Pool Executor of max workers equals 10, all three run at once and the fleet finishes when the slowest server does: app-02 passes and is collected first, app-01 passes second, and app-03 fails third. as completed) hands results back in finishing order, then the summary prints.

The block below replaces everything after command equals, in fleet check dot py's main section, and reuses check server unchanged:

Note one. max workers equals 10 runs up to 10 SSH connections at once. Set it based on your network and the load you're comfortable putting on your servers and your SSH jump hosts. Don't set it to 500.

Note two. The dictionary maps each pending result (a future) back to its server, so the loop knows which host each answer belongs to.

Note three. as completed hands results back in the order they finish, so fast servers print immediately instead of waiting behind a slow one.

Note four. Results arrive in finishing order, so sort the failure list before printing it; the report then reads the same on every run. The pass and fail lists and the exit code are exactly what the sequential version produced.

Against five servers, one of which hangs, the parallel run takes as long as the slowest server (here the 10-second timeout) instead of the sum of all five.

bash lets you run the same command on every server. Python lets you know what happened on each.

## Quick Recap.

Here are six concepts and, for each one, what it does.

the expression on the page: Run a command and capture stdout or stderr.

dash O Batch Mode equals yes: SSH fails instead of waiting at a password prompt.

timeout equals N in subprocess dot run: Kill the process if it hangs longer than N seconds.

result dot returncode: 0 equals success, non-zero equals failure.

List comprehension with if: Filter blank lines from inventory file.

Thread Pool Executor plus as completed: Run checks in parallel; results arrive in finishing order.
