---
title: "Regular Expressions: The Formal Model"
---

Substrate. Computer Science, Languages and Parsing. Regular Expressions: The Formal Model.

[pause 1]

You can use regex for years knowing only the syntax: d matches digits,. star matches anything. Then a regex takes down a server, or someone asks why a regex can't match balanced parentheses, and the syntax doesn't tell you.

The answers are in how regex engines work. That explains regular expression denial of service (ReDoS), why some engines are faster than others, why backreferences cause trouble, and why you can't parse HTML with a regex. This page follows a pattern from compilation to automaton, compares the two engine architectures, shows where backtracking explodes, and ends at the hard boundary where a parser takes over. It assumes regex syntax; for a refresher, start with Regular Expressions.

Learning Objectives.

By the end of this article, you'll be able to:

Explain how Thompson's construction compiles a regex pattern into an NFA. Distinguish DFA engines (guaranteed O of n) from NFA or backtracking engines and their practical tradeoffs. Identify patterns vulnerable to catastrophic backtracking and explain the mechanism (ReDoS). Explain why backreferences make regex non-regular, and what that means for engine design.

Know when regex cannot solve a problem and why a parser is the correct tool instead.

## Where You Might Have Seen This.

These are the situations where the formal model matters:

ReDoS advisories and outages: vulnerability reports filed under CWE-1333 (inefficient regular expression complexity), and incidents like Cloudflare's 2019 outage, trace back to the backtracking model described here: the pattern's structure, combined with the engine's strategy, makes matching time explode.

RE2 versus re: Google's RE2 library guarantees matching in time linear in the input by running the pattern as an automaton; Python's re module uses backtracking and can be exponential on adversarial input. regex101's debugger: for backtracking flavors, it counts and replays every step the engine takes, which makes catastrophic backtracking visible.

You can't parse HTML with regex: a formal result about what regular languages can and cannot express. Database regex performance: PostgreSQL's tilde operator and MySQL's REGEXP (ICU since MySQL 8.0) run on different engines with different performance characteristics.

## Why This Matters for Production Code.

Three production consequences follow from the formal model:

There are three to cover here.

First: The ReDoS Mechanism.

In July 2019, a new rule in Cloudflare's web application firewall (WAF) contained a regex that drove CPU usage to 100 percent on machines across its network, and traffic dropped for 27 minutes. The pattern (containing the expression on the page) backtracked excessively: its runtime grew polynomially with input length, which at Cloudflare's traffic was enough.

The code running the regex had no bug; the cost came from the pattern's structure interacting with the backtracking engine. The same mechanism caused Stack Overflow's 2016 outage and is tracked as a vulnerability class (CWE-1333).

Next: Engine Choice Has Consequences.

Installing google-re2 in Python or reaching for Rust's regex crate trades away backtracking features for a linear-time guarantee. That trade-off only makes sense with a picture of what the backtracking engine is doing, and when it becomes dangerous.

High-traffic input validation (URL routing, request filtering, log parsing) benefits from automaton engines. Extraction that needs backreferences or lookaround requires a backtracking engine.

Last: The Hard Limits Are Real.

Balanced parentheses, matching XML tags at arbitrary nesting depth, a string with equal numbers of ehs and bs: none of these are regular languages. No regular expression can handle them correctly for all inputs, and knowing why says when to stop reaching for regex and start reaching for a parser.

## From Pattern to Automaton.

the expression on the page doesn't make the engine interpret the pattern character by character at match time. It compiles the pattern to an internal program first, and in the automaton view that program is a state machine.

The compilation pipeline:

1: operation, Parse the regex; output, Syntax tree.

2: operation, Thompson's construction; output, NFA.

3: operation, Subset construction (optional, often lazy); output, DFA.

4: operation, Execute against input; output, Match or No match.

Thompson's construction (Ken Thompson, 1968) converts a regex to an NFA systematically: each regex operator maps to a small NFA fragment, and the fragments compose into a larger machine:

eh: Two states, one transition labeled eh.

a b: Split state with two paths, both joining at end.

ab: Chain: state for eh to state for b.

a star: Loop: eh transition back to same state, epsilon path to exit.

The regex ab star c compiles to this automaton:

In the figure: The regex ab c as an automaton: S0 moves to S1 on a, S1 loops on b zero or more times, and S1 moves to the accepting state S2 on c. Traces: ac visits S0, S1, S2 and matches; abbbc loops three times in S1 and matches; abd gets stuck in S1 because there is no arrow for d, so it does not match.

S0 to S1 on eh (must see exactly one eh). S1 to S1 on b (loop: zero or more bs). S1 to S2 on c (exit loop, accept).

Complex patterns are built by composing these fragments. Every regular expression in the formal sense has an equivalent state machine; the features that don't (backreferences) are the subject of a later section.

## Two Engine Architectures.

DFAs and NFAs differ in whether the machine has one possible next state or several. Real regex engines run the automaton in one of two ways, and the choice has concrete consequences for every regex in production.

## DFA Engines.

DFA engines never backtrack. They either convert the NFA to a DFA (often lazily, building DFA states only as the input reaches them) or simulate the NFA by tracking the whole set of states it could be in. Either way, each input character is processed once: time is linear in the input, O of m times n at worst for a pattern of size m and input of length n, whatever the pattern. Strictly these are automaton engines, since several use NFA simulation, but DFA engine is the common name.

Common DFA engines: Google's RE2, Rust's regex crate, Go's regexp package, and GNU grep for patterns without backreferences (it falls back to backtracking when a pattern uses them).

Here are four properties and, for each one, the value.

Time complexity: Linear in the input, always.

ReDoS vulnerable: No.

Backreferences (1): Not supported.

Lookahead and lookbehind: Not supported.

## NFA or Backtracking Engines.

Backtracking engines explore the NFA one path at a time. When the engine reaches a choice point (a b, or a quantifier like a), it tries one path; if that path fails, it backs up and tries the next.

Common NFA or backtracking engines: Python's re, JavaScript, Java, PHP (preg star), Ruby, Perl, most standard regex engines.

Here are four properties and, for each one, the value.

Time complexity: Usually linear in practice, exponential in the worst case.

ReDoS vulnerable: Yes.

Backreferences (1): Supported.

Complex lookahead or lookbehind: Supported.

## Choosing an Engine in Practice.

The engine is a library choice, not a language choice. Here's what each major language provides by default, and how to opt into linear-time matching when it matters:

The page has this in Python, JavaScript, Go, Rust, Java, and C plus plus.

## Backreferences Break the Model.

A result that surprises many engineers: backreferences make regex non-regular.

Consider the pattern open paren backslash W plus close paren backslash 1: any word followed by a space and the same word. It matches the the and error error but not the cat. The language it describes (a word, a space, the same word) cannot be recognized by any finite automaton.

Why? To evaluate 1, the engine must remember the exact text captured by Group 1. That text could be any length. A finite state machine (FSM) has no memory beyond its current state: it can track which state it's in, but not what characters it previously matched. Backreferences require unbounded memory, which puts them outside the class of regular languages entirely.

This has practical implications:

DFA engines don't support 1: supporting it would mean abandoning the linear-time architecture. Backtracking engines support 1, but can be slow when patterns combine backreferences with quantifiers (in general, matching with backreferences is NP-hard). A pattern like the expression on the page uses a feature that makes the regex more than a regular expression.

The same argument applies to any backreference: 2, 3, and named captures all step outside the formal regular language model.

## Why Backtracking Blows Up.

Backtracking is the strategy that makes backreferences and lookaround possible, and it's also what exposes a pattern to exponential blowup on adversarial input.

The classic case is the pattern open paren eh plus close paren plus B against aaaaaaaaac (many a's, ending in something that's not b):

The outer plus can match 1, 2, 3, and so on, times. Each time, the inner a can consume 1, 2, and so on, remaining a's. When the overall match fails on c, the engine backtracks through every possible way to partition the a's among the outer repetitions.

For n a's, there are 2 to the n minus 1 partitions to try (from the first starting position alone):

5 a's plus c: 16.

10 a's plus c: 512.

20 a's plus c: 524,288.

30 a's plus c: 500 million.

40 a's plus c: 500 billion.

A request with 40 adversarial characters can pin a server thread for hours. (Measured with Python's re, each extra eh roughly doubles the time.)

With a single a, there's only one way to match the a's. The engine reaches c, sees the b doesn't match, and gives up on that starting position without any partitions to revisit.

The general rule: nested quantifiers over the same characters, and alternatives that can match the same text ((a aa) plus), create exponentially many ways to match. Flatten them. Overlapping quantifiers that aren't nested, like dot star equals dot star, cost polynomial time rather than exponential, which is still enough to cause an outage at scale.

## Lookahead and Lookbehind.

Lookahead (open paren question mark equals dot dot dot close paren) and lookbehind (open paren question mark less than equals dot dot dot close paren) are zero-width assertions: they check a condition at the current position without consuming input characters.

Unlike backreferences, lookaround doesn't take a pattern outside the regular languages in theory (regular languages are closed under the operations involved). In practice it requires the engine to run a second match at the assertion point, which doesn't fit the single-pass, linear-time design, so support splits along engine lines:

Positive lookahead open paren question mark equals dot dot dot close paren: for DFA engines (RE2, Go, Rust regex), Not supported; for Backtracking engines, Supported.

Negative lookahead open paren question mark exclamation mark dot dot dot close paren: for DFA engines (RE2, Go, Rust regex), Not supported; for Backtracking engines, Supported.

Fixed-length lookbehind open paren question mark less than equals abc close paren: for DFA engines (RE2, Go, Rust regex), Not supported; for Backtracking engines, Supported.

Variable-length lookbehind open paren question mark less than equals backslash W plus close paren: for DFA engines (RE2, Go, Rust regex), Not supported; for Backtracking engines, Engine-specific.

Variable-length lookbehind varies most. JavaScript (since ES2018) and.NET allow any lookbehind; Java allows one with a bounded maximum length; Python's built-in re requires every lookbehind to be fixed-width (even open paren question mark less than equals ab pipe C close paren is rejected: look-behind requires fixed-width pattern), while the third-party regex module allows variable width.

## The Practical Boundary.

The choice of tool follows from what the pattern needs:

Patterns on untrusted or high-volume input: DFA engine (RE2, Rust regex, Go regexp).

Capture groups, substitution: Either: RE2, Go, and Rust support both.

Backreferences (1), lookaround: Backtracking engine only.

Balanced parentheses: A parser; regex cannot do this.

Nested structures (HTML, XML): A parser; regex cannot do this.

Equal counts (aⁿbⁿ): A parser; regex cannot do this.

Programming language syntax: A parser; regex cannot do this.

The FSM article covers why FSMs, and therefore regular expressions, cannot handle nested or counting problems. When you hit that boundary, the tool you reach for is a parser.

## Key Takeaways.

Here are seven concepts and, for each one, what to remember.

Thompson's construction: Every regular expression compiles to an NFA; each operator maps to a small NFA fragment.

DFA engines: Linear time always; no backreferences or lookaround (RE2, Rust regex, Go regexp).

Backtracking engines: Flexible, supports 1 and lookaround; can be exponential (Python re, JS, Java).

Catastrophic backtracking: Nested quantifiers, then exponential choice points, then ReDoS.

Backreferences are non-regular: 1 requires unbounded memory; no DFA can support it.

Lookahead or lookbehind: Zero-width assertions; variable-length lookbehind is engine-specific.

The hard boundary: Nested structures and counting problems require a parser, not regex.
