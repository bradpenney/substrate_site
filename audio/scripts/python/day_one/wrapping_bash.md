---
title: "My Bash Script Is Getting Out of Hand"
---

Substrate. Python, Useful First Scripts. My Bash Script Is Getting Out of Hand.

[pause 1]

Deploy scripts start small: 15 lines, maybe. Then they grow to 80 lines, nested if statements, error handling that's a mess of double pipe exit 1 chained everywhere, and a teammate asking what it does, followed by a 10-minute explanation. Functions help organize it, but only so far.

The commands themselves are fine. It's the logic around them that's the problem.

Python keeps running the exact same commands while adding real control flow, proper error handling, and code that reads like what it does. This page builds one reusable run wrapper, uses it to capture output and handle failures selectively, explains why the list form beats shell equals True, and ends with a complete deploy script.

## The Concept: The run Wrapper.

The run wrapper handles the repetitive boilerplate of execution, logging, and error checking so your deployment logic stays clean.

In the figure: The run wrapper. It logs the command, then calls subprocess dot run. Return code 0: success, log the output and return the result to the caller. Non-zero: if check equals True, the default, log the failure and call sys dot exit with the command's own return code; if check equals False, return the result and let the caller decide.

## The Pattern: A run Wrapper.

The core of wrapping shell commands in Python is a single reusable function:

Note one. shlex dot join quotes each argument the way a shell would, so the logged line can be copied and pasted into a terminal exactly.

Note two. Without capture, the command's output streams straight to your terminal as it runs, which is what you want for kubectl rollout status. With capture equals True, it's collected for your code to read, and its error text is printed only if the failure ends the script.

Note three. Every command gets a deadline. A command that hangs (a stuck API call, a prompt nobody will answer) stops the script with exit code 124, the same code the timeout command uses, instead of stalling the pipeline forever.

Note four. Exiting with result dot returncode rather than always sys dot exit 1 preserves the original exit code, which matters if something is calling your script and checking why it failed.

A warning: Gotcha: The Shell Environment.

When you run a command via subprocess dot run, Python starts a new process. It inherits your environment variables (PATH, USER, and so on), but it does not load your dot bashrc, dot zshrc, or shell aliases.

Aliases won't work: If you have alias k equals kubectl, the expression on the page will fail. Always use the full command name. Shell functions won't work: If you've defined a bash function in your profile, Python won't see it. PATH matters: If kubectl is in a non-standard location not in your PATH, you'll need to use the absolute path or update os dot environ PATH in your script.

With this function, your deploy script becomes readable:

Note one. The image reference lives in the manifests directory: update the manifest, commit it, then deploy. kubectl apply dash F deploys whatever is in manifests slash staging. Never use kubectl set image to mutate a running deployment directly.

Note two. The image argument is a check, not an instruction: after the rollout, the script reads back the image the Deployment actually runs and fails if it isn't the one you meant to ship. That catches the classic mistake of deploying a manifest you forgot to update.

Every command is logged before it runs. Every failure stops the script and shows you what failed. The logic reads like a deployment runbook.

A tip: If your cluster runs GitOps.

With a GitOps controller such as Flux reconciling the cluster from Git, don't kubectl apply at all: the merged commit is the deploy, and a hand-applied change is either reverted by the controller or becomes drift. The run wrapper is still the right tool there, for the verification half: wait for the rollout, then check the running image.

## Capturing Output When You Need It.

Sometimes the script needs the output of a command, not just its success. capture equals True returns it:

When no replicas are ready, Kubernetes omits the ready Replicas field, so kubectl prints nothing, and int open paren close paren raises Value Error. or 0 turns the empty string into the zero it means.

In bash this is kubectl get, inside an if. Fine for one level. Python scales better when you need to parse, compare, or do arithmetic with the result.

## Handling Failures Selectively.

Not every failed command should stop the script. Sometimes the script tries something, checks whether it worked, and handles each case:

The code is on the page.

In bash this is if kubectl get namespace dot dot dot 2 slash dev slash null then. Python is cleaner, and with check equals False the wrapper leaves the expected not found error for your code to handle rather than printing it. (In a declarative setup, the namespace belongs in the manifests and kubectl apply creates it; the pattern matters for the cases that can't be declared.)

## Avoiding shell equals True.

A common shortcut is the expression on the page. Avoid it.

shell equals True passes the command string to slash bin slash sh, which means shell metacharacters (dollar sign, semicolon, double ampersand, and so on) are interpreted. If any part of that string contains a variable you didn't control, you have a command injection risk: a namespace of staging rm dash R F tilde runs both commands.

The list form removes shell injection entirely; no character in an argument can start a second command. It doesn't make every value safe, though: an argument that begins with dash can still be read as an option by the program you're calling (a file name of dash dash all). Validate inputs before they reach a command (the full script below restricts the environment to a fixed list), and use dash dash to end option parsing where the command supports it.

The only time you need shell equals True is for shell features that can't be restructured, such as a pipeline that's easier as one line. Even then, pass no outside input into the string, and comment why. Usually the pipe is better done in Python: capture the first command's output and process it directly.

## A Complete Deployment Script.

The pieces combine into one script with a proper command-line interface built on click (pip install click):

The code is on the page.

click dot Choice rejects anything but staging or production before a single command runs, so a typo like prod exits with a usage error (code 2) instead of applying a directory that doesn't exist.

This is a scaffold for the deploy scripts that follow. Start here and add what your deploy actually needs.

A tip: Make It Actionable.

A script that lives only on one laptop helps nobody:

Keep it in a scripts directory in the project, or in your team's internal tooling repository, next to a requirements dot txt. Run it from CI CD (continuous integration and delivery) rather than by hand, so every deploy leaves a log. Use dash dash dry run to review the commands before they touch production.

## Quick Recap.

Here are seven concepts and, for each one, what it does.

subprocess dot run,: Run a command; returns a Completed Process.

text equals True: Decode stdout or stderr as strings (not bytes).

capture output equals True: Capture stdout or stderr instead of printing.

result dot returncode: 0 equals success, non-zero equals failure.

timeout equals N: Stop a hung command instead of stalling the pipeline.

check equals False: Don't exit on failure; let the caller decide.

shell equals True: Avoid; the list form removes shell injection (still validate inputs).
