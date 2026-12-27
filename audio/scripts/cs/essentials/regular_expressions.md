---
title: "Regular Expressions"
---

Substrate. Computer Science, Languages and Parsing. Regular Expressions.

[pause 1]

Regex gets copied from Stack Overflow constantly. the expression on the page gets pasted into a validator without anyone reading it. IDE find-and-replace in regex mode raises the same recurring question: why does dot suddenly match everything?

This is the reference that makes those patterns readable.

Regular expressions (regex) are a pattern language for matching, extracting, and transforming text. Using them and having a complete mental model of them are different things. This page builds that model in order: the building blocks, quantifiers, groups and backreferences, anchors, lookaround, flags in six languages, practical patterns, and the pitfalls that cause incidents.

Learning Objectives.

By the end of this article, you'll be able to:

Read and write regex patterns using literals, metacharacters, quantifiers, and groups. Use capturing groups and backreferences to extract and transform text. Apply flags to modify matching behavior across Python, JavaScript, Go, and other languages. Recognize the common pitfalls: catastrophic backtracking, missing anchors, and escaped characters.

Know when regex is the right tool and when to reach for a parser instead.

## Where You Might Have Seen This.

Regex appears throughout a working engineer's day:

grep and command-line tools: grep dash capital E ERROR FATAL app dot log is regex pattern matching. IDE (integrated development environment) find-and-replace: VS Code and IntelliJ's regex mode use this syntax. Input validation: email, phone, and postal code validators in web forms.

Log parsing: extracting timestamps, log levels, and messages from structured log output. URL routing: Django, Express, and Rails compile route patterns into regexes or regex-like matchers. sed, awk, perl dash P E: transforming text on the command line. Database queries: WHERE column REGEXP pattern in MySQL; tilde in PostgreSQL.

## Why This Matters for Production Code.

Regex earns its place in four kinds of production work, and the fourth is a way it causes outages:

Log Analysis.

Most incident investigations involve searching logs. The pattern the expression on the page replaces 50 lines of string splitting and loop logic. Log shipping pipelines like Logstash and Fluentd use regex-based pattern matching to extract structured fields from unstructured log lines.

Input Validation.

Email addresses, phone numbers, postal codes: every input your API accepts needs format validation. Regex encodes such rules declaratively: the expression on the page expresses a whole composition rule in one pattern. (It's a syntax example, not a recommendation: current guidance, NIST SP 800-63B, favors a minimum length and a check against breached passwords over composition rules.)

Use regex for format validation (does this look like an email?), not semantic validation (is this email address real?). Send a confirmation email for that.

Data Transformation.

Extract-transform-load (ETL) pipelines, data migrations, and API normalization involve transforming text. Capturing groups extract structured data from unstructured input: timestamps from log entries, reformatted phone numbers, normalized addresses from multiple source formats.

ReDoS Vulnerabilities.

Patterns with nested quantifiers like open paren eh plus close paren plus can trigger catastrophic backtracking: exponential runtime against adversarial input, the basis of regular expression denial of service (ReDoS). Backtracking regexes have caused real outages, including Stack Overflow in 2016 and Cloudflare in 2019.

The practical fix: avoid nested quantifiers. For the theory of why this happens (how regex engines compile to automata, and where the explosion comes from), see Regular Expressions: The Formal Model.

## What is a Regular Expression?

A regular expression is a pattern that describes a set of strings. Instead of listing every valid string, you describe the rules for what makes a string valid.

That pattern matches most everyday email addresses (not every address the standard allows). The sections below build up everything needed to read it.

## Basic Building Blocks.

Every pattern is built from four kinds of pieces: literals, metacharacters, character classes, and shorthand classes.

## Literal Characters.

Most characters match themselves:

cat: cat.

hello: hello.

123: 123.

## Metacharacters.

Some characters have special meaning:

The page has a table here, comparing character, meaning, example, and matches.

## Character Classes.

Match one character from a set:

aeiou: Meaning, Any vowel; Matches, a, e, i, o, u.

0-9: Meaning, Any digit; Matches, 0 through 9.

a-z A-Z: Meaning, Any letter; Matches, a, z, A, Z.

open bracket caret 0 dash 9 close bracket: Meaning, NOT a digit; Matches, anything except 0, 9.

## Shorthand Classes.

Common patterns have shortcuts:

d: Equivalent, 0-9; Meaning, Digit.

D: Equivalent, open bracket caret 0 dash 9 close bracket; Meaning, Not a digit.

w: Equivalent, a-z A-Z0-9; Meaning, Word character.

W: Equivalent, a-z A-Z0-9; Meaning, Not a word character.

s: Equivalent, the expression on the page; Meaning, Whitespace.

S: Equivalent, the expression on the page; Meaning, Not whitespace.

The Equivalent column is the ASCII meaning. Engines differ once Unicode is involved, which the warning below covers.

A warning: Unicode, w, and d.

In JavaScript, Go, and Java (by default), w and d are ASCII-only: w won't match é, ñ, or non-Latin scripts. In Python 3, str patterns are Unicode-aware by default, so w matches é and d matches digits from other scripts (such as Arabic-Indic ٣), which can surprise code that then calls int.

JavaScript: the u flag does not widen w; use a Unicode property escape instead: the expression on the page matches letters in any script. Python: pass re dot ASCII for ASCII-only w and d; for any letter, open bracket caret backslash W backslash D underscore close bracket works (Python's built-in re has no backslash P open brace dot dot dot close brace).

Java: Pattern dot UNICODE CHARACTER CLASS makes w and d Unicode-aware.

## Quantifiers: How Many?

A quantifier follows a character or group and says how many times it may repeat:

The page has a table here, comparing quantifier, meaning, example, and matches.

## Greedy versus Lazy.

By default, quantifiers are greedy: they match as much as possible.

Add question mark for lazy matching, which matches as little as possible:

## Grouping and Alternatives.

Parentheses and the pipe let a pattern treat several characters as one unit, or accept one of several options.

## Groups: open parenthesis close parenthesis.

Parentheses group patterns together:

## Capturing Groups.

Groups also capture what they match for later use:

Note one. Two capturing groups: 3 digits, hyphen, 4 digits.

Note two. Prints 555-1234: group 0 is always the entire matched string.

Note three. Prints 555: groups 1, 2, 3, are numbered by their left parentheses, in order.

In the figure: The pattern of three digits, a hyphen and four digits laid over the text Call 555-1234. The word Call and the space don't match. 555 is group 1, 1234 is group 2, and 555-1234 is group 0, the whole match.

Practical use: reformatting phone numbers.

## Non-Capturing Groups: open paren question mark colon close paren.

When you need grouping but don't need to capture:

## Backreferences.

Match the same text again that was captured by an earlier group:

1 matches exactly the text captured by Group 1. If Group 1 captured the, then 1 only matches the at that position, not any other word.

Matching paired HTML tags:

A tip: Backreferences and the Formal Model.

Backreferences are powerful but step outside the regular language model. A finite state machine (FSM) has no memory beyond its current state, so it can't remember arbitrary captured text. This is why linear-time engines like RE2 (and Go's regexp and Rust's regex crate, which follow it) don't support 1. For the full explanation, see Regular Expressions: The Formal Model.

## Anchors and Boundaries.

Anchors match a position rather than a character:

caret: Start of string (or line with multiline flag).

dollar sign: End of string (or line with multiline flag).

b: Word boundary.

B: Not a word boundary.

Word boundaries prevent partial matches:

## Lookahead and Lookbehind.

Lookaround assertions also match a position without consuming characters:

open paren question mark equals dot dot dot close paren: Name, Positive lookahead; Meaning, Followed by.

open paren question mark exclamation mark dot dot dot close paren: Name, Negative lookahead; Meaning, NOT followed by.

open paren question mark less than equals dot dot dot close paren: Name, Positive lookbehind; Meaning, Preceded by.

open paren question mark less than exclamation mark dot dot dot close paren: Name, Negative lookbehind; Meaning, NOT preceded by.

Example: a password that must contain a digit and a letter.

open paren question mark equals dot star backslash D close paren: somewhere ahead, there's a digit. the expression on the page: somewhere ahead, there's a letter. dot open brace 8 comma close brace: at least 8 characters total.

Go's regexp and Rust's regex crate reject lookaround entirely (regexp dot Compile returns an error), because it doesn't fit their linear-time design. In those languages, run two simpler checks in code instead.

## Flags and Modifiers.

Flags change how the engine interprets your pattern:

i: Name, Case insensitive; What It Does, Match both uppercase and lowercase.

g: Name, Global; What It Does, Find all matches (not just first).

m: Name, Multiline; What It Does, caret and dollar sign match line starts or ends.

s: Name, Dotall; What It Does, dot matches newlines too.

## Practical Patterns.

Four patterns come up again and again; each tab breaks one down and names its limits.

The page has versions of this for Email Address, Phone Numbers, IP Address, and Log Parsing. This is the one for Email Address.

the expression on the page: Local part.

at sign: Literal @.

a-z A-Z0-9.-: Domain name.

the expression on the page: Dot plus TLD (2 or more letters).

A warning: Email Validation Reality.

This is a simplification. The actual specification (RFC 5322) allows far more, including quoted local parts and comments. In practice: check for an at sign, and send a confirmation email.

## Regex in Your Language.

The same three operations (first match, all matches, replace) in each language:

Python.

JavaScript.

Go.

Rust.

Command Line.

grep dash capital E uses POSIX extended regex, which has no d. GNU grep treats d as a plain d (with a stray before d warning), so a pattern written with d silently matches the wrong thing. Use 0-9, or grep dash capital P for Perl-compatible syntax where GNU grep supports it.

## Common Pitfalls.

Three mistakes account for most regex bugs in production code.

## Catastrophic Backtracking.

Patterns with nested quantifiers can cause exponential runtime against crafted input:

In Python, each extra eh roughly doubles the time: 18 characters take about 0.01 seconds, 22 take about 0.2, and 40 would take hours. This has caused real outages (Stack Overflow 2016, Cloudflare 2019). The fix: flatten to a single quantifier.

For the theory of why this happens, see Regular Expressions: The Formal Model.

## Forgetting Anchors.

the expression on the page matches 555-1234 anywhere in a string, including inside longer text. Add anchors when you need a full-string match:

## Escaping Special Characters.

To match literal special characters, escape them with backslash:

Inside a character class, most special characters are literal: open bracket dot star plus question mark close bracket matches dot, star, plus, or question mark.

## Key Takeaways.

The page has a table here, comparing concept, syntax, and example.
