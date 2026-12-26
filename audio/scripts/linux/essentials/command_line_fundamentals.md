---
title: "Command Line Fundamentals"
---

Substrate. Linux, The Command Line. Command Line Fundamentals.

[pause 1]

Every command shell works the same way at heart: type a command, get output. On Linux the shell is usually Bash, and most of its value lies in features that sit around the commands themselves: completion that finishes names for you, a searchable history of everything you've run, and operators that join commands into small programs.

Engineers who move quickly at a Linux prompt aren't faster typists; they lean on about a dozen of those features. This article starts with how a command line is put together, then covers the features in the order they pay off: completion, history, line editing, and chaining.

## Anatomy of a Command.

Before you can get fast, you need to understand what you're actually typing. Most Linux commands follow this structure:

In the figure: The command line ls dash L dash H slash var slash log split into its three parts: the command, ls, is what to run; the options, dash L dash H, are how to run it, here long format with human-readable sizes; the argument, slash var slash log, is what to run it on. Together they produce the output. Options usually start with a dash; arguments usually name a thing.

## Short Options versus Long Options.

Most commands offer two forms for every option: a compact single-character form (prefixed with dash) and a descriptive word form (prefixed with dash dash). They do the same thing.

Ls dash L. Short form.

Long form, same result.

Grep dash R error slash var slash log. Short form.

Grep dash dash recursive error slash var slash log. Long form, same result.

Short options can be combined. Long options cannot.

Ls dash L dash H dash T. Works, but verbose.

Ls dash L H T. Same thing, combined short options.

When to use which:

Short options in commands you type interactively, faster. Long options in scripts, self-documenting, much easier to read months later.

## Arguments: What the Command Acts On.

Arguments are the targets: files, directories, patterns, or other input. Some commands require them; most accept them.

Ls. Lists the current directory, no argument means default.

Ls slash etc. Lists slash etc, an explicit argument.

Ls slash etc slash var. Multiple arguments, lists both.

A warning: Order Matters.

Options typically come before arguments. Some commands are strict about this. When in doubt, follow the pattern command options arguments.

## Where You Might Have Seen This.

Tab completion in PowerShell is the same idea as in Bash: the shell, not the command, finishes names for you, and on Linux each tool can add its own completions (for git branches or systemctl service names) through a package called bash-completion.

Ctrl R history search works in PowerShell too, through its PS Read Line module; Bash adds history expansion (the expression on the page, the expression on the page), which reuses parts of earlier commands without retyping them.

The chaining operators double ampersand and double pipe mean the same in a Windows cmd dot exe batch file and in PowerShell 7 as in Bash: run the next command only if the previous one succeeded, or only if it failed.

## The Shell's Productivity Superpowers.

Four features do most of the work of saving keystrokes. All four are built into Bash on every Linux system, with nothing to install:

Tab Completion.

Why it matters: completion saves more typing than any other feature. It prevents typos, finishes paths you half remember, and shows what's available.

Key insight: if nothing happens when you press Tab, there's either no match or more than one. Press Tab twice to list the possibilities.

That listing is from the RHEL family, where slash etc slash sysconfig holds settings for many services. Debian and Ubuntu have no sysconfig; their equivalent files are in slash etc slash default.

History Search (Ctrl plus R).

Why it matters: the long commands are the ones worth not retyping. Ctrl R finds any command you've run before from a few of its characters, without scrolling through history line by line.

Key insight: type a few characters that only the command you want contains: a hostname, a service name, an unusual flag.

History Expansion.

Why it matters: often you want to re-run the last command with a small change, or reuse one of its arguments. History expansion does that in two or three keystrokes.

Sudo. the expression on the page is the entire previous command, here run again with sudo in front.

Cd. the expression on the page is the last argument of the previous command.

the expression on the page is the first argument of the previous command.

Key insight: sudo is the quickest fix for Permission denied, and it runs the previous command as root the moment you press Enter. Bash prints the expanded command, but only as it runs it. Add shopt dash S histverify to your home slash.bashrc and Bash puts the expanded command back on the prompt for you to check, and press Enter again, first.

Cursor Shortcuts.

Why it matters: fixing a mistake in the middle of a long command shouldn't mean retyping it. These shortcuts move and edit within the line from the keyboard:

Ctrl A. Jump to the beginning of the line.

Ctrl E. Jump to the end of the line.

Alt B. Jump back one word.

Alt F. Jump forward one word.

Ctrl W. Delete the word before the cursor.

Ctrl K. Delete from the cursor to the end of the line.

Ctrl U. Delete from the cursor back to the start of the line.

Ctrl L. Clear the screen (same as clear).

Key insight: Ctrl W deletes back to the previous space, so it removes a whole path or argument in one keystroke. (On macOS terminals, the Alt shortcuts may need the Option key set to act as Meta in the terminal's settings.)

## Navigating History Without Ctrl plus R.

Ctrl R covers most needs; the arrow keys, the numbered list and grep cover the rest:

↑. Previous command, the arrow keys scroll through history one command at a time.

↓. Next command.

History. View your full command history.

1003. Re-run a specific command from history by its number.

Search history for matching commands.

A tip: Persist History Across Sessions.

Bash keeps each session's history in memory and writes it to home slash.bash history when the shell exits. Two things go wrong with that. With several sessions open at once, a command typed in one doesn't appear in another until both have exited. And a session that never exits cleanly, because the machine crashed or the shell was killed, loses whatever it hadn't written. The default shell setup on Fedora, RHEL, Debian and Ubuntu already turns on histappend, so sessions add to the file rather than overwrite it; these settings close the remaining gaps:

Keep 10,000 commands in memory (the defaults are 500 in Bash itself, 1,000 on most distributions).

Keep 20,000 commands in home slash.bash history.

Don't record a command identical to the one before it, or one typed with a leading space.

Shopt dash S histappend. Add to the history file instead of overwriting it (already on by default in most distributions; harmless to repeat).

Write each command to the file as soon as it finishes, before the next prompt, keeping any PROMPT COMMAND the distribution already set.

After editing, run source home slash.bashrc to apply.

Danger: History records secrets.

Anything typed on a command line, including a password or token passed as an argument, is saved in home slash.bash history, and while the command runs, any user on the system can see it with ps. Don't put secrets on the command line: let the tool prompt for them, or read them from a file only you can read. A leading space keeps a command out of history (with ignoreboth), but it doesn't hide it from ps.

## Command Chaining.

Chaining joins commands on one line so that each runs, or doesn't, depending on how the one before it ended. That depends on exit codes, so they come first.

## Exit Codes: The Glue of Chaining.

Every command finishes with a numeric exit code: 0 means success, and anything else means failure:

You don't usually check dollar question mark directly in interactive sessions, but it's what the chaining operators use behind the scenes.

## The Three Chaining Operators.

;, Always Run Both.

Runs the second command regardless of whether the first succeeded.

Prints the date, then the uptime; the second runs whatever happened to the first.

Use it only when the second command doesn't depend on the first. When it does, a semicolon is a bug waiting to happen: the second step runs on top of a failed first one.

and and, Run Only on Success.

Runs the second command only if the first succeeded (exit code 0).

Mkdir home slash myapp double ampersand cd home slash myapp. cd only if mkdir succeeded, so you never end up working in the wrong directory.

Reload nginx only if its new configuration passes the test; a broken configuration never reaches the running server.

This is the pattern you'll see most in production scripts. It's defensive: if something fails early, the rest doesn't run.

, Run Only on Failure.

Runs the second command only if the first failed.

Prints the message only if the command failed.

Use for fallbacks, error messages, or default behavior.

## Combining Chains.

These operators compose naturally:

Create a directory, move into it, and start a Git repository; double ampersand stops the chain at the first failure.

Back up a config file, then edit it with sudoedit; the edit only starts if the backup succeeded. The Day One safety guide explains why the backup goes in your home directory.

A tip: Chain or Script?

If you find yourself writing the same chain more than twice, turn it into a shell script. But start with chains, they're fast to prototype and easy to reason about.

## Common Scenarios.

I Can't Remember the Full Path.

Use tab completion to explore.

You know the file is somewhere in slash var slash log but you can't remember the exact path.

Pattern: Tab twice to see options, type a few characters to narrow down, Tab to complete.

I Ran This Command Before.

Use Ctrl plus R to find it.

You ran a complex find command last week and want to run it again.

Pattern: Press Ctrl R, type something distinctive from the command (like the directory or a flag), hit Enter.

Permission Denied, Need Sudo.

Use! to avoid retyping.

Pattern: sudo re-runs the refused command as root. Check what it expands to before relying on it (see histverify above).

Long Command With a Typo.

Use cursor shortcuts to fix it without retyping.

You typed a long command but the path at the beginning is wrong.

Tail dash F slash var slash lgo slash nginx slash access dot log. You typed slash var slash lgo by mistake. Ctrl A jumps to the start of the line, and Alt F four times moves the cursor to just after lgo (Bash counts tail, f, var and lgo as words). Ctrl W then deletes back to the previous space, removing slash var slash lgo, and you type slash var slash log.

Pattern: Ctrl A to jump to the start, Alt F to hop over words, Ctrl W to delete back to a space and retype.

## Quick Recap.

The fundamentals from this article:

Command anatomy: COMMAND OPTIONS ARGUMENTS, short options combine (dash L H T), long options self-document (dash dash human readable). Tab completion: one Tab to complete, two Tabs to list every possibility. Ctrl plus R: find any previous command by typing a few characters. History expansion: sudo (repeat last command), cd (last argument), 1003 (by number); histverify shows the expansion before it runs.

History hygiene: history dash eh in PROMPT COMMAND saves every command at once; never type secrets on a command line. Cursor shortcuts: Ctrl A slash E to navigate, Ctrl W to delete back to a space, Ctrl L to clear. Chaining: semicolon (always), double ampersand (on success), double pipe (on failure), the backbone of shell automation.
