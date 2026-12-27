---
title: "YQ: Wrangling YAML Configs"
---

Substrate. Dev Tools, Reading Data. YQ: Wrangling YAML Configs.

[pause 1]

Platform configuration is mostly YAML: Kubernetes manifests, Ansible playbooks, GitHub Actions workflows, Compose files. YAML's meaning depends on indentation, so a sed edit that works on one file can silently restructure the next.

yq is a command-line YAML processor that applies jq-style filters to YAML, editing the parsed structure instead of the text. This page covers mikefarah's yq v4 (verified with v4.55): installation, the quick-start patterns, common platform scenarios, in-place editing, and the two traps that make an in-place edit destroy a file.

## Installation.

yq is a single Go binary; the package name is where the trouble starts:

The page covers this for Linux, macOS, and Windows.

For Linux, the commands are on the page.

Now, for macOS.

Brew install yq.

For Windows, the commands are on the page.

Verify the installation and confirm it's the mikefarah or yq implementation (several unrelated tools share the name):

The command is on the page.

## Quick Start: Get Productive in 5 Minutes.

yq syntax deliberately mirrors jq, so the same filter shapes carry over:

The code is on the page.

The merge is the pattern worth internalizing: a base config and an environment-specific overlay combine into one result, the same shape whether two files are reconciled by hand or by a tool such as Kustomize:

In the figure: Merging YAML with yq, with illustrative contents. base dot yaml sets replicas: 1, image: app port 1 dot 4 and log Level: info. overlay dot yaml sets replicas: 3 and log Level: debug. yq eval-all with select(0) select(1) merges them into one config: replicas: 3 and log Level: debug from the overlay, image: app port 1 dot 4 from the base. The operator merges deeply, and on a conflict the right-hand file wins.

## Why YQ Matters for Platform Work.

YAML carries most Infrastructure as Code (IaC), and one wrong indentation can break a deployment. yq treats YAML as structured data rather than text, so a query or edit addresses a key, not a line. Comments and key order survive an edit (spacing before a comment may be normalized).

## Common Scenarios.

Three tasks show the range:

There are three to cover here: K8s Manifest Auditing, CI CD Pipeline Updates, and Config Transformation.

First: K8s Manifest Auditing.

Find every container in a Deployment, init containers included, that has no resource limits:

The command is on the page.

Testing dot resources dot limits rather than has resources also catches the common resources curly braces, which has the key and sets nothing.

Next: CI CD Pipeline Updates.

Update the image tag in the build step of every GitHub Actions workflow:

One yq dash I per file. Given several files, yq dash I writes the combined result into the first file and leaves the others untouched.

The parentheses matter: they make the whole path the left side of equals, so yq updates that node and writes back the full document. Without them, dash I replaces the file with just the selected step. double equals in yq treats star as a wildcard, so this matches any version of the action.

Last: Config Transformation.

Extract values from a legacy config and reshape them for a new system (keys in a yq object literal must be quoted, unlike jq):

The command is on the page.

## Core Functionality.

Three behaviors cover most day-to-day use:

In-place Editing (dash I).

It modifies files directly, without temporary files or redirects.

Run the filter without dash I first and read the full output: if it shows only a fragment, dash I would have written only that fragment. Then edit the Git-tracked manifest, commit, and let the pipeline or reconciler apply it; piping straight into kubectl apply skips the review and audit trail Git exists to give.

Multi-document Handling.

Kubernetes files often contain multiple documents separated by ---.

Yq dot kind multi dot yaml.

yq runs the filter against each document in turn and keeps the --- separators in its output; select open paren dot kind equals equals Service close paren picks out documents by type.

Format Conversion (dash O).

Some tools only accept JSON.

dash O also writes XML, TOML, CSV and properties; dash P sets the input format.

## Common Pitfalls.

Three mistakes account for most yq surprises:

Two Different Tools Share This Name.

mikefarah slash yq (what this article covers) and kislyuk slash yq (a Python wrapper that converts YAML to JSON and pipes it through the real jq, and what Debian and Ubuntu install as yq) use different syntax and flags. A command that works in one fails with a cryptic error in the other, so check which is installed.

Forgetting dash I Means Nothing Is Saved.

Without dash I, yq prints the modified document to the terminal and leaves the file on disk untouched, which is easy to mistake for the edit didn't work.

Same Shell-Quoting Trap as jq.

yq filters starting with dot and containing square brackets are just as vulnerable to shell glob expansion as jq's are. Always quote:

The command is on the page.

## Key Takeaways.

Here are seven features and, for each one, the command or filter.

Read: yq dot path dot to dot key file dot yaml.

Write: yq dash I dot key equals value file dot yaml.

Filter: select open paren dot key equals equals match close paren.

Convert: -o equals json (to JSON), -o equals xml (to XML).

Delete: del.key dot to dot remove.

Update in a pipeline: Parenthesize the whole path before equals, or dash I keeps only the fragment.

Many files: Loop, one yq dash I per file.
