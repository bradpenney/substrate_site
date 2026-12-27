---
title: "Is It Still Up?"
---

Substrate. Python, Useful First Scripts. Is It Still Up?

[pause 1]

Mid-deploy, traffic has cut over to the new pods and the old ones are terminating. The next step of the pipeline should wait until the application programming interface (API) is healthy again, and no longer. The options are to sit there hitting refresh, write a curl loop in bash, or write a poller that reports what it saw.

curl can poll, but it can't easily tell the pipeline log why each check failed. Python can. This article builds the poller, runs it, teaches it to read a JSON body, and wires it into a deploy script.

## The Bash Version and Its Problem.

The usual starting point is a four-line loop:

The code is on the page.

This works for interactive use. In a deployment pipeline, it has problems:

No overall deadline: it runs forever if the API never comes back, and without dash dash max time a single hung request can stall it too. No visible distinction between connection refused (server not started yet) and HTTP 503 (server started, app not ready). curl's exit status tells them apart (7 versus 22), but the loop throws it away.

The loop's exit code means curl finally succeeded, not the deploy may proceed, which makes it harder to integrate with pipeline logic. No useful output about how long it waited.

Here's what the Python version does at each step:

In the figure: The wait for health polling loop, with timeout equals 120 and interval equals 5. Send GET slash health with a 3-second request timeout. HTTP 200: healthy, continue the deploy. HTTP 503, connection refused or a request timeout: print the status and wait 5 seconds, then check whether 120 seconds have elapsed. No: poll again. Yes: did not recover, exit 1.

## The Python Version.

The Python version keeps the same loop but adds a deadline and a reason for every failed attempt:

Note one. timeout equals 3 is the per-request timeout: how long to wait to connect, and then for a response. It's separate from the outer timeout equals 120 deadline. Elapsed time comes from time dot monotonic, a clock that can't jump when the system clock is corrected.

Note two. No connection within 3 seconds: the host is down, or a firewall is silently dropping packets. Connect Timeout is a subclass of Connection Error too, so it has to be caught first; Python runs the first except that matches.

Note three. Any other Connection Error. While a service restarts, that's a refused connection: nothing is listening yet. (A misspelled hostname lands here too, as a name-resolution failure, so a check that never stops refusing is worth a second look at the URL.)

Note four. The server accepted the connection but didn't answer in time: usually an app that's starting but not ready.

Note five. sys dot exit 1 signals failure to whatever called this script: your continuous integration and delivery (CI CD) pipeline, a Makefile, a parent script.

## Running It.

Run against a service that's restarting, the script narrates the restart:

The code is on the page.

The output tells you what the server was doing during the wait. In a CI log, that's useful information. It spent 10 seconds failing to connect, then 10 seconds returning 503s before coming healthy is a different story than it came up immediately.

## Checking a JSON Field, Not Just Status Code.

A slash health endpoint can return 200 with a JSON (JavaScript Object Notation) body that reports partial readiness:

The code is on the page.

A status-code-only check would pass this. Look at the body itself:

A proxy's HTML error page or a half-started app can answer 200 with a body that isn't JSON. resp dot json then raises an error that is a Value Error; catching it keeps the poller polling instead of crashing.

This snippet replaces the if resp dot status code double equals 200 block inside the wait for health loop, so a degraded or unparseable answer is just one more failed attempt.

Python can parse the JSON itself, where a curl loop would need jq and a subshell.

## Making It Reusable Across a Deploy Script.

A health check that lives in a function can be called from a larger deployment script:

The code is on the page.

Bash functions exist, but sharing logic across files and integrating cleanly with exit codes gets awkward fast. Once a health check has to live inside a deploy pipeline rather than a terminal, the curl loop has been outgrown. (The if name double equals main guard in health check dot py is what makes the import safe: the polling only runs when the file is executed directly.)

## Quick Recap.

Here are eight concepts and, for each one, what it does.

requests dot get url timeout equals 3: HTTP GET with per-request timeout.

Connect Timeout: No connection in time (host down or packets dropped); catch it before Connection Error.

Connection Error: Connection refused (process not listening yet) or name not resolvable.

Read Timeout: Server accepted the connection but didn't respond.

resp dot status code: HTTP status (200, 503, and so on).

resp dot json: Parse response body as JSON; raises Value Error if it isn't.

time dot monotonic: Elapsed-time clock that system clock changes can't move.

sys dot exit 1: Signal failure to calling process.
