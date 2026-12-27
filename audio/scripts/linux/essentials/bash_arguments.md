---
title: "Arguments and Exit Codes"
---

Substrate. Linux, Bash Scripting. Arguments and Exit Codes.

[pause 1]

A script becomes a tool when it has an interface: arguments going in, and an exit code coming out. Arguments let the same script work on different hosts, versions or directories. The exit code tells whatever ran it, whether another script, a cron job or a monitoring system, whether it worked.

This article covers the arguments side first (positional parameters, dollar at and dollar hash, validation and defaults), then exit codes: the conventional values, setting your own, and acting on someone else's.

## Where You Might Have Seen This.

Batch files read their arguments as 1, 2 and so on, and check the last program's result with ERRORLEVEL; Bash has dollar 1, dollar 2 and dollar question mark for the same jobs. The difference is how much Bash builds on that result: if, double ampersand and double pipe all test an exit code directly, so in Bash a command's success or failure is the condition.

## Positional Arguments.

The words after a script's name on the command line reach it as positional parameters, dollar 1, dollar 2, dollar 3 and so on, and its exit code goes back the other way:

In the figure: The script contract as a round trip. The caller runs dot slash deploy dot sh production 1.4.2, and the script receives dollar zero, dollar 1, dollar 2, dollar hash and dollar at: dollar 1 is production, dollar 2 is 1.4.2 and dollar hash is 2. When it finishes, exit 0 means the caller sees dollar question mark equal to 0, success; exit 1 or higher means a non-zero dollar question mark, failure.

Copy them into named variables at the top of the script. Ten lines down, dollar 1 tells a reader nothing; environment explains itself:

The first argument, under a name that says what it is.

The same for the second. The rest of the script uses the names.

Dot slash deploy dot sh production 1 point 4 point 2. Output: Deploying version 1 point 4 point 2 to production.

## The Argument Special Variables.

Besides the numbered parameters, Bash sets three variables that describe the arguments as a whole:

dollar 1, dollar 2, and so on, dollar sign open brace N close brace.

Positional arguments. dollar 1 is the first argument, dollar 2 the second. From the tenth on, braces are required: dollar 10 means dollar 1 followed by a literal 0, so write dollar sign open brace 10 close brace.

dollar at.

All the arguments, each kept as a separate word exactly as the caller passed it, spaces included. Use it to loop over a list the caller supplies, or to pass arguments on to another command. The quotes are essential: unquoted, dollar at is split and globbed like any other variable.

Runs once per argument, with server set to each in turn. dash capital W 2 stops ping waiting more than 2 seconds for a reply.

dollar hash.

The number of arguments. Check it at the top of any script that needs specific input, and stop with a usage message rather than running with missing values. Exit code 2 is the convention for called incorrectly, as the exit code list below shows.

dollar zero.

The script's name exactly as it was called: dot slash deploy dot sh, slash usr slash local slash bin slash deploy, or the name of a symbolic link to it. Using it in usage messages keeps them right however the script was run or renamed; dollar sign open brace 0 hash hash star slash close brace strips the directory part if you want just the name.

Output, when run as dot slash deploy dot sh: Usage dot slash deploy dot sh environment version.

A tip: dollar at versus dollar star.

dollar at keeps the arguments separate; dollar star joins them into one string with spaces between. Use dollar star only to display the arguments, as in echo Called with star, and dollar at whenever they're passed on to another command.

## Exit Codes.

Every program finishes with an exit code, a number from 0 to 255. When a cron job, a monitoring agent or another script runs yours, the exit code is the one result it can act on without reading the output.

Only 0 has a fixed meaning; the rest are conventions, and some are set by the shell rather than the program:

0: success. 1: general failure. 2: called incorrectly (bad arguments or options); Bash's built-ins and many tools use it. 126: set by the shell: the command was found but couldn't be run, usually because it isn't executable. 127: set by the shell: command not found. 128 plus N: the process was ended by signal N: 130 after Ctrl C (SIGINT, 2), 137 after SIGKILL (9), 143 after SIGTERM (15).

Values wrap around at 256: exit 256 reports 0, so keep your own codes below 126.

Echo grep exit code. 0 if the pattern was found, 1 if it wasn't, 2 if an error occurred, such as an unreadable file. grep is a case where non-zero doesn't always mean failure.

Echo ls exit code. 2: GNU ls uses it for a path that doesn't exist.

A pipeline's exit code is the exit code of its last command, so grep error app dot log pipe sort reports sort's result even if grep failed. set dash O pipefail makes a pipeline fail if any command in it fails; the Bash manual has the details.

## Setting Your Script's Exit Code.

exit ends the script with the code you give it. Exit with a non-zero code as soon as you know something has gone wrong, rather than carrying on:

Exit 2. Called incorrectly: stop before doing any work.

Exit 1. The check failed: a non-zero code tells the caller.

Exit 0. Without this line, the script would exit with the status of its last command, here echo, which is 0. That default is a trap when the last command is one that can fail: a script ending in false exits 1. An explicit exit 0 states the intent.

## Using Exit Codes in the Calling Script.

A calling script can test another command's exit code in two ways, and the second is the one to use:

Checking dollar question mark afterward works, but dollar question mark changes after every command, so anything added between the two lines (even an echo) silently breaks the check.

Using the command itself as the condition: if runs it and tests its exit code, with nothing in between to go wrong. exclamation mark inverts the result.

## Real-World Argument Patterns.

The same few argument-handling patterns come up in most scripts:

There are three to cover here: Validate Required Arguments, Optional Arguments with Defaults, and Pass-Through Arguments.

First: Validate Required Arguments.

A script with required arguments checks dollar hash first and stops with a usage message if they're missing. Putting the message in a small function (functions get their own article) lets every check reuse it:

The code is on the page.

Next: Optional Arguments with Defaults.

Optional arguments take a default when the caller leaves them out, using the, operator from Variables and Quoting:

staging if there's no first argument, or it's empty.

30 seconds if there's no second argument. Positional arguments can't be skipped: to pass a timeout, the caller has to give an environment too.

Last: Pass-Through Arguments.

Wrapper scripts take fixed arguments for themselves and forward the rest to another command. shift consumes the fixed arguments, leaving dollar at as the remainder:

Shift 2. Discards the first two arguments; what was dollar 3 is now dollar 1, and dollar hash drops by 2.

dollar at now holds only the extra options the caller added, such as dash dash dry run, passed to rsync unchanged.

Positional arguments suit two or three required values. Once a script needs named options (dash N for a dry run, dash E production), Bash's built-in getopts parses single-letter options; help getopts documents it. Long options such as dash dash dry run and a generated dash dash help are where many teams move the script to Python, as My Bash Script Is Getting Out of Hand describes.

## Quick Recap.

Copy dollar 1, dollar 2 into named variables at the top; dollar sign open brace 10 close brace needs braces. dollar hash: argument count; check it first and exit 2 with a usage message if it's wrong. dollar at: all arguments, each kept intact; always quoted, and the form to pass arguments on.

dollar zero: the script's name as called; use it in usage messages. Exit codes: 0 is success, anything else failure; 2 for usage errors, 126/127 from the shell, 128 plus N for a signal. A script exits with its last command's status unless you call exit; a pipeline reports its last command unless pipefail is set.

Use if exclamation mark command then rather than checking dollar question mark afterward. Write error messages to stderr: echo Error 2, covered in Pipes and Redirection.
