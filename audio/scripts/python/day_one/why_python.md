---
title: "Why Python (Not Just Bash)"
---

Substrate. Python, Getting Started. Why Python (Not Just Bash).

[pause 1]

A monitoring script that logs Health check failed and exits 1 has thrown away the one thing on-call needs: why. Was it a refused connection, an HTTP 500, or a timeout? The information existed when the check ran; the script reduced it to one bit.

That loss is the flip-over point this page is about. It isn't an argument against bash. It's a decision framework: what bash does best, where it starts to cost you, the signals that say switch, and what the switch buys in practice.

## What Bash Is Good At.

Bash was built for one job: running commands and piping their output together. It's very good at that job.

One line. Reads clearly. Does exactly what it says. Python would be six lines and harder to follow. Stay in bash.

Same for quick file operations, environment setup scripts, one-shot tasks you run manually. bash is the right tool.

To build that foundation before crossing over, Bash Scripting Essentials covers the full scripting toolkit: functions, arguments, loops, and the patterns that hold up until they don't.

## Where Bash Starts to Cost You.

The trouble starts when your script needs to do something with the data instead of just passing it along. Three cases come up again and again.

## Counting and grouping.

Counting is where bash is still comfortable:

That tells you how many. It doesn't tell you which component is producing them, whether the count is rising, or what the first one was. To get that in bash, you're writing awk or accumulating into associative arrays, and under pressure that usually means squinting at raw grep output instead.

## Handling failures per item.

A loop over servers runs the same command everywhere:

When one server fails, what happens? The loop continues. How do you collect which ones failed? You're grepping stderr, writing to temp files, or using subshell tricks. It works, but it gets ugly.

## Parsing structured data.

For JSON (JavaScript Object Notation), jq handles a single query well:

jq is powerful, but it's its own language. Nested conditions and multi-step transformations become hard to read and nearly impossible to test.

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

The difference isn't syntax. It's how much of a failure survives into the code that has to react to it. Both versions below make the same check:

The page has versions of this for Bash approach and Python approach. This is the one for Bash approach.

curl does know what went wrong, and says so in its exit status: 7 for a refused connection, 28 for a timeout, 22 for an HTTP error (with dash F). But the HTTP status itself is gone (dash W percent open brace http underscore code close brace can recover it), and the if exclamation mark collapses all three into failed. Branching on them means a case dollar sign question mark block whose numbers every reader has to look up.

The bash version is faster to write. The Python version is faster to read when it fails.

## The Practical Rule.

Write it in bash first. If you finish and it's short, with no nested loops or conditions, ship it as bash. It's the right tool. Google's Shell Style Guide draws its line at 100 lines or any non-straightforward control flow; a lower line suits scripts that run unattended in production.

If you find yourself:

Writing functions to compensate for missing data structures. Parsing awk output with more awk. Commenting every third line because it's not obvious what it does. Avoiding tests because it's just a bash script.

, rewrite it in Python. The rewrite is a one-time cost; the debugging it saves recurs every time the script fails.

## Quick Recap.

The decision in one table:

Running commands, piping output: Stay in bash, yes.

One-liners and quick operations: Stay in bash, yes.

Counting, grouping, summarizing results: Switch to Python, yes.

Handling failures per item in a loop: Switch to Python, yes.

Parsing structured JSON or YAML: Switch to Python, yes.

Script needs to be testable: Switch to Python, yes.

Someone else needs to maintain it: Switch to Python, yes.
