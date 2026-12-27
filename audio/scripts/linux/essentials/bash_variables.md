---
title: "Variables and Quoting"
---

Substrate. Linux, Bash Scripting. Variables and Quoting.

[pause 1]

In Bash scripts, the most damaging bugs tend to come from variables used without quotes. rm dash R F build dir slash star cleans out a build directory every time it's tested. If dollar build dir is ever empty, because a setting was missing or a name was misspelled, the same line becomes rm dash R F slash star. GNU rm refuses to remove slash itself, but slash star gets no such protection.

This article covers how variables are assigned and expanded, the quoting rules that decide what an expansion turns into, where a script's variables come from, capturing command output, and default values for settings that might be missing.

## Where You Might Have Seen This.

Bash variables work like APP PATH in a Windows batch file: a named value the shell substitutes before the command runs, written dollar APP PATH in Bash. The difference is what happens after the substitution: unless the variable is in double quotes, Bash goes on to split the value at spaces and expand any wildcards in it, which is what most of this article is about.

## Declaring Variables.

A variable names a value once so the rest of the script can refer to it; change it in one place and every use follows.

Every Bash variable holds a string. Quotes on the right-hand side are needed only when the value contains spaces or special characters, but quoting by habit costs nothing.

Still a string, 5. Bash treats it as a number only inside arithmetic, such as the expression on the page.

A path.

Here the quotes are required: without them, Bash would set greeting equals hello and then try to run a command called world.

Use lowercase names for your script's own variables. Uppercase names are by convention environment variables, and reusing one by accident, such as PATH or USER, breaks things in confusing ways.

The rule that trips up most newcomers: no spaces around equals.

Bash treats app name as a command, equals as its first argument, and myapp as its second. Result: app name command not found.

## Expanding Variables.

To use a variable's value, put dollar sign in front of its name. Braces around the name are optional; they're required only when the name is followed directly by characters that could be part of a name, and many style guides use them everywhere for consistency:

Echo dollar app name. Works here, but unquoted, which the next section explains. And dollar app namesuffix would look for a variable called app namesuffix.

Braces mark where the name ends: app name suffix expands app name.

Double quotes: the variable expands, and the result stays one piece of text.

Single quotes: nothing expands; this prints dollar sign open brace app underscore name close brace literally.

## Quoting Rules.

After Bash substitutes a variable's value, two more steps can change it, depending on the quotes around it. Word splitting breaks the value into separate arguments wherever it contains spaces, tabs or newlines. Globbing (pathname expansion) replaces any word containing star, question mark or, with the matching file names. Quoting decides which steps happen:

The page has a table here, showing what the shell expands, splits and globs in each context.

The default: put double quotes around every variable and command substitution. Inside double quotes, only dollar sign, backtick and backslash remain special. Use single quotes for text that must reach the command exactly as written, such as an awk program or a regular expression.

## Why Unquoted Variables Break.

An unquoted variable can go wrong in three ways, and each one shows up only when a value happens to contain a space, a wildcard, or nothing at all:

Ls dash L dollar file. Splits into two arguments, old and report dot txt: the expression on the page, and the same for report dot txt.

Ls dash L file. One argument, the actual file name.

Echo dollar pattern. Globbing: prints the names of the dot log files in the current directory, such as a dot log b dot log.

Echo pattern. Prints star.log.

An empty variable disappears, and the argument becomes slash star, which globs to every top-level directory. With echo in front, it only prints the command that would have run; without it, this is the bug from the start of the article. Quoting alone doesn't save you here (dollar sign dir slash star is still slash star); the fix is to refuse an empty value, shown in Default Values.

## Where Variables Come From.

Every variable a running script sees comes from one of three sources. When a value isn't what you expect, finding out which source set it is usually the quickest way to the cause.

In the figure: Three sources feed the variables visible inside a script: your script, declared with name equals value; the environment, such as dollar HOME, dollar USER and exported variables; and Bash itself, such as dollar zero, double dollar and dollar question mark. Debugging a variable starts with asking which source it came from.

1. Your script: variables you assign yourself, for any value you compute, configure, or use more than once:

Variables can reference other variables. dollar sign open brace app underscore name close brace expands at the time this line runs.

2. The environment: variables inherited from whatever started the script, whether a shell, a scheduler, or a service manager. In a login session, dollar HOME, dollar USER and dollar PATH are always set. A script run by cron or by a systemd service gets a much smaller environment, often with a shorter PATH, which is a common reason a script works at the prompt and fails on a schedule. Settings such as API endpoints arrive the same way:

Your home directory, set at login.

Your login name.

The colon-separated list of directories searched for commands; Filesystem Hierarchy explains the directories in it.

export copies a variable into the environment of every program this script starts from then on. Without it, the variable exists only inside the script.

3. Bash itself: special variables Bash sets on its own. You read them; you can't assign to them:

Echo Script 0. The script's name as it was called, which is useful in usage and error messages.

Echo PID colon dollar sign dollar sign. The script's process ID.

Echo Exit colon dollar sign question mark. The exit code of the last command: 0 for success, anything else for failure.

Arguments and Exit Codes covers these in full.

You can also mark your own variables readonly, so that any later attempt to change them is an error. It suits values that must stay fixed once set:

The command is on the page.

## Command Substitution.

Some values exist only when the script runs: today's date, free disk space, the current Git commit. Command substitution, dollar sign open paren dot dot dot close paren, runs a command and puts its output in place, to assign to a variable or use inside a string:

Today's date in YYYY-MM-DD format.

A whole pipeline works inside dollar sign open paren dot dot dot close paren; what's captured is the output of its last command.

The number of lines in slash etc slash hosts that are neither comments nor empty: open bracket caret hash close bracket requires a first character that isn't hash.

Two details matter. Only standard output is captured: error messages still go to the terminal, and a failed command usually leaves the variable empty. And trailing newlines are removed, so dollar sign open paren dot dot dot close paren gives you 2026-12-18, not 2026-12-18 plus a newline. Quote the result like any variable:

Ls dash L home slash reports slash latest. Breaks if the newest report's name contains a space, and globs if it contains a star or question mark.

Ls dash L home slash reports slash latest. Always one argument, whatever the command printed. (Parsing ls output has other problems with unusual file names; it's used here only to have output to capture.)

The backtick syntax (command) is equivalent but harder to read and can't be nested cleanly. Use dollar sign open paren dot dot dot close paren.

## Default Values.

A script that reads a setting from the environment has to cope when it isn't set. Bash's default-value operators handle that inside the expansion itself, without an if:

Use the default if LOG DIR is unset or empty.

Use the default only if LOG DIR is unset: an empty string is kept as-is.

Set DEPLOY ENV to production if unset or empty, and keep it set. The colon command discards the value; the side effect is the assignment.

Print the message to standard error and exit with a non-zero status if API KEY is unset or empty. In an interactive shell it stops the command instead of closing the shell.

There are two to cover here: Configuration Pattern and Require a Variable.

First: Configuration Pattern.

Run it as-is for the defaults, or override one for a single run: LOG DIR equals slash test-logs dot slash deploy dot sh. A name equals value before a command sets that variable in the command's environment for that run only.

Second: Require a Variable.

Put these checks at the top of any script that depends on outside settings. It then fails at once with a clear message, instead of carrying on with an empty value and failing later, somewhere harder to diagnose.

## Quick Recap.

name equals value: no spaces around equals; a space makes name a command. Every value is a string. Always quote variable expansions, dollar var: unquoted, a value is split at spaces and its wildcards are expanded. Double quotes expand variables; single quotes are literal. Variables come from your script, the environment, or Bash itself: knowing the source speeds up debugging.

dollar sign open paren command close paren captures standard output, minus trailing newlines; quote the result like any other variable. dollar sign open brace VAR colon dash default close brace for optional settings; dollar sign open brace VAR colon question mark message close brace to stop when a required value is missing or empty.

export VAR makes a variable visible to child processes; readonly VAR prevents reassignment.
