---
title: "Did the Config Change?"
---

Substrate. Python, Useful First Scripts. Did the Config Change?

[pause 1]

After a deploy, a service can be slightly off: not broken enough to trigger alerts, but behaving differently. The first question is whether the running configuration is actually what was deployed.

diff works on text files. But the config that matters might be a JSON (JavaScript Object Notation) response from an application programming interface (API), the output of kubectl get configmap dash O json, or a YAML (YAML Ain't Markup Language) file that's gone through several hands. Python compares the data itself, not its text representation. This page builds that comparison for JSON, reuses it for YAML and for a live API, then teaches it to ignore fields that are supposed to change.

## The diff Approach and Its Limits.

The text tool comes first, and it's the right tool for text:

Diff expected dot json actual dot json.

diff shows line-by-line text differences. A key reordered in a JSON object looks like a change even when the values are identical, and a YAML file with different indentation looks different even if it means the same thing. On the two files below, which hold two real differences, diff prints 16 lines. You end up chasing formatting noise instead of real drift.

Python parses the config into data, then compares the data.

## The Concept: Structural Comparison.

Python's comparison logic ignores formatting and key order, focusing only on the data structure and values.

In the figure: Comparing expected dot json and actual dot json as trees, key by key. database dot connection dot host is db-01 in both and matches. database dot connection dot timeout is 30 in expected and 5 in actual: CHANGED. feature flags dot new checkout is true in expected and absent in actual: MISSING. Nested dicts recurse with a dotted path; formatting and key order never count. The three reports are MISSING, expected only; UNEXPECTED, actual only; and CHANGED, values differ.

## Comparing Two JSON Files.

Here are the two files the rest of the page works with. They list their keys in a different order and format them differently, and they disagree in exactly two places:

The page has the details for expected.json and actual.json.

The script parses both files and walks them key by key:

Note one. json dot load f parses the JSON file into Python data: dicts, lists, strings, numbers. Key order and formatting disappear; only the data remains.

Note two. set expected pipe set actual is the union of keys from both dicts, which catches keys in expected but not actual (missing) and keys in actual but not expected (unexpected).

Note three. When both values are dicts, recurse into them. The path argument builds a dotted key path like database dot connection dot timeout so you know exactly where the difference is.

Note four. Each difference is one list entry, even when it prints on three lines, so len diffs counts differences rather than output lines. Lists are compared whole: one changed element reports the entire list as changed.

Usage errors exit with code 2, which keeps code 1 meaning exactly one thing: the configurations differ.

The second one, a feature flag gone missing, is easy to miss in diff output full of formatting changes. (True is how Python prints JSON's true.)

## Comparing YAML Files.

The same approach works for YAML. Python has no built-in YAML parser, so install the pyyaml package into your virtual environment:

Pip install pyyaml.

Note one. compare json dot py's if name double equals main guard makes it importable: the comparison logic is reused, not copied.

Note two. yaml dot safe load, never yaml dot load with an unsafe loader. safe load builds only plain data (dicts, lists, strings, numbers); the unsafe loaders can construct arbitrary Python objects, which lets a crafted file run code. Use safe load for every file, including your own.

Once loaded, YAML becomes Python dicts and lists, so the same find differences function works on both.

## Comparing Against a Live API Response.

Comparing a running service's config against what you expect, with no file on disk for the live side, is where this becomes a daily-use tool. It needs the requests library (pip install requests):

The code is on the page.

This is the workflow that catches config drift in a running system: not just after a deploy, but on a schedule or as part of a smoke test. (A config endpoint can expose secrets; if yours does, keep it on an internal address behind authentication, and leave the secret fields out of the comparison with the ignore list below.)

## Ignoring Fields You Don't Care About.

Some fields change legitimately and shouldn't be compared: timestamps, instance IDs, build hashes. One set removes them:

Set subtraction removes the ignored keys from comparison. To add another field to ignore, edit the set.

Because it compares data instead of text, you can run it on a schedule and trust what it reports.

## Quick Recap.

Here are seven concepts and, for each one, what it does.

json dot load f: Parse JSON file into Python dict or list.

yaml dot safe load f: Parse YAML file into Python dict or list.

the expression on the page: Union of keys from both dicts.

One entry per difference: len diffs counts differences, not printed lines.

set a dash IGNORE KEYS: Remove keys you don't want to compare.

Recursive function: Walk nested dicts to find deep differences.

resp dot json: Parse HTTP response body as JSON.
