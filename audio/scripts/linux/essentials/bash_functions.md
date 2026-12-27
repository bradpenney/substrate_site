---
title: "Functions"
---

Substrate. Linux, Bash Scripting. Functions.

[pause 1]

Once a script passes a few dozen lines, repeated logic becomes a maintenance problem: a check that appears in three places has to be fixed in three places. A function holds that logic once, under a name that says what it does, and the script calls it wherever it's needed.

This article covers defining and calling functions, keeping their variables local, the three ways to get a result back out, and organizing a script around a main function, ending with shared function libraries.

## Where You Might Have Seen This.

Batch files have subroutines: CALL colon C H E C K web-01 jumps to a colon C H E C K label, which reads its argument as 1. Bash functions work the same way, with one shift: like a command, a function returns only an exit code, so any other result has to be printed and captured.

## Defining and Calling Functions.

A function is a named block of commands. Defining one doesn't run anything; it runs each time its name is used as a command:

name open paren close paren open brace dot dot dot close brace is the standard, POSIX form. Bash also accepts function name open brace dot dot dot close brace, which adds nothing and doesn't work in other shells.

Call a function exactly like any other command:

Check host web-01. Arguments work the same as script arguments: inside the function, dollar 1, dollar 2 and dollar at refer to what was passed here, not to the script's own arguments.

Define before you call. Bash reads and runs a script one command at a time, so a function's definition must have run before the line that calls it. Defining every function first and putting the calling code at the bottom guarantees that; the main function pattern below formalizes it.

## Arguments and Local Variables.

Variables in Bash are global unless declared otherwise, so a function that assigns counter changes the script's counter too. Declaring the function's variables with local keeps them inside the function:

No local: this changes the script's counter.

local creates a separate counter that exists only while this function runs. The script's one is untouched.

Output: 11. increment changed the global.

Output: 11. safe reset didn't, because its counter was local.

Rule: declare every variable a function uses with local. Two details. A local variable is also visible to any function this one calls, which is occasionally surprising. And local name equals command hides the command's exit code, because dollar question mark then reports the success of local itself; declare first and assign on a second line, local name then name equals dollar sign open paren command close paren, when the exit code matters.

## Return Values.

A Bash function's only return value is an exit code, from 0 to 255. Anything else has to come back another way, and which way depends on what the caller needs:

In the figure: A decision for getting data out of a Bash function, which can only return an exit code. Pass or fail: return a status, which works directly with if. One string or number: echo it and capture it with command substitution. Several values: set global variables, and document the coupling.

There are three to cover here: Exit Code, String via echo, and Global Variable.

First: Exit Code.

For pass or fail, the exit code is the natural channel. It works directly with if, double ampersand and double pipe, and with the guard clauses from Conditionals:

Return 2. return ends the function with the given exit code, the way exit ends the script. Inside a function, use return; exit would end the whole script.

Without a return, a function's exit code is that of its last command. nc dash Z connects without sending anything and exits 0 if the port accepted the connection; dash W 3 gives up after 3 seconds. nc comes from the nmap-ncat package on the RHEL family and netcat-openbsd on Debian and Ubuntu.

Next: String via echo.

To return a string or a number, print it, and capture it in the caller with command substitution:

Whatever the function prints to standard output is its result; here date prints it directly. A function computing a value itself would echo it. Anything else the function prints to standard output, such as a progress message, ends up in the result too, so send messages to standard error (2).

The caller captures it with dollar sign open paren dot dot dot close paren, the same command substitution used anywhere else. local and the assignment are on separate lines so that the exit code survives.

Last: Global Variable.

When a function has several values to hand back, it can set global variables. That couples the function to its callers, which have to know the variable names, so document them in a comment above the function:

dollar sign open brace version percent percent dot star close brace removes the longest match of. star from the end, leaving 2; hash and the expression on the page remove from the start instead. These operators are in the Parameter Expansion section of man bash. The shared parsed prefix marks the variables as this function's output.

After the call, the three variables are available to the caller.

## Practical Function Patterns.

There are three to cover here: Logging Functions, Validation Functions, and Main Function Pattern.

First: Logging Functions.

Logging functions put a timestamp and a severity on every message without repeating date throughout the script:

dollar star joins all the arguments into one string, which suits a log message. Both functions write to standard error, which keeps standard output for the script's actual results. That way a function that returns a value by printing it can also log, without the log lines ending up in the value.

Next: Validation Functions.

Guard checks moved into named functions make the top of the script read as a list of requirements:

The code is on the page.

These use exit, not return, on purpose: a missing prerequisite should stop the whole script, and exit inside a function does that.

Last: Main Function Pattern.

For a script with more than a few functions, put the top-level logic in a function called main too, and call it on the last line. Every other line of the file is then a definition, so the functions can appear in any order, and main's own variables can be local:

Main dollar sign at sign. The only line that runs directly. It passes all the script's arguments to main; by this point every function has been defined.

## Sourcing Function Libraries.

Functions that several scripts need can live in one shared file, which each script loads with source (or its short form, dot). source runs the file's commands in the current shell, so its functions become available to the script:

The code is on the page.

Finds the library relative to the script, so it works from any current directory. the expression on the page is the path of the file being run, and readlink dash F resolves it to a full path, following symbolic links. The shorter dollar sign open paren dirname dollar sign 0 close paren breaks when the script is run through a symbolic link in another directory, such as slash usr slash local slash bin slash deploy, because it looks for lib beside the link.

A library is only read, never run directly, so it doesn't need the executable bit. When a script grows into several libraries shared between repositories, it has usually outgrown Bash; My Bash Script Is Getting Out of Hand covers moving it to Python.

## Quick Recap.

name open paren close paren open brace close brace is the standard function syntax; the definition must run before the first call. Use local for every function variable; without it, variables are global. Function arguments work exactly like script arguments: dollar 1, dollar 2, dollar at.

Pass or fail through the exit code (return N); strings by printing them and capturing with dollar sign open paren dot dot dot close paren; globals only for several values, documented. Log to standard error, so log lines never mix with a function's printed result. main dollar sign at sign at the bottom of a script: the only line that runs directly, everything else is a definition.

Shared functions go in a library file, loaded with source from a path built on the expression on the page.
