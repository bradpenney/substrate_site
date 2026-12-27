---
title: "grep"
---

Substrate. Linux, Text and Pipelines. grep.

[pause 1]

Most incident investigations reach the same question early: what does the log say? On Linux, answering it usually involves grep, whether the text is one file, a directory of configuration, or the live output of journalctl.

Using grep well depends less on its flags than on its patterns: describing what you're looking for precisely enough that it matches those lines and no others. This article covers the flags that matter first, then the regular expressions that make up the patterns, then grep at work on logs, configuration and command output.

## Where You Might Have Seen This.

The closest Windows equivalents are findstr in cmd dot exe and Select-String in PowerShell, and the same operation sits behind find-in-files in an editor, WHERE, LIKE pattern in SQL, and the search bar of a log platform such as Splunk or Elasticsearch: keep the lines that match a pattern.

grep differs in where it fits. It reads from a pipe as easily as from a file, and writes plain lines that the next command can use, so it works as a filter in the middle of a pipeline as well as a search tool at the start of one.

Its regular expressions resemble the ones in Python, JavaScript and Go, but aren't identical. grep dash capital E uses POSIX extended regular expressions, which have no d for a digit, no lazy quantifiers and no lookahead. GNU grep dash capital P accepts Perl-compatible syntax, the family those languages belong to, when you need those features.

## The Core Idea.

grep reads its input a line at a time and prints the lines that match a pattern. Everything else comes from three things around that: the pattern language (regular expressions), flags that control what counts as a match and what gets printed, and pipes that connect it to other commands.

Grep error slash var slash log slash syslog. Search a file. slash var slash log slash syslog is the general log on Debian and Ubuntu with rsyslog installed; the RHEL family's is slash var slash log slash messages, readable only by root.

Filter a stream: here, the journal since the last boot.

Grep dash R api url slash etc slash myapp. Search every file under a directory.

The second form, filtering a stream, is what lets grep work with everything else on this page. It sits in the middle of a pipeline as easily as at the start:

In the figure: A pipeline in four stages, with sample data. The file access dot log holds every line. grep ' 500 ' keeps only the three server errors. awk ' print dollar 1' keeps just the client IP of each. sort uniq dash C counts them: 2 from 10.0.0.9 and 1 from 10.0.0.7. Each stage hands a smaller, sharper stream to the next. The sample lines are illustrative.

## Essential Flags.

grep has dozens of flags; these cards group the ones that come up daily by what they control:

Matching Control.

Grep dash I error logfile. Case-insensitive (dash I).

Grep dash V debug logfile. Invert: exclude matching lines (dash V).

Grep dash W fail logfile. Whole word only (dash W): matches fail but not failure.

Grep dash capital F literal dot string file. Treat the pattern as literal text, not a regular expression (dash capital F).

Extended regular expressions (dash capital E): here, either pattern.

Output Format.

Grep dash N error logfile. Show line numbers (dash N).

Grep dash C error logfile. Count of matching lines (dash C).

Show only filenames (dash L).

Files that do not match (dash capital L).

Grep dash O pattern logfile. Print only the matched part (dash O).

Suppress the filename in output (dash H).

Context.

Grep dash capital eh 3 error logfile. 3 lines after the match (dash capital eh).

Grep dash capital B 3 error logfile. 3 lines before the match (dash capital B).

Grep dash capital C 3 error logfile. 3 lines on both sides (dash capital C, context).

In logs, the line that says error is often the least informative one. The lines before it usually show what led up to the failure, and dash capital B shows them; groups of matches are separated by dash dash lines.

Recursive Search.

Grep dash R pattern slash etc. Search every file under the directory (dash R). dash R skips symbolic links it meets along the way; dash capital R follows them.

Grep dash R L pattern slash etc. File names only (dash R L).

Grep dash R I pattern slash etc. Recursive and case-insensitive (dash R I).

Only files whose names match star.conf.

Skip files whose names match star.log.

## Regular Expressions.

A regular expression is a pattern in which some characters stand for something other than themselves: dot for any character, star for repetition, and so on. grep understands two dialects. By default it uses basic regular expressions (BRE), where plus, question mark, pipe, open brace and open parenthesis are ordinary characters and need a backslash to become special. With dash capital E it uses extended regular expressions (ERE), where they're special as written. GNU grep can express the same patterns in both; ERE needs fewer backslashes, so it's the dialect to use by default. (egrep was the old name for grep dash capital E; current GNU grep prints a warning when it's used.)

## Anchors and Wildcards.

Anchors tie a pattern to the start (caret) or end (dollar sign) of the line; without them, a pattern matches anywhere in it. Single quotes keep the shell from interpreting dollar sign and other characters before grep sees them:

Lines starting with error.

Grep error logfile. Lines ending with error.

Empty lines.

Comment lines.

Everything except comments and blank lines: dash V inverts the match, and the pattern matches lines that are only optional whitespace (s star) followed by hash or by the end of the line.

Wildcards match characters you don't specify:

Grep err dot r logfile. dot matches any single character.

. star matches any sequence of characters.

the expression on the page makes the previous character optional (BRE): matches color and colour.

Grep dash capital E colou r logfile. ERE equivalent: no backslash needed.

## Character Classes.

Square brackets match any one of the characters inside them:

Lines containing any digit.

Lines containing any letter (ASCII letters; ranges like a-z can behave differently in some locales).

POSIX class: any digit.

POSIX class: any letter, including accented ones in a suitable locale.

POSIX class: whitespace.

caret as the first character inside square brackets means NOT: a line containing at least one character that isn't a digit. It does not mean lines without digits; for that, invert the match with grep dash V open bracket 0 dash 9 close bracket.

## Extended Regex: Quantifiers and Alternation.

Quantifiers say how many times the item before them repeats, and pipe separates alternatives. With dash capital E, they need no backslashes:

Alternation: match any of these patterns.

Grep dash capital E err logfile. plus equals one or more of the previous character: err, errr, and so on.

Grep dash capital E err logfile. question mark equals zero or one of the previous character: er or err. With no anchors, this also matches every line that merely contains er, such as user; quantifiers only help when the rest of the pattern pins the match down.

n equals exactly n repetitions.

open brace N comma M close brace equals between n and m repetitions.

Group and alternate.

Matches lines starting with an IPv4 address pattern: 1 to 3 digits then a dot, four times. Not a perfect IP validator, but useful for extracting IP lines from logs.

## Fixed String Mode (-F).

When the text you're searching for contains characters that are special in regular expressions (dot, star, open bracket, open parenthesis and so on), dash capital F treats the whole pattern as plain text:

Grep dash capital F 2 dot 5 dot 0 dot 1 versions dot txt. The literal 2 dot 5 dot 0 dot 1. Without dash capital F, each dot matches any character, so grep 2 dot 5 dot 0 dot 1 also matches 2050001.

Literal brackets, not a character class.

Grep dash capital F price 9 dot 99 catalog dot txt. Literal dollar sign and dot. The single quotes matter as much as dash capital F: inside double quotes the shell would replace dollar 9 with the script's ninth argument, usually empty, and grep would search for price dot 99.

dash capital F still matches inside longer text: grep dash capital F 2 dot 5 dot 0 dot 1 also finds 12 dot 5 dot 0 dot 15. Add dash W (whole word) or dash X (whole line) when the match must stand alone. Use dash capital F for version strings, IP addresses, file paths and any other literal text.

## grep in the Real World.

Most real uses of grep fall into three groups: logs, configuration files, and the output of other commands.

## Log Analysis Patterns.

Log searches usually combine a pattern with context, counting, or a second filter:

Errors from the last hour, each with the 2 lines after it.

Count log lines by level, most frequent first: dash O prints only the matched word.

Lines that match both patterns: each grep in a chain narrows the result further.

4xx and 5xx responses in an nginx access log. Anchoring on the double quote that ends the request field keeps the pattern from matching a response size such as 404; for exact field matching, awk dollar sign 9 greater than equals 400 is better still, as Pipes and Redirection shows.

The last occurrence of a pattern.

Context around an error, mostly the lines before it.

## Configuration File Analysis.

Configuration files are mostly comments, so the first job is usually to see only the active lines:

The active lines of the file: no comments, no blank lines.

Every line mentioning the setting, including commented-out defaults such as Permit Root Login prohibit-password. The value that actually applies can come from another file entirely, so sudo sshd dash capital T pipe grep dash I permitrootlogin is the definitive answer.

Sudo grep dash R L orders-api dot internal slash etc. Which configuration files refer to a hostname.

Every active listen directive in nginx's configuration, across all its files.

Sudo grep dash R ssl certificate slash etc slash nginx. A setting across several files. For nginx, sudo nginx dash capital T prints the complete configuration it would load, every included file in order, which is the surest way to see what's in effect.

## Process and System Filtering.

Many commands print tables meant for people; grep cuts them down to the rows you need:

The bracket trick: the pattern n ginx matches the text nginx, but grep's own command line contains n ginx, which doesn't, so grep doesn't list itself. pgrep dash eh nginx does the same job with no trick.

Running services only. Many commands have a filter of their own that's more precise than grep, such as systemctl dash dash failed for failed units and df dash X tmpfs to skip in-memory filesystems; reach for grep when they don't.

What's listening on port 443. The trailing space keeps it from matching colon 4 4 3 0.

Users with a real login shell.

## Common Scenarios.

There are four to cover here.

First: Something Is Failing: Find the Error.

Something's wrong, but you don't know what yet. Start broad and narrow down.

dash N prints each match's line number, and sed dash N 11601200p prints a range of lines around it. journalctl dash P err (step 1) selects by priority instead of searching for the word, so it also catches errors whose text never says error.

Next: Config Change: What's Actually Set?

After editing configuration, check what's actually set:

The code is on the page.

dash F expected dot conf reads the patterns from a file, one per line, and dash F X makes each one a literal whole-line match. Add dash V to list the lines of actual dot conf that aren't in expected dot conf; for a full comparison, diff expected dot conf actual dot conf shows both directions.

Next: Security Audit: Find Suspicious Patterns.

Looking for signs of unauthorized access. These read the SSH server's journal, whose unit is sshd on the RHEL family and ssh on Debian and Ubuntu:

The code is on the page.

dash O cat prints only the messages. In an Accepted line the address sits between from and port, and sed keeps just that. Counting fields from the end, as in the failed-login exercise, only works for password logins: a key login adds the key type and fingerprint to the end of the line. COMM equals sudo selects journal entries written by the sudo program, whose COMMAND equals field records what was run. Searching for files with unsafe permissions is a job for find, covered in Finding Files.

Last: Find Which File Contains Something.

A setting exists somewhere, but you don't know which file:

The code is on the page.

## Quick Recap.

Default grep: basic regular expressions, case-sensitive, prints matching lines. dash capital E: extended regular expressions, so pipe, plus, question mark and n need no backslashes: the dialect to use by default; dash capital P for Perl-style features like d and lookahead. dash I: Case-insensitive; dash V: invert; dash W: whole word; dash capital F: literal string; single-quote patterns so the shell leaves dollar sign alone.

dash R: recursive directory search; dash L: filenames only; dash N: line numbers. -A slash -B slash -C: context lines: essential for log analysis. dash C: count; dash O: print only matched part. Config trick: the expression on the page removes comments and blank lines; the daemon's own dump (sshd dash capital T, nginx dash capital T) shows what's really in effect.

Process trick: p attern in brackets stops grep matching itself; pgrep dash eh avoids the problem.
