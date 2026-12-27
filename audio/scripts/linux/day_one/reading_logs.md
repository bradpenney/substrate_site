---
title: "Reading Logs Like a Pro"
---

Substrate. Linux, First Day on a Server. Reading Logs Like a Pro.

[pause 1]

Something broke. The app is throwing errors, users are complaining, and the first request from the team is can you check the logs? On an unfamiliar server, that means files full of timestamps and terse messages, with no obvious place to begin.

Almost every production investigation starts here, because the logs are the system's own record of what it was doing when things went wrong. This article covers where that record lives, how to read the two kinds of log (the systemd journal and plain log files), and how to narrow thousands of lines down to the few that explain the failure.

## The Investigation Workflow.

Investigating with logs is a narrowing loop: start with the service's own logs, filter, and look again until a pattern shows.

In the figure: Investigating with logs. Something is broken: start with the service's own logs, journalctl dash U nginx, then errors only, journalctl dash P err. If a pattern shows, narrow to the moment it broke with journalctl dash dash since and dash dash until, and find the root cause. If not, check the flat-file logs with tail slash var slash log slash app, search inside them with grep dash I error, and look again.

## Where Are the Logs?

On current Linux distributions, logs come from two places, and knowing which to check first saves time.

The systemd journal. systemd is the program that starts and supervises services on almost every modern distribution, and its logging component, systemd-journald, collects what every service prints, the kernel's messages, and systemd's own record of services starting, stopping and crashing. journalctl is how you read it. For anything involving a service, start here.

Plain log files in slash var slash log are written by applications that manage their own logging. Web servers such as nginx and Apache keep their detailed request and error logs this way, as does a lot of application code, so for those the journal shows only startup messages and the files hold the rest.

The system's own log files differ by distribution family:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

RHEL, Rocky Linux and AlmaLinux install rsyslog, a service that copies journal messages into text files: general messages go to slash var slash log slash messages and authentication events to slash var slash log slash secure. Both are readable only by root. If they're missing on your server, it logs to the journal alone.

Now, for Debian or Ubuntu.

Ubuntu installs rsyslog, which writes general messages to slash var slash log slash syslog and authentication events to slash var slash log slash auth dot log, readable by root and the adm group. Debian 12 and later no longer install rsyslog by default, so on a newer Debian server those files may not exist; the same messages are in the journal.

Either way, the journal has everything, which is why this article starts with it. The SSH service is a good example of the family differences: it's called sshd on the RHEL family and ssh on Debian and Ubuntu.

Here is where to start, depending on what you are investigating.

A system service (nginx, SSH, your app): journalctl dash U servicename.

Authentication failures: journalctl dash U sshd (RHEL family) or journalctl dash U ssh (Debian or Ubuntu).

Kernel or hardware events: journalctl dash K.

App log files (nginx access logs, custom logs): tail, grep on slash var slash log slash appname.

Not sure where to start: journalctl dash P err dash dash since 1 hour ago.

Application-specific log files often live in:

slash var slash log slash appname. slash opt slash appname slash logs. slash home slash appuser slash logs. Wherever the app was configured to write them.

Ask your team: Where do the application logs live? Every app is different.

## journalctl, System and Service Logs.

journalctl reads the journal for every service systemd manages, so there's no log file path to find for each one. Reading other services' entries does need the right group, though:

A tip: Access Requirements.

Without extra permissions, journalctl shows only your own user's entries, and system services' entries are simply missing. Members of the systemd-journal group can read the whole journal, and many distributions extend that to the administrators' group (wheel or adm). If your output looks suspiciously empty, check id, then either use sudo journalctl or ask to be added to systemd-journal, which grants read access to the journal and nothing else.

## Logs for a Specific Service.

dash U (for unit, systemd's name for a service) narrows the journal to one service, with no hunting for the right log file:

Journalctl dash U nginx.

Journalctl dash U myapp.

The SSH service is one of the places the two families differ:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

Journalctl dash U sshd.

Now, for Debian or Ubuntu.

Journalctl dash U ssh.

A wrong unit name isn't an error: journalctl just prints dash dash No entries dash dash. If a service seems to have logged nothing, check its exact name with systemctl list-units dash dash type service.

## View All Recent Logs.

With no filter, journalctl shows everything; dash N limits it to the most recent entries:

Journalctl dash N 50.

That's the last 50 entries, from every service.

## Follow Logs in Real-Time.

dash F (follow) keeps the output open and prints new entries as they arrive:

Journalctl dash F.

It works like tail dash F, but across the whole journal at once. Add dash U servicename to follow one service, and press Ctrl C to stop.

## Show Only Errors and Warnings.

Every journal entry has a priority, and dash P shows entries at a given priority and everything more severe:

Journalctl dash P err.

The priorities, from most to least severe, are emerg, alert, crit, err, warning, notice, info and debug. dash P err shows the first four; use dash P warning to include warnings as well.

## Logs Since a Specific Time.

dash dash since and dash dash until take a time, a date and time, or plain words:

Journalctl dash dash since 1 hour ago.

Journalctl dash dash since today.

How far back you can go depends on where the journal is stored. Many servers keep it on disk, so it survives a reboot; some keep it only in memory, so each reboot starts it fresh. journalctl dash dash list boots shows which: a single line means only the current boot is available. The same applies to journalctl dash K, which shows kernel messages from the current boot unless you ask for an earlier one with dash B -1.

## Combine Service, Time, and Priority.

The filters combine, which is usually the right first command for a service problem:

The command is on the page.

One command narrows by service, time and severity at once.

## Reading Common Log Formats.

Before reaching for tail or grep, it helps to know what you're looking at. Log formats vary by application; these are the three you'll meet most:

There are three to cover here: Syslog Format, Nginx Access Log, and Nginx Error Log.

First: Syslog Format.

General system events follow this format, both in the rsyslog files and in journalctl's default output:

The page shows it.

Here are four parts and, for each one, the meaning.

Jan 15 14 port 23 port 45: Timestamp.

prod-web-01: Hostname (useful when logs from several servers are collected in one place).

nginx 1234: Service name and process ID.

Everything after colon: The actual message.

Next: Nginx Access Log.

Every HTTP request to your server leaves a line here:

The page shows it.

Here are five parts and, for each one, the meaning.

192 dot 168 dot 1 dot 50: Client IP address.

the expression on the page: Timestamp.

GET slash api slash users HTTP slash 1 dot 1: HTTP method, path, and protocol.

200: HTTP status code.

1234: Response size in bytes.

What to look for:

4xx codes: client errors (404 not found, 401 unauthorized). 5xx codes: server errors (500 internal error, 502 bad gateway).

Grep 500 single quote slash var slash log slash nginx slash access dot log.

Last: Nginx Error Log.

When something goes wrong on the server side, it ends up here:

The page shows it.

Unlike access logs, error logs describe the problem: the error level and the message say directly what went wrong. Here, nginx couldn't reach its upstream, the application it forwards requests to, which usually means that application is down or listening somewhere else. Look for words like failed, refused, timeout and upstream.

## Flat File Log Commands.

Applications that write their own files, such as nginx's access and error logs, are read with the same small set of tools. Each tab covers one job:

There are four to cover here: View Recent Entries, Watch Live, Browse Large Files, and Check the Start.

First: View Recent Entries.

When to use: something just broke and you want to see the last few dozen log lines.

The most recent entries are at the bottom of a log file, so start there:

Tail dash N 20 slash var slash log slash nginx slash error dot log.

Tail dash N 100 slash var slash log slash nginx slash error dot log.

The number after dash N controls how many lines you see. Start with 20 to 50 for a quick look; go up to 500 if the problem started a while ago.

Next: Watch Live.

When to use: you want to reproduce the problem and watch errors appear in real time.

tail dash F keeps the file open and prints new entries as they're written:

Tail dash F slash var slash log slash nginx slash access dot log.

Trigger the problem (refresh the page, make an API call) and watch the entries appear. Press Ctrl C to stop.

Follow multiple logs at once:

The command is on the page.

Following two logs at once lets you match requests to errors as they happen, and see which request triggered which error.

Next: Browse Large Files.

When to use: the log file is large and you need to scroll around, search, or read it like a document.

Less slash var slash log slash nginx slash error dot log.

Navigation inside less:

Space: Page down.

b: Page up.

G: Jump to end (most recent entries).

g: Jump to beginning.

slash pattern: Search forward.

n: Next search match.

N: Previous search match.

q: Quit.

Press G as soon as a large log opens, to jump to the most recent entries; you almost never want to start at the beginning.

Last: Check the Start.

When to use: you want to see the oldest entries in the file, or check the log's format before searching it.

Head dash N 20 slash var slash log slash nginx slash error dot log.

head is most useful for confirming the timestamp format a log uses before you grep for a time window, since formats vary between applications.

## Searching Logs with grep.

grep prints the lines of a file that match a pattern. These are the flags you'll use most when searching logs:

dash I: Case-insensitive (error, Error, ERROR all match).

dash capital C N: Show N lines of Context before AND after each match.

dash capital B N: Show N lines Before each match.

dash capital eh N: Show N lines After each match.

dash C: Count matching lines instead of printing them.

dash M N: Stop after the first N matches.

dash R: Search recursively through a directory.

dash dash line buffered: Print each match immediately, even when the output goes into another pipe.

## Find All Errors.

When to use: you want to see every line in a log file that mentions an error.

Grep dash I error slash var slash log slash nginx slash error dot log.

Use dash I unless you're deliberately matching one capitalization; logs are inconsistent (error, Error and ERROR all appear).

## Find Errors with Context.

When to use: you found an error but need to understand what led up to it. Errors rarely happen in isolation.

dash capital C 3 shows 3 lines of Context before AND after each match.

Use dash capital B and dash capital eh separately when you need more on one side than the other:

The command is on the page.

The lines before an error are often more informative than the error line itself, because they show what the system was doing when it failed.

## Recent Errors Only.

When to use: the log file covers weeks and you only care about recent activity. Searching a multi-gigabyte log is slow, and buries current errors in old ones.

tail cuts the data down before grep even runs. Adjust the number to match how far back you need: dash N 100 for a quick check, dash N 2000 on a busy server where the problem started an hour ago.

## Find by Timestamp.

When to use: you know roughly when something happened and want to narrow the search to that window.

First, check the timestamp format in your log. It varies between applications, and this is where checking the format with head pays off:

The command is on the page.

Then search for entries in that window:

The command is on the page.

Be as specific as the format allows. grep 14 colon is far too broad; 2024 slash 01 slash 15 14 port 3 narrows to a 10-minute window. For anything in the journal, dash dash since and dash dash until (above) are easier.

## Search Multiple Files.

When to use: you're not sure which log file contains the error, or you want to sweep a whole log directory at once.

For something the kernel reports, such as the system running out of memory, search the kernel's messages in the journal instead:

The command is on the page.

dash R prefixes every match with its filename, which shows you which log file is actually capturing the errors you're hunting.

## Count Occurrences.

When to use: you want to gauge the scale of a problem before reading the details.

Start with dash C to judge how big the problem is. Three matches might be noise; 47 is worth a closer look, and whether they're recent is the next question. Once you know the scale, drop the dash C to read the actual lines.

## Log Analysis Patterns.

The commands above combine into a few standard investigations. Pick the one that matches your situation:

There are four to cover here.

First: Something Broke at 2:30pm.

Goal: find out what was happening on the server around a specific time.

Or search a log file directly, once you know its format:

The command is on the page.

14 colon open bracket 23 close bracket matches 14:20 to 14:39. Check the log's format first (with head) so you know what timestamp pattern to search for.

Next: The App Keeps Crashing.

Goal: find which error is happening most often, so you know where to start.

If your app is a systemd service:

dash O cat prints only each entry's message, with no timestamp or process ID. Without it, every line is unique (no two have the same timestamp), and every count comes out as 1.

If your app writes log files:

cut dash D single quote single quote dash F 6- keeps everything from the sixth space-separated field onward, which drops the date, time, level, and the two ID numbers at the start of each nginx error line. Other applications need a different field number: count the fields in one line first.

What this does: sort puts identical lines next to each other, uniq dash C counts each run of identical lines, and sort dash R N puts the most frequent first. Start investigating from the top.

Next: When Did This Start?

Goal: find the first occurrence of an error, to start a timeline.

dash M 1 stops after the first match, so even on a log with hundreds of occurrences it returns at once with the earliest one in this file.

Logs are usually rotated: renamed to error dot log dot 1, then compressed to error dot log dot 2 dot gz and so on, so they don't grow forever. If the first match is near the top of the current file, the problem may have started earlier, in a rotated file; zgrep searches the compressed ones. Once you have a timestamp, compare it with deployments, configuration changes, or traffic spikes.

Last: Is It Still Happening?

Goal: watch live to see whether errors are still occurring right now.

If your app is a systemd service, follow the journal directly:

Journalctl dash U myapp dash F.

For log files, filter the live stream with grep:

The command is on the page.

If you add another command after grep (to save the matches with tee, for example), add dash dash line buffered to grep. When its output goes into another pipe rather than to your screen, grep collects matches in a buffer, and they can take minutes to appear.

Trigger the problem and watch. If no new lines appear at all, you may be watching the wrong log.

## Accessing Protected Logs.

Some logs belong to root or a restricted group, and reading them directly returns Permission denied. If your account has sudo, it reads them as root:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

Sudo tail dash N 100 slash var slash log slash secure. Sudo journalctl dash U sshd.

Now, for Debian or Ubuntu.

Sudo tail dash N 100 slash var slash log slash auth dot log. Sudo journalctl dash U ssh.

Without sudo, group membership is the usual route. The systemd-journal group reads the whole journal on every distribution. On Debian and Ubuntu, the adm group also reads most files in slash var slash log; on the RHEL family, those files stay root-only. Check your groups with id, and ask your team for the narrowest one that covers what you need. Understanding Your Permissions explains how groups and file access fit together.

## Quick Recap.

Start with the basics:

journalctl dash U servicename dash F: follow a service's logs in real time. journalctl dash P err dash dash since 1 hour ago: find recent errors across all services. tail dash F and grep on an application's own log files.

Add context:

dash capital B and dash capital eh with grep for surrounding lines. dash dash since and dash dash until with journalctl for time windows. dash U, dash P and a time window together to narrow journalctl in one command.

Watch for the family differences:

SSH is sshd on the RHEL family and ssh on Debian and Ubuntu. The system log files are messages and secure, or syslog and auth dot log, and may not exist at all; the journal always does.

Think like a detective:

When did it start? How often is it happening? What's the pattern?
