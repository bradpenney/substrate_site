---
title: "Safe Exploration"
---

Substrate. Linux, First Day on a Server. Safe Exploration.

[pause 1]

The quickest way to learn an unfamiliar server is to look around it: where the application lives, what its configuration says, and what its logs have recorded. Looking is safe as long as every command you run only reads, and the worry about breaking something is a good instinct to keep while you learn which commands those are.

This article sorts commands into the ones that only read and the ones that change things, then covers the read-only tools for directories, for files of any size, and for logs that are still being written.

## The Exploration Workflow.

Every command in this article sits inside the read-only zone:

In the figure: Two zones. Inside the read-only zone, which changes nothing: look at directories with ls dash L eh and tree dash capital L 2; read files with cat, less, head and tail; watch a log live with tail dash F. Outside it, commands that change things and wait for later: rm, mv, cp, chmod and chown, systemctl restart, the vim and nano editors, the and redirects, and sudo anything.

## The Golden Rule: Read, Don't Write.

The two tabs below list the same split as the figure: commands that only read, and commands that change something:

There are two to cover here: Safe Commands (Read-Only) and Dangerous Commands (Modify Data).

First: Safe Commands (Read-Only).

These commands only read data, so you can use them freely:

ls: what it does, List files and directories; safety level, Completely safe.

tree: what it does, Show directory structure; safety level, Completely safe.

cat, less: what it does, View file contents; safety level, Completely safe.

head, tail: what it does, View beginning or end of files; safety level, Completely safe.

pwd, cd: what it does, Check or change location; safety level, Completely safe.

whoami, id: what it does, Check your identity; safety level, Completely safe.

Second: Dangerous Commands (Modify Data).

These commands change things, so leave them out of exploration:

rm: what it does, Delete files; why it's dangerous, Cannot be undone.

mv: what it does, Move or rename files; why it's dangerous, Can overwrite files.

cp: what it does, Copy files; why it's dangerous, Silently overwrites a file already at the destination.

chmod, chown: what it does, Change permissions; why it's dangerous, Can break access control.

systemctl restart slash stop: what it does, Modify services; why it's dangerous, Can disrupt service.

vim, nano: what it does, Open editor; why it's dangerous, Might accidentally save changes (use less to read instead).

greater than or double greater than: what it does, Redirect output to file; why it's dangerous, Can overwrite or create files.

sudo anything: what it does, Run as root; why it's dangerous, Maximum impact if wrong.

## Exploring Directories.

Directories come first, because knowing what's in one tells you which files are worth opening.

## Look Before You Leap.

Before going into a directory, list what's there:

Ls dash L eh slash var slash log.

The dash L eh flags give you the full picture:

dash L: long format (permissions, owner, size, date). dash eh: also show hidden files (names starting with dot).

## What Those Columns Mean.

Understanding Your Permissions decoded the permission string; here's the whole ls dash L eh line, column by column:

The page shows it.

For exploration, focus on: filename, size, and last modified date. These tell you what's here, how big it is, and how recent it is.

## Explore Directory Trees.

tree shows a directory's structure without opening any files:

Tree slash var slash www dash capital L 2. dash capital L 2 limits the output to 2 levels deep. Without a depth limit, tree lists every subdirectory, which on a large application directory can mean thousands of lines.

A tip: tree Not Installed?

Minimal servers often don't have tree. find lists the directories to the same depth:

Find slash var slash www -maxdepth 2 dash type d.

## Reading Files Safely.

Which reading tool to use depends on the file's size, and on whether you want all of it or just one end.

## Quick Peek at Small Files.

cat prints a whole file to the terminal, which is exactly right for a file of a few lines:

The command is on the page.

On a large file, cat scrolls thousands of lines past faster than you can read them. Check the size with ls dash L first.

## Browse Large Files.

For anything more than a screenful, use less, which shows one page at a time. slash etc slash services, the list of well-known network port numbers, is a good file to practice on: every account can read it, on every distribution, and it runs to thousands of lines:

Less slash etc slash services.

Navigation in less:

Space: Page down.

b: Page up.

g: Go to beginning.

G: Go to end.

slash pattern: Search forward.

n: Next search match.

q: Quit.

## View Just the Beginning or End.

Often you don't need the entire file: the start shows its format, and the end shows its most recent activity.

There are three to cover here: Beginning (head), End (tail), and Headers plus Recent.

First: Beginning (head).

When to use this:

Check file format or headers (CSV files, config files). See the shebang line in scripts (slash bin slash bash). Preview what a file contains without opening it all. Check documentation structure (README files, man pages).

Head dash N 20 slash var slash log slash nginx slash access dot log.

Head slash etc slash hosts.

Next: End (tail).

When to use this:

Most common: view recent log entries (logs add new lines at the end). See the latest errors or activity. Check if a process recently wrote to a file. Find the current state versus historical data.

Tail dash N 20 slash var slash log slash nginx slash access dot log.

Tail slash var slash log slash nginx slash error dot log.

Application logs like these are often readable by more accounts than the system logs. If one gives Permission denied, Understanding Your Permissions explains why, and who to ask.

Last: Headers plus Recent.

A tip: Advanced Pattern, Don't Worry About Memorizing This.

This is a handy trick once you're comfortable with head and tail. For Day One, the basic commands are enough.

When to use this:

See column headers plus the most recent entries (filesystem usage, process lists). Check table structure and latest data without scrolling through everything. Common pattern: Show me what the columns mean and the last few entries.

open brace dot dot dot semicolon close brace groups commands so they share one input. read dash R header takes exactly one line (the column headings) and echo prints it; tail dash N 3 then gets everything after it and prints the last three lines.

What you see: the header row explaining the columns, then just the last 3 filesystem mounts, skipping everything in between.

The same pattern works on any command that prints a table with a header row:

The command is on the page.

You'll sometimes see this written with head dash N 1 in place of read. That version only works by luck: head reads a large block from the pipe to find the first line, and the lines it doesn't print are gone, so tail often gets nothing. read takes one line and leaves the rest.

## Follow a File in Real-Time.

Watching a log as it's written lets you see a request arrive, or an error appear, the moment it happens:

Using tail dash F (most common):

Tail dash F slash var slash log slash nginx slash access dot log.

New lines appear as they're written. Press Ctrl C to stop.

Using less plus F key:

If you're already viewing a file in less, press F to enter follow mode (same as tail dash F). Press Ctrl C to stop following and return to normal less navigation.

When to use which:

Use tail dash F when you know you want to follow from the start. Use less plus F when you're browsing a file and decide you want to follow it.

## Safe Exploration Checklist.

Before running any command, check it against these questions:

Does this command have rm, mv, or greater than in it?: Stop. Review carefully.

Does this require sudo?: Double-check you need it.

Am I opening an editor (vim, nano)?: Be careful not to save accidentally.

Does this command modify a service?: Don't run it during exploration.

Am I only reading or viewing data?: Go ahead.

## Common Day One Exploration Tasks.

Three questions come up on almost every first visit, and each tab answers one:

There are three to cover here.

First: What's in This Directory?

ls dash L eh answers it in one command:

Ls dash L eh.

Look for:

Files and directories (first column: dash equals file, d equals directory). File sizes (helpful to know before opening). Last modified dates (when was this last touched?)

Next: Where Are the Logs?

The system's own logs live in slash var slash log, but their names depend on the distribution family:

Ls dash L eh slash var slash log.

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

messages: general system messages. secure: logins, sudo use, and other authentication events. dnf dot log: package installs and updates. audit: the security audit log.

messages and secure are readable only by root (-rw-------), so less slash var slash log slash messages gives a regular account Permission denied.

Now, for Debian or Ubuntu.

syslog: general system messages. auth dot log: logins, sudo use, and other authentication events. kern dot log: kernel messages. dpkg dot log and apt: package installs and updates.

These are readable by root and the adm group. Debian 12 and later no longer install rsyslog, the service that writes them, by default, so on a newer Debian server they may not exist at all.

Applications usually add their own directories alongside these (nginx, httpd or apache2, and so on). Whatever the family, if the system log files are missing or unreadable, the same messages are in the systemd journal, which Reading Logs covers.

Last: What's in This File?

Pick the tool by the file's size:

Quick peek at a small file:

Cat slash etc slash hostname.

Browse a larger file:

Less slash etc slash services.

See just the end (for logs):

Tail dash N 20 slash var slash log slash nginx slash access dot log.

## Day One Exploration Cheat Sheet.

The commands from this article, by task:

The page has a table here of five tasks. For each one, it gives the safe commands, what to look for, and what to avoid.

Golden rule: If you're just looking, you're safe. If you're changing, stop and think.

## Quick Recap.

The golden rule: Read-only commands can't break things. Stay in that lane during Day One.

Navigate: ls dash L eh to list, tree dash capital L 2 for structure. Read files: cat for small files, less for large ones, head or tail for beginning or end. Watch live: tail dash F to follow a log as it's written. Before you open: run ls dash L filename first; the size tells you whether cat will do or you need less.

Permission denied on a log: normal for system logs on a developer account; the journal is the next place to look.

See the cheat sheet above for a full command reference.
