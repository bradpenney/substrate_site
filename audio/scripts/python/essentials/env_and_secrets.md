---
title: "Environment Variables and Secrets"
---

Substrate. Python, Configuration and Services. Environment Variables and Secrets.

[pause 1]

The Day One safety guide set the rule: never hardcode credentials. This article is the full pattern for following it: reading from environment variables, falling back gracefully, validating at startup, working with dot env files, grouping everything into one config object, and keeping the values out of logs.

## Where You Might Have Seen This.

The same pattern already runs in bash:

The value comes from a secrets manager (HashiCorp Vault here), so it never appears in the script or in your shell history. Typing export DB PASSWORD equals hunter2 would write the password into home slash dot bash history.

Continuous integration and delivery (CI CD) systems do it too. GitHub Actions calls them secrets and GitLab calls them CI CD variables, but the mechanism is the same: the value is injected into the environment at runtime, and your script reads dollar DB PASSWORD without ever seeing where it came from.

Docker Compose reads dot env files. Kubernetes can expose a Secret as environment variables or as files in a mounted volume. The pattern is universal; Python adds a cleaner way to read and validate the values.

## Reading from the Environment.

In the figure: A secrets manager, CI slash CD secrets, a Kubernetes Secret and a development.env file all feed os dot environ. A check at startup lets the script run when every value is there, and otherwise stops it and names what is missing. Values written in the script are marked never.

Python exposes the environment as a dictionary, os dot environ, with three ways to read it:

Note one. os dot environ API KEY raises Key Error if the variable isn't set. Use this for required variables: you want to fail immediately, not silently continue.

Note two. os dot environ dot get DB PASSWORD returns None if the variable isn't set. Use for optional variables, or when you want to handle the missing case yourself.

Note three. the expression on the page returns INFO if LOG LEVEL isn't set. Use for variables that have a sensible default.

## Fail Fast on Missing Required Credentials.

A script that starts without its credentials and fails 30 steps later is painful to debug. Validate at startup:

The code is on the page.

Run this before you open database connections, before you import configuration, before you do anything. Missing credentials surface in the first second, not after a 45-second deploy sequence.

## The dot env File Pattern.

For local development, setting export for every variable before running a script is tedious. A dot env file is the common solution, holding development values only:

The page shows it.

Never commit dot env to Git. Add it to dot gitignore before the file exists:

The page shows it.

The last line keeps one exception: a committed dot env dot example that lists every variable name with a placeholder value, so a new teammate knows what to set.

## Parsing a dot env File Without a Library.

For simple KEY equals value files, you don't need python-dotenv:

Note one. Skip blank lines and comments (lines starting with hash).

Note two. partition open paren equals close paren splits on the first equals only, which handles values that contain equals (like base64 tokens).

Note three. Strip surrounding quotes: dot env files often quote values, and os dot environ doesn't need them.

Note four. Don't override variables already set in the real environment, so CI CD secrets take precedence over dot env.

This parser deliberately stops there: it doesn't understand export KEY equals value, multi-line values, escapes, or dollar sign open brace VAR close brace expansion. The moment a dot env file needs any of those, switch to python-dotenv.

## Using python-dotenv.

If your project already has dependencies, python-dotenv is the most widely used library for this:

Pip install python-dotenv.

Finds the nearest dot env, searching upward from the directory of the script that calls it (not the current directory, unless you pass load dotenv find dotenv usecwd equals True). Like the manual version, it doesn't override variables that are already set.

That's the full integration. load dotenv loads the file and populates os dot environ. The rest of your code reads from os dot environ normally, without needing to know about python-dotenv.

## Grouping Credentials Into a Config Object.

As scripts grow, passing individual environment variables through function arguments gets messy. Group them:

Note one. dataclass generates init, repr, and comparison methods automatically, so code reads config dot api key instead of scattering os dot environ API KEY through the codebase.

Note two. field repr equals False leaves a field out of the generated repr, so printing or logging the whole config can't leak the secret fields. (repr equals False without a default is fine even before fields that have defaults.)

Now your functions take a config object. Credentials live in one place, are validated once at startup, and travel as one object instead of loose strings in every function signature.

A warning: Environment variables are not a vault.

Reading secrets from the environment keeps them out of your code, but the environment itself is readable in more places than it looks. Any process running as the same user (or as root) can read another's environment from slash proc slash pid slash environ; every child process inherits it, including tools you call with subprocess; it can end up in crash reports and debug dumps; and docker inspect shows a container's environment in plain text. For high-value secrets, prefer files: a Kubernetes Secret mounted as a volume, or a file under slash run slash secrets, readable only by the service's user. Read the file at startup and pass the value on, without exporting it.

## What Not to Log.

Most leaks are a print statement added while debugging:

The code is on the page.

field repr equals False protects print config and s formatting, but not vars, asdict, or an explicit config dot db password, so those never belong in a log line.

## Quick Recap.

Here are eight patterns and, for each one, when to use.

os dot environ VAR: Required variable: fail fast if missing.

os dot environ dot get VAR: Optional variable: handle None yourself.

the expression on the page: Variable with a sensible fallback.

load dotenv: Local development with a dot env file.

dataclass plus from env: Group credentials for scripts with multiple vars.

field repr equals False: Keep secret fields out of print config and logs.

Secret files over env vars: High-value secrets: environment variables leak through slash proc and child processes.

Fail-fast validation at startup: Surface missing credentials immediately.
