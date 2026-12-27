---
title: "What Just Broke?"
---

Substrate. Python, Useful First Scripts. What Just Broke?

[pause 1]

Quality assurance (QA) reports that the login flow is broken. On the app server, tail dash F shows a log moving fast, with hundreds of ERROR lines and no way to tell signal from noise. grep ERROR app dot log pipe head -20 gives 20 lines that could be anything.

grep finds the lines. To understand the failure you need to count and group them, and that's easier in Python. This article does it in steps: count the errors, group them by component, find when they started, then combine all three into a script worth keeping.

## The Concept: Finding versus Understanding.

grep and Python start from the same log file and stop at very different places:

In the figure: Two ways to read a log file. The grep way, finding: grep ERROR returns hundreds of matching lines and no answer. The Python way, understanding: parse and filter the file, then count errors by component, find the time window and calculate the error rate, and combine them into an actionable summary: which component, since when, how bad.

## What grep Does Well (and Where It Stops).

grep is the right first move, and it does exactly one thing:

Grep ERROR slash var slash log slash myapp slash app dot log.

grep finds every line containing ERROR. That's useful. But it doesn't answer:

How many errors are there versus total log volume? Which component is producing them? When did they start? Did the count spike at a specific time? Is it one recurring error or twenty different ones?

To answer those questions in bash you're writing awk, accumulating into temp files, or running five separate commands. Python does it in one script you can keep and reuse.

## Start Simple: Count the Errors.

The first question is scale: how many errors, out of how many lines?

Note one. with open, closes the file when the block exits, with no f dot close needed. encoding equals utf-8 makes the result the same on every machine (the default depends on the system's locale), and errors equals replace turns a stray invalid byte into � instead of crashing halfway through a log.

Note two. Memory efficient: the loop reads the file one line at a time, so it works the same on a 1 kilobytes file or a 10 gigabytes one.

Note three. The spaces around ERROR match the level field, not a message that happens to contain the word.

A tip: Scaling to Giant Logs.

Many tutorials show f dot readlines, which reads the entire file into memory at once. On a multi-gigabyte production log, that can push a small server into memory pressure, or get a process killed by the kernel's out-of-memory (OOM) killer, and the process it picks may be your application rather than your script. Use for line in f and memory use stays flat whatever the file size.

That one number already says something: a 6.9 percent error rate on login is a problem, while 0.01 percent might be acceptable noise.

## Find Which Component Is Failing.

Most application logs follow a pattern. A common one:

The page shows it.

The component name is in brackets. Pull it out:

Note one. Counter is a dictionary that counts things. Counter starts empty; counter key equals 1 increments the count for that key, starting from zero.

Note two. line dot split open paren open bracket close paren splits the string on open bracket, giving a list. 1 takes the second element (after the first open bracket). dot split open paren close bracket close paren open bracket 0 close bracket then takes the part before close bracket. Brittle if the format changes, but effective for a consistent log format.

Note three. most common returns key count pairs sorted by count, highest first, so the worst offender leads.

Now the picture is clear: it's almost entirely Auth Service. The database pool errors may be a separate problem or a side effect; either way, the place to start looking is obvious. (The bar is capped at 40 blocks, one per 10 errors.)

## Find When the Errors Started.

If your log lines start with a fixed-width timestamp, the first 19 characters are the time, and the first and last errors bound the window:

The code is on the page.

Cross that timestamp against your deploy log and you know immediately whether the errors started with the deploy. (Log timestamps without a time zone are usually the server's local time; check before comparing against a pipeline that logs in UTC.)

## Putting It Together.

The three questions fit in one script, with a usage message when the log file is missing:

The code is on the page.

This is a script you keep. Add it to your dotfiles or internal tooling repo. Run it on any structured log file.

A tip: Different log format?

Not every log uses Component Name. If yours uses key equals value pairs instead:

The code is on the page.

The extraction changes; the rest of the script stays the same. (Splitting on spaces breaks quoted values such as message equals token expired; for those, shlex dot split line respects the quotes.) If the logs are JSON, one object per line, skip the parsing entirely: json dot loads line returns a dictionary.

## Quick Recap.

Here are five concepts and, for each one, what it does.

the expression on the page plus for line in f: Read file one line at a time (memory efficient, same result on every machine).

line open bracket colon 19 close bracket: Extract fixed-width timestamp from start of line.

Counter: Count occurrences of any key.

most common: Return items sorted by count, highest first.

the expression on the page: Extract text between brackets.
