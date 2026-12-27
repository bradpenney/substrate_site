---
title: "Why Python (Not Just Bash)"
---

Substrate. Python, Getting Started. Why Python (Not Just Bash).

[pause 1]

A monitoring script that logs Health check failed and exits 1 doesn't tell the person on call why. It could have been a refused connection, an HTTP 500, or a timeout. The script knew when it ran the check, and it didn't say.

You can fix that in bash, but it's about the point where Python becomes easier. This article covers what bash does best, where it starts to cost you, the signs that it's time to switch, and what you get when you do.

## What Bash Is Good At.

Bash was built for one job: running commands and piping their output together. It's very good at that job.

One line. Reads clearly. Does exactly what it says. Python would be six lines and harder to follow. Stay in bash.

Same for quick file operations, environment setup scripts, one-shot tasks you run manually. bash is the right tool.

To build that foundation before crossing over, Bash Scripting Essentials covers the full scripting toolkit: functions, arguments, loops, and the patterns that hold up until they don't.

## Where Bash Starts to Cost You.

The trouble starts when your script needs to do something with the data instead of just passing it along. Three cases come up again and again.

## Counting and grouping.

Counting is where bash is still comfortable:

The command is on the page.

That tells you how many. It doesn't tell you which component is producing them, whether the count is rising, or what the first one was. To get that in bash, you're writing awk or accumulating into associative arrays, and under pressure that usually means squinting at raw grep output instead.

## Handling failures per item.

A loop over servers runs the same command everywhere:

The code is on the page.

When one server fails, what happens? The loop continues. How do you collect which ones failed? You're grepping stderr, writing to temp files, or using subshell tricks. It works, but it gets ugly.

## Parsing structured data.

For JSON (JavaScript Object Notation), jq handles a single query well:

The command is on the page.

jq can do it, but it's a language of its own. Nested conditions and multi-step transformations become hard to read and nearly impossible to test.

## The Flip-Over Point.

In the figure: On the left, work that suits bash: piping commands, quick file operations, environment setup, one-off tasks. On the right, signs it is time for Python: results collected across a loop, a third awk, ifs nested four deep, tests or JSON output, someone else maintaining it.

These are rules of thumb, not laws. Reach for Python when your bash script hits any of them:

More than 3 levels of nested if: Logic is hard to follow and harder to test.

You've written awk more than twice: You're reinventing Python's string parsing.

You need to collect results across a loop: bash has no real data structures.

Someone else needs to maintain this: Python is easier to read six months later.

You want to test it: Testing bash needs extra tooling such as Bats; Python ships unittest, and pytest is a pip install away.

The output needs to be structured: Python writes JSON with one call to json dot dumps.

## The Real Difference in Practice.

The difference is how much your code knows about a failure when it has to react to it. Both versions below make the same check:

There are two to cover here: Bash approach and Python approach.

First: Bash approach.

curl does know what went wrong, and says so in its exit status: 7 for a refused connection, 28 for a timeout, 22 for an HTTP error (with dash F). But the HTTP status itself is gone (dash W percent open brace http underscore code close brace can recover it), and the if exclamation mark collapses all three into failed. Branching on them means a case dollar sign question mark block whose numbers every reader has to look up.

Second: Python approach.

Order matters. A timeout while connecting raises Connect Timeout, which is a subclass of both Timeout and Connection Error; Python runs the first except that matches, so Timeout goes first or connect timeouts get reported as not reachable.

Each failure arrives as a named exception carrying the details, so you can handle each case differently: log it, retry selectively, or notify on specific error types. (This version doesn't retry; the health check adds a polling loop.)

The bash version is faster to write. The Python version is faster to read when it fails.

## The Practical Rule.

Write it in bash first. If you finish and it's short, with no nested loops or conditions, ship it as bash. It's the right tool. Google's Shell Style Guide draws its line at 100 lines or any non-straightforward control flow; a lower line suits scripts that run unattended in production.

If you find yourself:

Writing functions to compensate for missing data structures. Parsing awk output with more awk. Commenting every third line because it's not obvious what it does. Avoiding tests because it's just a bash script.

, rewrite it in Python. The rewrite is a one-time cost; the debugging it saves recurs every time the script fails.

## Quick Recap.

The decision in one table:

Running commands, piping output: for Stay in bash, yes.

One-liners and quick operations: for Stay in bash, yes.

Counting, grouping, summarizing results: for Switch to Python, yes.

Handling failures per item in a loop: for Switch to Python, yes.

Parsing structured JSON or YAML: for Switch to Python, yes.

Script needs to be testable: for Switch to Python, yes.

Someone else needs to maintain it: for Switch to Python, yes.
