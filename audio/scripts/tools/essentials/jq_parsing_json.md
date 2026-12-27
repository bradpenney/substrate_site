---
title: "JQ: Parsing API Responses and Logs"
---

Substrate. Dev Tools, Reading Data. JQ: Parsing API Responses and Logs.

[pause 1]

During an incident, curl against a failing endpoint often returns 500 lines of JSON with the one error message buried somewhere inside. Scrolling for it wastes the minutes that matter. jq pulls out exactly the field needed.

jq is a lightweight command-line JSON processor: sed, awk, and grep, designed for JSON. For site reliability engineers (SREs) and platform engineers it's the standard tool for parsing API responses, filtering structured logs, and transforming data in scripts. This page covers installation, the filter model, the three filters that do most of the work, common platform scenarios, and the pitfalls that trip people up.

## Installation.

jq is a single binary, packaged everywhere:

The page has the details for Linux, macOS, and Windows.

## Quick Start: Get Productive in 5 Minutes.

Four patterns cover most first uses of jq:

The code is on the page.

## How JQ Works.

jq operates on a stream of JSON entities. It takes an input, applies a filter, and sends the result to standard output.

In the figure: jq in three parts, with illustrative data. The JSON input, from an API, a file or a pipe, holds an items array of two objects, web-1 Running and web-2 Pending. The filter.items.name streams each element and picks its name field. The output is web-1 and web-2; add dash R for raw text.

Three filters cover most day-to-day jq use:

The Identity Filter (dot).

The simplest filter. It takes the input and outputs it exactly as is, but pretty-printed by default.

Use this as your first pass to understand the structure of unknown JSON.

Object Identifier (dot foo).

Extracts the value associated with a key.

You can chain these for nested data: dot metadata dot name.

Array Iterator.

Unpacks an array, outputting each element individually.

Essential for processing lists of pods, nodes, or log entries.

## Why JQ Matters for Platform Work.

Most platform APIs speak JSON: Kubernetes (dash O json), cloud CLIs, audit logs such as AWS CloudTrail, and most internal services. jq gives one filter language for all of them.

## Common Scenarios.

The same filter patterns apply across sources:

There are three to cover here: Kubernetes Debugging, Cloud API Parsing, and Log Analysis.

First: Kubernetes Debugging.

Extract all pod names and their statuses from a namespace:

The command is on the page.

Next: Cloud API Parsing.

Find the Instance ID of all running EC2 instances with a specific tag:

The command is on the page.

Last: Log Analysis.

Parse structured logs (one JSON object per line) to find high-latency requests:

The command is on the page.

jq reads a stream of JSON values, so a file of one object per line needs no special handling; dash C prints each result on one line.

## Common Pitfalls.

Three gotchas catch even regular jq users:

Forgetting to Quote the Filter.

An unquoted filter is processed by the shell first:, is a glob pattern, and so on, triggers brace expansion, pipe becomes a shell pipe, and spaces split the filter into separate arguments. Results vary by shell: zsh stops with no matches found dot items, while bash passes the pattern through only when no file happens to match. Single-quote the filter and the shell leaves it alone:

The command is on the page.

Pipe Confusion.

jq uses pipe for its own pipeline. Don't confuse it with shell pipes:

The command is on the page.

Array versus Array Elements.

dot items returns the whole array. dot items iterates elements:

The command is on the page.

## Key Takeaways.

Here are seven filters and, for each one, the description.

dot: The identity filter (pretty-prints input).

dot foo: Extract field foo from an object.

: Iterate over elements in an array.

select condition: Keep only elements matching the condition.

: Pipe the output of one filter into the next.

dash R or dash C: Raw strings without quotes or one compact result per line.

Quote the filter: Single quotes keep the shell from rewriting it.
