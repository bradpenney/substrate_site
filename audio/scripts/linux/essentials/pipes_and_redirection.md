---
title: "Pipes and Redirection"
---

Substrate. Linux, Text and Pipelines. Pipes and Redirection.

[pause 1]

The most useful Linux one-liners are rarely one clever command. They're several simple ones connected: the expression on the page lists the ten addresses causing the most server errors, and each stage does one small job.

This article starts with the three streams every process has, then covers redirecting them to and from files, connecting commands with pipes, and the handful of tools that do most of the work inside a pipeline.

## Where You Might Have Seen This.

PowerShell pipelines (the expression on the page) have the same shape, with one big difference: PowerShell passes objects with named properties, and Linux passes plain text. Any Linux tool can read any other's output, but you pick fields out of the text yourself, by column position or pattern, instead of asking for a property by name.

The redirection operators greater than, double greater than and two greater than work much the same in Windows cmd dot exe and PowerShell as in Bash, so most of the syntax below will already look familiar.

## Standard Streams: The Foundation.

Every Linux process starts with three numbered streams, called file descriptors, already open:

In the figure: A command with its three standard streams. stdin, file descriptor 0, reads from the keyboard or a pipe and can be redirected with input dot txt. stdout, 1, goes to the screen or a pipe and can be redirected with out dot txt. stderr, 2, goes to the screen even when stdout is piped, and can be redirected with 2 err dot log. All three at once: command input dot txt out dot txt 2 err dot log.

The page has a table here of three streams. For each one, it gives the number, the default, and what goes here.

In a terminal, standard output (stdout) and standard error (stderr) both appear on screen, mixed together. They're still separate streams, though, and redirection and pipes can send each one somewhere different. Keeping errors on their own stream is what lets a pipeline process the results while the errors still reach you.

## Redirection: To and From Files.

Redirection changes where a stream goes: from the terminal to a file, or from a file to a command's input. The shell sets it up before the command starts, so the command itself never knows. Each card covers one operator:

Output Redirection.

It captures a command's output in a file, to keep, compare later, or send to someone.

Create or overwrite the file.

A warning: greater than overwrites without warning.

greater than empties an existing file before the command even starts, with no confirmation. If report dot txt existed, its contents are gone.

Bash can refuse to overwrite existing files in interactive sessions:

Set dash O noclobber. Turn it on; add the line to home slash dot bashrc to keep it.

Now fails with cannot overwrite existing file.

the expression on the page overwrites anyway, deliberately.

Append Redirection.

It adds to the end of a file instead of replacing it, for logs and anything that accumulates.

Build a history over time.

Group several commands with open brace semicolon close brace and append all their output with a single redirect. The spaces inside the braces and the final semicolon are required.

Input Redirection.

It feeds a file to a command's standard input. Most tools also accept a file name, but a few read only from standard input, and less than is how you give them a file.

tr translates characters and takes no file arguments: it reads only standard input.

Prints just the count, because wc never sees a file name.

Wc dash L access dot log. Prints the count followed by the file name, which is harder to use in a script.

stderr Redirection (2).

greater than redirects only standard output, so errors still print to the terminal. two greater than redirects stream 2, the errors.

Discard errors, keep results. slash dev slash null accepts anything written to it and throws it away.

Save errors to a file.

Results and errors to separate files.

Both to one file. two to ampersand one points stream 2 at wherever stream 1 points at that moment, so order matters: greater than all dot txt two to ampersand one sends both to the file, but two to ampersand one greater than all dot txt points errors at the terminal first and only then moves standard output to the file.

Bash's shorthand for the same thing.

## Combining Redirections.

Real scripts rarely use just one redirect operator; output, errors and a live view on screen usually need handling in the same command:

Save the output to a file and show it on screen: tee copies its input to the file and to its own output.

Run a long job and keep results and errors apart. Discarding a long job's errors with 2 slash dev slash null throws away the one thing you'll want if it fails.

Both streams into one file, in the order they happened.

The same, while also watching it live.

## Here Documents and Here Strings.

Scripts sometimes need to write a whole file, such as a small configuration file or a systemd unit, without shipping a separate template. A chain of echo, double greater than file lines works but is painful to write and edit. A here document puts the file's text inline in the script:

The code is on the page.

Everything between less than less than EOF and the matching EOF, alone on its line, becomes the command's standard input. The first example writes a file you own with cat. The second writes a root-owned file through sudo tee, because sudo cat double less than EOF greater than file fails: the shell sets up the greater than redirect as you, before sudo ever runs. greater than slash dev slash null stops tee from echoing the whole file back to the screen.

Quoting the marker (EOF) matters. Without the quotes, the shell expands dollar variables, dollar sign open paren commands close paren and backslashes inside the text before writing it, which silently changes any file that contains a dollar sign, such as nginx configuration (dollar host, dollar remote addr). Use the unquoted form only when you want variables filled in.

For a single line, a here string (less than less than less than) passes a string to a command's standard input:

Search a variable's contents without writing it to a file.

Not base64 less than less than less than dollar sign TOKEN: a here string always adds a newline at the end, so that form encodes the token plus a newline, a classic cause of credentials that look right and don't work. printf percent S writes the value exactly.

## Pipes: Command to Command.

A pipe (pipe) connects the standard output of the command on its left to the standard input of the command on its right. Both commands run at the same time, and data flows through as it's produced, with no temporary file in between:

ls produces the directory listing, the pipe (pipe) sends it to less, and less lets you scroll through it.

## Building Pipelines.

Pipelines can have as many stages as you need. The example below works on a copy of an nginx access log in the current directory; the live one, slash var slash log slash nginx slash access dot log, usually needs sudo to read. Each line adds one stage:

Head -3 access dot log. Look at a few lines first, to see the format.

Grep single quote 500 single quote access dot log. Keep only lines containing 500, the status code for a server error. grep reads the file itself; cat access dot log pipe grep would add a process for nothing.

Keep just the first field, the client's IP address.

Sort them, so identical addresses sit next to each other.

Collapse each run of identical lines into one, with a count.

Sort by that count, largest first (dash N numeric, dash R reversed).

Keep the top 10.

That's how investigation pipelines get built: one stage at a time, checking the output before adding the next.

One refinement: grep single quote 500 single quote matches 500 anywhere on the line, including a response that happened to be 500 bytes long. In nginx's default log format the status code is the ninth space-separated field, so the expression on the page does the filtering and the extraction in one exact step.

## The Essential Pipeline Tools.

These commands are built to work in pipelines. Several look interchangeable at first, so the table matches each job to its tool before the tabs cover each one:

The page has a table here. It gives what to reach for, depending on what you need to do.

There are four to cover here.

First: grep: Filter Lines.

Keep only the lines that match a pattern. grep covers it in depth.

Lines containing Failed in the journal since the last boot.

Grep dash V nologin slash etc slash passwd. dash V inverts the match: accounts whose shell isn't nologin. grep reads a file directly, so there's no need for cat in front of it.

ps aux pipe grep nginx is a common way to find processes, but it also lists the grep command itself, because its own command line contains nginx. pgrep dash eh nginx asks the right question directly.

Next: sort: Sort Lines.

Sort lines alphabetically or numerically.

Sort names dot txt. Alphabetical.

Human-readable sizes, largest first.

Sort dash N numbers dot txt. Numeric sort.

Sort dash U file dot txt. Sort and remove duplicates.

Next: uniq: Remove Duplicates or Count.

Collapse runs of adjacent identical lines, or count them. Because it only compares neighbors, it almost always follows sort.

Each distinct line once.

Each distinct line with its count.

Only lines that appear more than once.

uniq compares whole lines, so lines that differ only by a timestamp all count as different. Cut the varying part away first (with awk or cut) before counting.

Last: wc: Count.

Count lines, words, or characters.

How many entries in slash etc?

Grep dash C single quote 404 single quote access dot log. How many lines contain a 404? grep dash C counts its own matches, so it needs no wc.

How many bytes?

The four tools above filter, sort, deduplicate and count. Five more reshape, rewrite or copy a stream instead of narrowing it:

There are five to cover here.

First: awk: Extract Fields.

Pick out columns from text and, if needed, filter, calculate or reformat as it goes. By default awk splits each line on runs of spaces and tabs, which suits command output aligned in columns. Choose it over cut as soon as you need more than selecting columns.

The user and process ID columns.

Filesystems more than 80 percent full: 5 0 turns 83 into the number 83.

Username and UID; -F splits on colons instead of spaces.

Next: sed: Find and Replace.

Rewrite text as it streams past: substitute, delete, or print particular lines.

Sed s slash 8080 slash 9090 app dot conf. Print app dot conf with the first 8080 on each line replaced by 9090 (add g at the end, s slash 8080 slash 9090 slash g, to replace every one). The file itself is untouched: sed writes to standard output.

Print only lines 10 through 20: dash N turns off the default printing, and p prints the addressed lines.

Print the file without its comment lines.

sed dash I edits the file in place instead, with no undo. Preview the command without dash I first, and use -i dot bak to keep a copy of the original.

Next: cut: Extract Columns.

Pick out fields by a single delimiter character, or characters by position. Simpler than awk when the delimiter is consistent and you only need selection. Unlike awk, it treats every delimiter as a separate field boundary, so it suits files like slash etc slash passwd and not output padded with runs of spaces.

Cut -d -f1 slash etc slash passwd. The first field: usernames.

Cut -d -f13 slash etc slash passwd. Username and UID.

The first 10 characters of each line: the permission string.

Next: tee: Split Output.

Write the stream to a file and pass it on down the pipeline, to save an intermediate result.

Saves the file list and prints the count.

Saves everything to output dot txt and passes it on, where grep keeps only the errors.

Last: head or tail: Limit Output.

Keep only the first or last N lines; common at the end of a pipeline.

The header line plus the 5 processes using the most CPU.

The header plus the 9 most recently modified entries.

Tail dash N 100 access dot log. The last 100 lines.

A tip: awk and sed are languages of their own.

The awk and sed examples above are one-liners. Both are complete languages: awk has variables, functions and control flow, organized as pattern-and-action rules, and sed has its own addressing, branching and a second buffer for multi-line edits. Each has a book of its own, sed and awk (Dougherty and Robbins) and The AWK Programming Language (Aho, Kernighan and Weinberger), and both are worth learning properly once a one-liner stops being enough.

## stderr in Pipelines.

Pipes carry only standard output. Standard error bypasses the pipe and still goes to the terminal:

Errors print to the screen; only successful results go to wc.

To send errors through the pipe too, or to discard them, redirect stream 2 before the pipe:

Count everything, error lines included. Bash also accepts the expression on the page as shorthand for 2 greater than ampersand 1 pipe.

Discard the errors and count only the results.

## Real-World Pipeline Patterns.

Each tool above does one small thing. Chained together during an incident, they answer specific questions quickly; these tabs cover four common ones:

There are four to cover here: Log Analysis, Process Investigation, Disk Space Investigation, and Config File Work.

First: Log Analysis.

Which clients cause the most not found responses, and how errors spread over the day:

The 10 addresses with the most 404 responses.

Error-level journal entries per hour over the last day. dash P err selects by priority instead of searching for the word error, dash O short-iso starts each line with a timestamp like 2026-12-18 T15, and cut -c1-13 keeps only the date and hour, so uniq dash C counts per hour instead of per second.

Next: Process Investigation.

Find what's using resources:

The header plus the 5 processes using the most memory.

Ps dash U nginx dash O pidrssetimeargs. Every process running as nginx (www-data on Debian and Ubuntu), with its memory in kilobytes, its running time and its full command line.

What's listening on port 8080. dash P shows the owning process, which needs sudo for other users' processes.

A one-line count of TCP connections by state.

Next: Disk Space Investigation.

Find what's using the disk:

The largest directories in slash var.

The largest files on the root filesystem.

Log files written to in the last day, largest first.

Finding Files explains dash xdev, the size rounding rule, and why dash exec du dash H curly braces plus beats piping into xargs ls.

Last: Config File Work.

Read configuration files without the comments:

Only the active lines: dash V drops lines that are comments (hash, possibly indented) or blank.

The distinct setting names in use.

What the running configuration actually says. Current sshd config files pull in extra files from slash etc slash ssh slash sshd config dot d, so reading one file can miss the setting that wins; sshd dash capital T prints the final, combined configuration.

## Quick Recap.

Three streams: stdin (0), stdout (1), stderr (2): redirect each independently. greater than overwrites; double greater than appends: the most common mistake is using greater than when you meant double greater than. 2 slash dev slash null: silence errors; ubiquitous in find and other commands that hit permission-denied directories.

two to ampersand one: merge stderr into stdout; essential when capturing all output to a file. pipe pipes only stdout: to include stderr, add two to ampersand one before the pipe. Here documents: quote the marker (less than less than EOF) unless you want variables expanded; sudo tee file greater than slash dev slash null to write as root.

Build pipelines incrementally: add one stage at a time, verify output, then extend. Core toolkit: grep, sort, uniq dash C, wc dash L, head, tail, awk, sed, cut, tee; most of them read files directly, so cat file pipe is rarely needed.
