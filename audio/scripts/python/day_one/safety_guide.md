---
title: "The \"Don't Do This\" Guide"
---

Substrate. Python, Useful First Scripts. The Don't Do This Guide.

[pause 1]

A bash one-liner with a bug affects one run. A Python script with a bug that loops over your fleet affects every server it touches before anyone catches it.

This article covers one principle and six habits that keep a bug like that small. Each habit is shown as the mistake and its fix.

## The Golden Rule.

Automation magnifies mistakes. Test on one before you run on all.

No exceptions. Before you run a new script against production:

Run it with dash dash dry run to see what it would do. Run it against one non-critical target. Verify the result manually. Then run it at scale.

This sounds like it slows you down. It doesn't. Cleaning up a fleet-wide mistake takes far longer than testing on one server.

In the figure: Four steps shown on a grid of twenty servers. A dry run touches none, the first real run touches one, the result is checked by hand on that one, and only then are all twenty changed.

## Don't Put Credentials in Your Script.

The most common mistake is also the most permanent:

The code is on the page.

Scripts get committed to Git, and Git history keeps everything. Even if you delete the file, the credential is in the history; even if the repository is private, it may not always be. A credential that was ever committed is compromised: rotate it, because rewriting history doesn't reach the clones and forks that already have it.

Your script should read from the environment, and the environment should be filled from a secrets manager at runtime, not by typing the value into your shell, where it lands in your shell history:

The code is on the page.

For the full pattern (reading from os dot environ, fail-fast validation, dot env files for local development), see Environment Variables and Secrets.

## Don't Use shell equals True With Variables You Didn't Control.

shell equals True hands the whole string to a shell, metacharacters and all:

The code is on the page.

If namespace is myapp rm dash R F tilde, the shell runs kubectl and then deletes your home directory. Shell injection in automation tools is real, and the input doesn't have to come from input: an environment variable, a file, or an application programming interface (API) response is just as uncontrolled.

In list form, each argument is passed directly to the process. No shell is involved, and shell metacharacters are treated as literal text. The list form still passes the value through unchecked, so validate input that controls what gets touched (an allow-list of namespaces, for example).

## Don't Ignore Return Codes.

subprocess dot run does not raise an error when a command fails; it just records the exit code:

The code is on the page.

Or pass check equals True, which raises subprocess dot Called Process Error on any non-zero exit, or use the run wrapper from My Bash Script Is Getting Out of Hand, which handles this for you.

## Don't Print Credentials to stdout.

A debugging line is the usual way a secret reaches a log:

The code is on the page.

Continuous integration and delivery (CI CD) logs are stored, shared, and searchable. Log what you're connecting to, not the credential itself. This applies to passwords, API keys, tokens, and anything that came from a secrets store. The same goes for command lines: an argument like dash dash password dot dot dot is visible to every user on the machine through ps and slash proc slash pid slash cmdline for as long as the process runs.

## Always Build the dash dash dry run Flag First.

Before you write the code that does the thing, write the code that prints what it would do. In this pattern, servers and restart service stand for your own inventory and action:

The code is on the page.

If you're not sure a script is correct, dash dash dry run is how you check. Make it the first thing you add to any automation script that changes state, then run it for real on one server before the fleet.

## Don't Swallow Exceptions Silently.

A bare except that passes is the quietest way to break a script:

The code is on the page.

This hides failures. The script continues as if nothing happened, and the debugging starts later, at whichever downstream step produced the wrong result. (Without a timeout, requests dot get can also wait forever.)

Note one. Timeout comes first: a timeout while connecting is also a Connection Error, and Python runs the first except that matches.

Note two. A 200 response can still carry an HTML error page from a proxy. Without this branch, dot json would crash with a traceback instead of a message.

Catch specific exceptions. Handle each one explicitly. If you can't recover, exit with a non-zero code and a useful message.
