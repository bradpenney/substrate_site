---
title: "Regular Expressions for SREs"
---

Substrate. Dev Tools, Reading Data. Regular Expressions for SREs.

[pause 1]

Incident work on a log file usually comes down to a pattern: every line with a version number, every 5xx response, every ERROR that isn't a 404. Searching for fixed strings can't express those; a regular expression (regex) can.

A regex is a small language for describing text patterns, shared (with dialect differences) by grep, sed, awk, ripgrep, and every mainstream programming language. This page covers the six characters that do most of the work, the tool to reach for by task, common log searches, capture groups for rewriting text, and the dialect trap that makes a working pattern silently fail in another tool.

## Quick Start: The Survival Syntax.

These six characters handle most everyday log searching, and behave the same in every tool:

dot: meaning, Any single character; example, a dot c matches abc, a1c.

star: meaning, Zero or more of previous; example, ab star matches eh, ab, abbb.

caret: meaning, Start of the line; example, Error matches lines starting with Error.

dollar sign: meaning, End of the line; example, done matches lines ending with done.

square brackets: meaning, Any character in brackets; example, 0-9 matches any digit.

backslash: meaning, Escape (treat next literally); example, . matches a literal dot.

Which tool you reach for depends on what you're actually trying to do with the match:

In the figure: Choosing a regex tool by task. Finding lines: grep dash capital E with a pattern prints every matching line. Transforming text: sed dash capital E with s slash pattern slash replacement rewrites each match. Extracting one piece: capture groups, written with parentheses, keep just the part you need.

## Why Regex Matters for Platform Work.

Logs, configuration files, and command output are all text, and most of an investigation is filtering that text down to the lines that matter. A pattern does that in one pass, and the same pattern works in a pipeline, a script, or an alert rule.

## Common Scenarios.

Each scenario uses the six characters plus dash capital E for extended syntax:

There are four to cover here: Finding Version Strings, Cleaning Data with sed, Complex Filtering, and Excluding Noise.

First: Finding Version Strings.

A deploy went out with a bad release tag, and the task is every log line that mentions a version number:

The command is on the page.

0-9 matches the digits, plus (one or more, available with dash capital E) allows multi-digit numbers, and. matches the literal dots between them (escaped so they don't match any character).

Next: Cleaning Data with sed.

Transforming a list of host port into just host:

The command is on the page.

sed's s slash pattern slash replacement command replaces the first match on each line; here. star matches the colon and everything after it, and the replacement is empty.

Next: Complex Filtering.

Find requests that returned a status between 500 and 599 in an access log in the common combined format (dot dot dot GET slash api HTTP slash 1 dot 1 502 157 dot dot dot):

The command is on the page.

The status follows the closing quote of the request, so anchoring on double quote and a trailing space avoids matching a 5xx-looking number elsewhere in the line, and works for any HTTP version. 2 means exactly two of the previous.

Last: Excluding Noise.

Find every ERROR line except the 404s:

The command is on the page.

dash V inverts a match. Basic regex has no and not operator, so piping one grep into a second grep dash V is the standard way to exclude.

## The Power of Capture Groups.

Capture groups open parenthesis close parenthesis remember the text matched inside them, so the replacement can reuse it in a new order:

The command is on the page.

The 1, 2, and 3 refer to the text matched inside the first, second, and third sets of parentheses.

## Dialects: Why a Working Pattern Fails Elsewhere.

Regex syntax comes in three common dialects, and a pattern copied between tools can fail without any error:

Basic (BRE): plain grep and sed. plus, question mark, pipe, open brace close brace and open parenthesis close parenthesis are literal unless backslashed (the expression on the page, the expression on the page), a form GNU supports and POSIX doesn't define. Extended (ERE): grep dash capital E and sed dash capital E. plus question mark pipe open brace close brace open paren close paren work unescaped. POSIX ERE has no d: GNU grep dash capital E d prints warning stray backslash before d and matches a literal d, and sed dash capital E silently treats it the same way. Write 0-9.

Perl-compatible (PCRE): grep dash capital P, ripgrep, Python, JavaScript, Go (close enough for these shorthands). d, w, s, non-greedy star and lookarounds work here.

w (word character) and b (word boundary) are GNU extensions: they work in GNU grep and sed on Linux, but not in every implementation. When a pattern must run everywhere, the bracket forms (0-9, open bracket open bracket colon alnum colon close bracket underscore close bracket) are the portable choice.

## Key Takeaways.

Here are seven patterns and, for each one, what it matches and where it works.

plus: match, One or more of the previous; where it works, dash capital E, PCRE (BRE: the expression on the page in GNU).

question mark: match, Zero or one of the previous (optional); where it works, dash capital E, PCRE (BRE: the expression on the page in GNU).

n: match, Exactly n of the previous; where it works, dash capital E, PCRE (BRE: backslash open brace N backslash close brace).

pipe /: match, OR: grep ERROR CRITICAL or grep dash capital E ERROR CRITICAL; where it works, pipe in GNU BRE; in dash capital E, PCRE.

d: match, Any digit (shorthand for 0-9); where it works, PCRE only (grep dash capital P, rg, Python).

w: match, Word character (letters, digits, underscore); where it works, PCRE, GNU grep or sed.

grep dash V: match, Lines that don't match; where it works, Every grep.
