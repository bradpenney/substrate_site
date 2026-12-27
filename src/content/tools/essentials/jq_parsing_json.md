---
title: "jq: Parsing API Responses and Logs"
heading: "JQ: Parsing API Responses and Logs"
description: "jq does for JSON what sed, awk, and grep do for text: filter API responses, Kubernetes output, and structured logs mid-incident without wrestling raw text."
date: "2026-08-05 09:45"
level: Essentials
---

During an incident, `curl` against a failing endpoint often returns 500 lines of JSON with the one error message buried somewhere inside. Scrolling for it wastes the minutes that matter. **`jq` pulls out exactly the field needed.**

`jq` is a lightweight command-line JSON processor: `sed`, `awk`, and `grep`, designed for JSON. For site reliability engineers (SREs) and platform engineers it's the standard tool for parsing API responses, filtering structured logs, and transforming data in scripts. This page covers installation, the filter model, the three filters that do most of the work, common platform scenarios, and the pitfalls that trip people up.

## Installation

`jq` is a single binary, packaged everywhere:

::::tabs
:::tab[Linux]

```bash title="Install JQ on Linux"
# Debian/Ubuntu
sudo apt-get update && sudo apt-get install jq

# RHEL/CentOS/Fedora
sudo dnf install jq

# Arch Linux
sudo pacman -S jq
```
:::
:::tab[macOS]

```bash title="Install JQ on macOS"
# Using Homebrew
brew install jq

# Using MacPorts
sudo port install jq
```
:::
:::tab[Windows]

```bash title="Install JQ on Windows"
# Using Chocolatey
choco install jq

# Using Scoop
scoop install jq

# Or download a binary from https://jqlang.org/download/
```
:::
::::

Verify installation:

```bash title="Check JQ Version"
jq --version
# Output: jq-1.8.1 (or similar; examples here work on 1.6 and later)
```

## Quick Start: Get Productive in 5 Minutes

Four patterns cover most first uses of `jq`:

```bash title="Common JQ Operations"
# Pretty-print JSON
curl -s https://api.github.com/repos/jqlang/jq | jq '.'

# Extract a specific field
curl -s https://api.github.com/repos/jqlang/jq | jq '.description'

# Extract multiple fields into a new object
curl -s https://api.github.com/repos/jqlang/jq | jq '{name: .name, stars: .stargazers_count}'

# Filter an array
cat pods.json | jq '.items[] | select(.status.phase == "Running") | .metadata.name'
```

![Running curl piped into jq, pretty-printing a GitHub API response and then extracting just the name and star count](/images/tools/terminal/jq_quickstart.gif)

## How JQ Works

`jq` operates on a stream of JSON entities. It takes an input, applies a **filter**, and sends the result to standard output.

<figure>
<img src="/images/tools/jq_parsing_json/filter.svg" alt="jq in three parts, with illustrative data. The JSON input, from an API, a file or a pipe, holds an items array of two objects, web-1 Running and web-2 Pending. The filter .items().name streams each element and picks its name field. The output is &quot;web-1&quot; and &quot;web-2&quot;; add -r for raw text." loading="lazy">
<figcaption>Input, filter, output: every jq command has this shape.</figcaption>
</figure>

Three filters cover most day-to-day `jq` use:

:::grid

- **The Identity Filter (`.`)**

  **Why it matters:** The simplest filter. It takes the input and outputs it exactly as is, but pretty-printed by default.

  ```bash title="Pretty Print"
  echo '{"foo": "bar"}' | jq '.'
  ```

  **Key insight:** Use this as your "first pass" to understand the structure of unknown JSON.

- **Object Identifier (`.foo`)**

  **Why it matters:** Extracts the value associated with a key.

  ```bash title="Extract Field"
  echo '{"status": "ok"}' | jq '.status'
  ```

  **Key insight:** You can chain these for nested data: `.metadata.name`.

- **Array Iterator (`.[]`)**

  **Why it matters:** "Unpacks" an array, outputting each element individually.

  ```bash title="Iterate Array"
  echo '[1, 2, 3]' | jq '.[]'
  ```

  **Key insight:** Essential for processing lists of pods, nodes, or log entries.

:::

## Why JQ Matters for Platform Work

Most platform APIs speak JSON: Kubernetes (`-o json`), cloud CLIs, audit logs such as AWS CloudTrail, and most internal services. `jq` gives one filter language for all of them.

### Common Scenarios

The same filter patterns apply across sources:

::::tabs
:::tab[Kubernetes Debugging]

Extract all pod names and their statuses from a namespace:

```bash title="List Pod Statuses"
kubectl get pods -o json | jq '.items[] | {name: .metadata.name, status: .status.phase}'
```
:::
:::tab[Cloud API Parsing]

Find the Instance ID of all running EC2 instances with a specific tag:

```bash title="Filter AWS Instances"
aws ec2 describe-instances --output json | jq '.Reservations[].Instances[] | select(.State.Name=="running") | .InstanceId'
```
:::
:::tab[Log Analysis]

Parse structured logs (one JSON object per line) to find high-latency requests:

```bash title="Find Slow Requests"
jq -c 'select(.latency_ms > 500) | {timestamp, path, latency: .latency_ms}' access.log
```

`jq` reads a stream of JSON values, so a file of one object per line needs no special handling; `-c` prints each result on one line.
:::
::::

## Common Pitfalls

Three gotchas catch even regular `jq` users:

:::grid

- **Forgetting to Quote the Filter**

  An unquoted filter is processed by the shell first: `[...]` is a glob pattern, `{...}` triggers brace expansion, `|` becomes a shell pipe, and spaces split the filter into separate arguments. Results vary by shell: zsh stops with `no matches found: .items[]`, while bash passes the pattern through only when no file happens to match. Single-quote the filter and the shell leaves it alone:

  ```bash title="Wrong - Shell Interprets the Filter"
  jq .items[] data.json  # ❌ [] is a glob pattern to the shell
  ```

  ```bash title="Correct - Always Quote"
  jq '.items[]' data.json  # ✅ Filter passed to jq correctly
  ```

- **Pipe Confusion**

  `jq` uses `|` for its own pipeline. Don't confuse it with shell pipes:

  ```bash title="JQ Pipe (Inside Filter)"
  jq '.items[] | select(.status == "active")' data.json
  ```

  ```bash title="Shell Pipe (Between Commands)"
  curl api.example.com | jq '.items[]'
  ```

- **Array vs Array Elements**

  `.items` returns the whole array. `.items[]` iterates elements:

  ```bash title="Understand the Difference"
  echo '{"items":[1,2,3]}' | jq -c '.items'    # [1,2,3]
  echo '{"items":[1,2,3]}' | jq -c '.items[]'  # 1, 2 and 3, one per line
  ```

:::

## Practice Problems

::::question[Practice Problem 1: Extracting from Arrays]{collapsed}

Given the JSON `{"users": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]}`, how would you extract just the names of all users?

:::tip[Solution]{collapsed}

```bash title="Extract Names from an Array of Objects"
echo '{"users": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]}' | jq '.users[].name'
```

The `.users` part gets the array, `[]` iterates over its elements, and `.name` extracts the field from each element.
:::

::::

::::question[Practice Problem 2: Filtering]{collapsed}

How would you filter a list of numbers `[10, 25, 5, 40]` to only show those greater than 20?

:::tip[Solution]{collapsed}

```bash title="Filter Numbers Greater Than 20"
echo '[10, 25, 5, 40]' | jq '.[] | select(. > 20)'
```

`select()` is a built-in function that keeps only the elements for which the expression inside is true.
:::

::::

## Key Takeaways

| Filter | Description |
|:-------|:------------|
| `.` | The identity filter (pretty-prints input) |
| `.foo` | Extract field "foo" from an object |
| `.[]` | Iterate over elements in an array |
| `select(condition)` | Keep only elements matching the condition |
| <code>&#124;</code> | Pipe the output of one filter into the next |
| `-r` / `-c` | Raw strings without quotes / one compact result per line |
| **Quote the filter** | Single quotes keep the shell from rewriting it |

## What's Next

- **[YQ: Wrangling YAML Configs](/tools/essentials/yq_wrangling_yaml/)** — the same filter syntax, applied to Kubernetes manifests and other YAML.
- **[Working with YAML (Python)](/python/essentials/yaml/)** — the same JSON/YAML data model, from Python.

## Further Reading

### Official Documentation

- [JQ Manual](https://jqlang.org/manual/) - The reference for all filters and functions
- [JQ Playground](https://play.jqlang.org/) - Interactive online tool to test your `jq` filters
- [JQ Download](https://jqlang.org/download/) - Installation packages for all platforms

### Related Tools & Alternatives

- [yq](https://mikefarah.gitbook.io/yq/) - Like `jq` but for YAML
- [fx](https://github.com/antonmedv/fx) - Terminal JSON viewer and processor with interactive UI
- [jless](https://jless.io/) - Modern JSON viewer with vim-style navigation

### Deep Dives

- [JQ Cookbook](https://github.com/jqlang/jq/wiki/Cookbook) - Common patterns and recipes for complex transformations
- [How Parsers Work](/cs/efficiency/how_parsers_work/) - The lexing-then-parsing pipeline underneath every `jq` call, and why a malformed manifest fails the same way everywhere
