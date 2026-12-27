---
title: "Conditionals"
---

Substrate. Linux, Bash Scripting. Conditionals.

[pause 1]

Most scripts have to make decisions before they act: whether a file exists, whether a command succeeded, whether a setting was given. In Bash, every one of those decisions comes down to an exit code.

This article covers the if statement, the double square brackets test and what it can check (files, strings and numbers), how double square brackets differs from the older square brackets, and using any command as a condition. It ends with guard clauses, the checks a script runs first so that it stops before doing anything if something is wrong.

## Where You Might Have Seen This.

A batch file's if exist config dot ini and if errorlevel 1 are the nearest Windows equivalents. The shift in Bash is that every condition is an exit code: if runs a command and treats exit code 0 as true and anything else as false, and even double square brackets is a command that exits 0 or 1.

## if or elif or else.

An if statement runs one block of commands or another, depending on a condition:

Command. Runs if condition is true.

Command. Runs if the first condition was false and this one is true. There can be any number of elif branches, or none.

Command. Runs if no condition was true. Optional.

fi (if backwards) closes every if. then has to start a new command, so it goes either on the next line or after a semicolon on the same line; most scripts use the semicolon then form.

## The double square brackets Test Operator.

double square brackets is Bash's test command. It evaluates the expression inside it and exits 0 if it's true or 1 if it's false, so it works anywhere an exit code does: if, while, and double ampersand or double pipe chains. The spaces inside the brackets are required. It can test four kinds of thing:

There are four to cover here: File Existence, Permissions, Strings, and Numeric.

First: File Existence.

Before using a path, confirm it exists and is the kind of thing you expect. dash F and dash D are the tests you'll use most:

Exists, whatever its type.

Exists and is a regular file.

Exists and is a directory.

Is a symbolic link, even one whose target doesn't exist.

Exists and is larger than zero bytes.

The other tests follow symbolic links: dash D is true for a link that points to a directory, and dash E is false for a link whose target is missing. Use dash capital L when the link itself is what matters.

Next: Permissions.

Check that the script has the access it needs before it starts. A permission error halfway through is harder to diagnose than a clear message at the start. File Permissions explains the bits these tests read:

Readable by the user running the script.

Writable by that user.

Executable by that user; for a directory, it means the user can enter it.

Under sudo these answer for root, who can read and write almost anything, so they're true in cases where the same script run as a normal user would fail.

Next: Strings.

String tests check variables before they're used, above all for the empty value that turned rm dash R F dir slash star into rm dash R F slash star in Variables and Quoting:

True if value is empty or unset.

True if value is not empty.

Equal.

Not equal.

Contains error. On the right of double equals, an unquoted star or question mark is a wildcard; the quoted part is matched literally. So the expression on the page treats dollar b as a pattern, and quoting it makes the comparison exact.

Matches a regular expression, here digits only. The pattern must be unquoted: caret open bracket 0 dash 9 close bracket plus dollar sign in quotes is matched as literal text. Long patterns are easier to keep in a variable, as in the expression on the page.

Last: Numeric.

Numbers need numeric operators. double equals, less than and greater than compare text, character by character, so open bracket open bracket 10 greater than 9 close bracket close bracket is false: 1 sorts before 9. Use dash E Q, dash L T, dash G T and the rest:

Equal.

Not equal.

Less than.

Greater than.

Less than or equal.

Greater than or equal.

These work on whole numbers only: the expression on the page is an error. For arithmetic comparisons, open paren open paren eh greater than B close paren close paren reads more naturally and accepts the usual operators (less than, greater than or equal, double equals), with no dollar sign needed on the names. Validate input before comparing it: a value like abc is treated as the name of a variable, which is 0 if unset, so open bracket open bracket abc dash eq 0 close bracket close bracket is true.

## Combining Conditions.

double ampersand (and), double pipe (or) and exclamation mark (not) combine tests inside one double square brackets, instead of nesting if blocks:

Both must be true: the file exists and is readable.

Either is enough: production or staging.

exclamation mark inverts the test: the body runs when the directory doesn't exist. (mkdir dash P would succeed anyway; the test is here to show exclamation mark.)

## double square brackets versus square brackets.

Older scripts use square brackets (also called test), which is an ordinary command that every POSIX shell has. double square brackets is part of Bash's own syntax, which is what lets it skip splitting and globbing:

Word splitting and globbing on variables: for double square brackets, No; for square brackets, Yes, so every variable must be quoted.

Pattern matching with double equals: for double square brackets, Glob patterns; for square brackets, No.

Regex with equals tilde: for double square brackets, Yes; for square brackets, No.

double ampersand and inside the test: for double square brackets, Yes; for square brackets, No.

Portability: for double square brackets, Bash only; for square brackets, POSIX sh compatible.

Use double square brackets in Bash scripts, and square brackets only in scripts that must run under slash bin slash sh. In square brackets, combine tests with separate brackets, the expression on the page; the dash eh and dash O operators some old scripts use inside one square brackets are obsolete.

## Testing Command Success.

Because if tests an exit code, any command can be its condition, not just double square brackets. The script branches on whether the command succeeded, without capturing its output or checking dollar question mark:

dash Q prints nothing; the exit code is the answer: 0 if the pattern was found, 1 if not. An error, such as a missing log file, exits 2, which if also treats as false; add a open bracket open bracket dash R close bracket close bracket check first when no file and no errors must be told apart.

exclamation mark inverts the exit code: the block runs when nginx isn't active.

command dash V exits 0 if the program is on PATH, and is the POSIX way to check.

## Real-World Patterns.

The checks in these patterns all go at the top of the script, so any failure stops it before it has changed anything:

In the figure: Guard clauses in a script: three checks up front. Are the required variables set? Are the tools installed? Does the connection work? Any no exits with status 1 before anything has changed; only when all three pass does the main work run.

There are three to cover here: File System Checks, String Comparisons, and Preflight Checks.

First: File System Checks.

A script that reads a configuration file or writes to a directory should check those paths before doing any work, and fail with a clear message instead of partway through:

A missing file.

A permission problem, checked separately so the message says exactly what's wrong.

Next: String Comparisons.

Check an argument's value as soon as the script receives it, before anything depends on it. A bad value caught at the start gives a clear error; caught later, it produces confusing behavior:

Missing argument: a usage error, exit 2.

An allowlist: anything not explicitly permitted is rejected. For longer lists, a case statement is easier to read; help case shows its form.

Last: Preflight Checks.

A preflight block gathers everything that must be true before the main work starts, in the order of the figure above:

Required settings first: the cheapest check, and the most common failure.

Required tools, before anything tries to use them.

The connection itself: the slowest check, so it comes last. dash F makes curl exit non-zero on an HTTP error status, dash S S hides the progress output but keeps error messages, and dash dash max time 5 stops it waiting forever.

## Quick Recap.

Guard clauses: check what can go wrong at the top and exit early, before anything changes. the expression on the page: fi closes every if. Use double square brackets rather than square brackets in Bash scripts: no word splitting or globbing, and it supports patterns and regular expressions.

File tests: dash F (regular file), dash D (directory), dash E (exists), dash capital L (symbolic link), -r slash -w slash -x (permissions), dash S (non-empty). String tests: dash Z (empty), dash N (non-empty), double equals, not equal, equals tilde (regex, unquoted), double equals with an unquoted star (wildcard).

Numeric tests: dash E Q, dash N E, dash L T, dash G T, dash L E, dash G E, or open paren open paren close paren close paren; never less than or greater than inside double square brackets, which compare text. Any command works as a condition: its exit code is the test. double ampersand and double pipe combine conditions; exclamation mark inverts them.
