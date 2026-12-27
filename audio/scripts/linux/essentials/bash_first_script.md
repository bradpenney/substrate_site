---
title: "Your First Bash Script"
---

Substrate. Linux, Bash Scripting. Your First Bash Script.

[pause 1]

A sequence of commands typed by hand more than twice is usually worth saving as a script. A Bash script is that sequence in a file: it runs the same way every time, and anyone else, or any scheduler, can run it too.

This article writes a first script, then covers the three things that decide how it runs: the shebang line, the executable bit, and the directory it's installed in. The rest of the series builds on it: variables, arguments, conditions, loops and functions.

## Where You Might Have Seen This.

A Bash script plays the same role as a Windows dot bat file: commands saved in a file, run top to bottom. The one shift to make early is that Bash decides true and false by a command's exit code, 0 for success, rather than by comparing values, and every if in later articles builds on that.

## A First Script.

This script prints a short summary of the machine it runs on. Save it as system-info dot sh:

The code is on the page.

Run it with bash system-info dot sh, and it prints something like this:

The page shows it.

Three things to notice:

dollar sign open paren dot dot dot close paren runs a command and puts its output in place, inside the string; Variables and Quoting covers it in depth. Everything that works at the prompt works in a script: pipes, awk, redirection. There's no main function. Bash runs the file from top to bottom, one command at a time.

## The Shebang Line.

The first line, slash usr slash bin slash env bash, is the shebang (from hash-bang, the shebang characters). When a script is run as a program, the kernel reads that line and starts the named interpreter with the script's path as its argument. To Bash itself the line is just a comment. The four common choices behave differently:

There are four to cover here.

First: shebang slash usr slash bin slash env bash.

Runs env, which finds bash by searching PATH. That matters where bash isn't at slash bin slash bash: the BSDs install it under slash usr slash local slash bin, NixOS has no slash bin slash bash at all, and on macOS slash bin slash bash is the old version 3.2, so env picks up a newer one installed with Homebrew. The cost is that the interpreter depends on the caller's PATH. The usual choice for scripts that might run anywhere.

Next: shebang slash bin slash bash.

The fixed path to bash, which exists on every mainstream Linux distribution. It doesn't depend on PATH, which makes it the safer choice for scripts run as root or by system services, where a different bash earlier in PATH shouldn't be able to take over.

Next: shebang slash bin slash sh.

The POSIX shell, which isn't necessarily Bash: on the RHEL family slash bin slash sh is Bash in POSIX mode, but on Debian and Ubuntu it's dash, a smaller and faster shell. Bash features such as double square brackets, arrays and process substitution fail under dash. Use slash bin slash sh only for scripts written, and tested, as strict POSIX shell.

Last: No shebang.

What happens depends on who starts the script. Bash runs it with Bash. zsh, and programs that use the C library's execvp to start commands, run it with slash bin slash sh: dash, on Debian and Ubuntu. Programs that call the kernel directly get an error: Python's subprocess reports Exec format error, and so does systemd. The same file can work at your prompt and fail everywhere else.

The rule of thumb: always include a shebang. Use slash usr slash bin slash env bash for scripts you share, and slash bin slash bash for scripts that run as root or from a system service.

## Making It Executable.

New files are created without execute permission, so running a script directly takes two steps:

Chmod x system-info dot sh. Dot slash system-info dot sh.

chmod x adds execute permission; File Permissions explains the permission bits and why new files start without it. The dot slash matters because the shell searches PATH only for command names without a slash. dot slash system-info dot sh contains one, so the shell runs that exact file, from the current directory. Plain system-info dot sh would be searched for in PATH, and the current directory isn't in it, so it wouldn't be found.

A warning: Read Scripts Before Running Them.

Installation instructions often say to download a script, chmod x it and run it, or pipe it straight from curl into bash. The script runs with all of your permissions, or root's under sudo. Read it first.

## Running Without chmod plus x.

You can also run a script by passing it directly to bash:

Bash system-info dot sh.

This works without the executable bit, and it ignores the shebang line: the script runs with Bash whatever its first line says. That's useful for a quick test, but scripts you install or share should be executable, so they run with the interpreter they name.

## Checking a Script Before It Runs.

Two checks catch most mistakes before a script runs. bash dash N parses the script without running it and reports syntax errors. ShellCheck goes much further: it flags unquoted variables, commands whose failures go unnoticed, and many other common bugs, each with an explanation and a link to its wiki page.

The page has the details for RHEL or Fedora and Debian or Ubuntu.

On RHEL, ShellCheck comes from EPEL. Run it on every script in this series; many of its warnings are about quoting, which the next article explains.

## Where to Store Scripts.

Where a script lives determines who can run it and how easily:

In the figure: A decision for where to store a finished script, by who needs to run it. Just you: home slash dot local slash bin, already on PATH on most distributions. Every user on this box: slash usr slash local slash bin, which survives package updates. Your whole team: slash opt slash company slash bin, added to PATH via slash etc slash profile dot d.

There are three to cover here: Personal Scripts, System-Wide Scripts, and Team Scripts.

First: Personal Scripts.

For scripts only you need to run, use home slash dot local slash bin, the standard per-user directory for programs (man file-hierarchy describes it):

The command is on the page.

install copies the file and sets its mode in one step; dropping the dot sh lets you run it as system-info. Fedora's default home slash dot bashrc puts home slash dot local slash bin (and home slash bin) on PATH, and Debian's and Ubuntu's default home slash dot profile does the same at login if the directory exists, so you may need to log in again after creating it. Check with echo PATH, and if it's missing, add this to home slash dot bashrc:

The command is on the page.

Now system-info runs from any directory, without dot slash.

Next: System-Wide Scripts.

For scripts that all users on the system should access:

The command is on the page.

slash usr slash local slash bin is on every user's PATH, and the package manager never writes to slash usr slash local, so nothing there is overwritten by an update. slash usr slash bin belongs to the package manager: a file you put there can be overwritten, or can block a package from installing.

Last: Team Scripts.

For shared tooling in a team environment:

The code is on the page.

slash opt slash name is where the Filesystem Hierarchy Standard puts add-on software, which keeps team tooling separate from the system's own. The last line adds the directory to every user's PATH at their next login. It adds it at the end, so a team script can never take the place of a system command with the same name. Scripts in slash etc slash profile dot d apply to login shells only, so cron jobs and services need the full path. Across more than a handful of machines, team scripts are better packaged (as an RPM or dot deb) or deployed by configuration management, so every machine gets the same version.

## Quick Recap.

The shebang line tells the kernel which interpreter runs the script; always include one. slash usr slash bin slash env bash to share, slash bin slash bash for root and services, and never slash bin slash sh for Bash code. chmod x script dot sh makes the file executable; dot slash script dot sh runs it from the current directory.

bash script dot sh runs a script without the executable bit, ignoring its shebang; useful for a quick test. bash dash N checks syntax; shellcheck catches the common bugs. home slash dot local slash bin for personal scripts, slash usr slash local slash bin for every user, slash opt slash company slash bin for team tooling; install with install dash M 755.
