---
title: "Loops"
---

Substrate. Linux, Bash Scripting. Loops.

[pause 1]

Much of what scripts automate is one task repeated over many things: every server in a list, every log file in a directory, every line of another command's output. A loop runs the same block of commands once for each.

Bash has two loops, and the choice depends on whether you know the full list before you start. This article covers for (lists, files, ranges), then while (reading files and command output line by line, and waiting on a condition), then break and continue, and three patterns that combine them.

## Where You Might Have Seen This.

Batch files loop with FOR f IN star.log DO dot dot dot over files and FOR slash F over the lines of a file or a command's output, and Bash's for and while read do the same two jobs. The difference to watch is that Bash's for loops over words after expansion, so quoting, covered in Variables and Quoting, decides what counts as one item.

## The for Loop.

Use for when the full list is known before the loop starts: servers to check, files to process, numbers in a range. Which loop fits is a single question:

In the figure: A decision between loops: do you know the full list before you start? Yes, an array, a glob or a range: a for loop, one pass per item. No, you are reading a stream or waiting on a condition: a while loop, which runs until the input or the condition ends.

## Iterating Over a List.

A list of items is best kept in an array, a variable that holds several values. name equals a b c creates one, and dollar sign open brace name open bracket at sign close bracket close brace expands to all of its elements:

The loop runs once per element, with server set to each in turn. Quote dollar sign open brace servers open bracket at sign close bracket close brace exactly like dollar at: unquoted, an element containing a space would become two items.

## Iterating Over Files.

The most common use is a glob: run the loop once for every file that matches a pattern.

Each file name arrives as one item, spaces and all, because the glob is expanded after word splitting, never split itself. Quote dollar sign open brace report close brace inside the loop as usual.

A warning: When No Files Match.

If the pattern matches nothing, Bash leaves it as it is, and the loop runs once with report set to the literal text home slash reports slash star.csv (expanded to your home directory). shopt dash S nullglob makes an unmatched pattern expand to nothing instead:

Shopt dash S nullglob. Unmatched patterns now expand to nothing, so with no files the loop body never runs.

Shopt dash U nullglob. Turn it off again: with nullglob on, a command such as ls star.csv with no matches lists the current directory instead.

The alternative is a check at the top of the loop body: the expression on the page.

## Iterating Over a Range.

Numeric ranges come in three forms:

There are three to cover here: Brace range, With step, and C-style.

Brace range, the commands are on the page.

With step, the commands are on the page.

Last: C-style.

Brace ranges are expanded before variables, so open brace 1 dot dot dollar sign N close brace doesn't work: it loops once, over the literal text 1.3. When a limit comes from a variable, use the C-style form:

The code is on the page.

## The while Loop.

Use while when the list isn't known in advance: reading a file line by line, processing a command's output, or repeating until something becomes true. It runs its body as long as its condition, any command, exits 0:

Adds 1. The shorter open paren open paren count plus plus close paren close paren also works, but it exits with status 1 whenever the value before the increment is 0, because open paren open paren close paren close paren reports a zero result as false. In a script that stops on any failed command (the set dash E option many scripts use), that ends the script on the first increment from 0.

## Reading a File Line by Line.

Reading a file a line at a time has one standard form, and each part of it prevents a specific bug:

read reads one line into line and exits non-zero at the end of the file. IFS equals stops it trimming leading and trailing whitespace, and dash R stops it treating backslashes as escape characters. The the expression on the page keeps a last line that has no newline at the end, which read reports as end-of-file and the loop would otherwise skip.

The file becomes the loop's standard input, and the loop runs in the current shell, so variables it sets are still there afterward.

The loop's standard input is the file, so any command inside it that also reads standard input takes the rest of the file. ssh is the usual culprit: the loop processes the first host and stops. Use ssh dash N, or redirect the command's input with less than slash dev slash null.

## Reading Command Output.

When the input is a command's output rather than a file, process substitution, less than open paren command close paren, feeds it to the loop. This one shows the last few log lines of every failed systemd unit:

With more than one variable name, read splits the line into fields: the first word goes into unit, and everything else into underscore, a conventional name for a value you don't need.

less than open paren command close paren runs the command and presents its output as a file, and the first less than redirects that file into the loop. Piping instead (systemctl dot dot dot pipe while read dot dot dot) also works, but runs the loop in a subshell, a separate copy of the shell, so any variable the loop sets, such as a counter, is lost when it ends.

## Loop Control.

break and continue change a loop's flow from inside its body:

Continue. Skip empty files: go straight to the next item.

Break. Leave the loop entirely, here at the first file with debug in its name. Files are processed in alphabetical order, so everything after it is skipped too.

## Real-World Loop Patterns.

These patterns combine loops with commands from earlier articles: grep and awk for filtering, and the exit codes that tell a caller how it went.

There are three to cover here: Server Health Check, Log File Batch Processing, and Retry Loop with Backoff.

First: Server Health Check.

Check a list of servers, count the failures, and exit non-zero if any are unreachable, so a monitoring system or a calling script can act on the result:

The code is on the page.

Next: Log File Batch Processing.

Summarize every log file in a directory into one report, the kind of script that runs nightly from a scheduler. nginx's log directory is readable only by root, so it runs as root or with sudo:

A dated file in the home directory. A fixed, predictable name in slash tmp is a known hazard, because any user can create that file first; a script that needs a temporary file should get one from mktemp.

Counts lines whose status field (dollar 9 in nginx's default format) starts with 5. A common shortcut, grep dash C pattern file double pipe echo 0, is wrong: when nothing matches, grep dash C prints 0 and exits 1, so the variable holds 0 twice, on two lines.

One redirection for the whole loop: the file is opened once, and replaced on each run (greater than), rather than reopened for every line.

Last: Retry Loop with Backoff.

Wait for a service to become available, retrying with longer delays each time. Deployment scripts need this after starting a service and before using it:

Waits 5, 10, 15 and then 20 seconds between attempts, giving the service longer each time; there's no wait after the last attempt. Doubling the delay instead (5, 10, 20, 40) is exponential backoff, the usual choice when many clients might retry against the same service at once.

## Quick Recap.

Use for when you have a defined list: an array, a glob, or a range; open brace 1 dot dot dollar sign N close brace doesn't work, open paren open paren close paren close paren does. Use while when you don't know the size upfront: file input, command output, retry loops. the expression on the page: reading a file line by line, last line included.

done less than command: process substitution; feeds command output to a loop without a subshell. shopt dash S nullglob before glob loops: prevents the literal pattern when no files match. Quote array expansions, as in dollar sign open brace array open bracket at sign close bracket close brace, so each element stays one item.

Count with the expression on the page; open paren open paren N plus plus close paren close paren fails from 0 under set dash E. break exits the loop; continue skips to the next iteration.
