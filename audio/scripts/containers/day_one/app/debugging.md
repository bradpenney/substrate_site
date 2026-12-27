---
title: "Debugging a Container That Won't Behave"
---

Substrate. Containers, Containerize One App. Debugging a Container That Won't Behave.

[pause 1]

A container that won't behave usually fails in one of two ways, and each calls for a different first move. Either it exits as soon as it starts (docker ps doesn't list it), or it stays up and nothing gets a response. The first is a crash, and the container leaves evidence behind. The second leaves less, and takes more digging.

In the figure: Triage for a misbehaving container. Does docker ps show it Up? No, it exited: run docker ps dash eh and read the exit code. Exit 1 means the app crashed, and docker logs has the traceback; exit 137 means it was killed from outside, so check docker inspect for OOMKilled. Yes, but nothing responds: what does curl get? A reset or empty reply means the app is bound to 127.0.0.1, so fix the listen address; refused outright means no or the wrong dash P mapping, so check the PORTS column; still unclear, docker exec dash I T into a shell and look from the inside.

## Failure Mode One: The Container Exits Immediately.

The first check is whether docker ps lists the container at all:

The code is on the page.

An empty list doesn't mean the container never existed. docker ps shows only running containers, so a container that should stay up and isn't listed has started and then stopped. dash eh includes stopped containers, with how each one ended:

The number in parentheses is the process's exit code, and it's the first clue. Codes above 128 mean the process was ended by a signal, and subtracting 128 gives the signal's number:

0: meaning, Finished normally; usual cause, The command did its work and ended; a web app shouldn't.

1 (or another low number): meaning, The app reported an error; usual cause, A crash: the logs say why.

137: meaning, Killed by SIGKILL (128 plus 9); usual cause, Out of memory, or docker stop gave up waiting (below).

139: meaning, Segmentation fault, SIGSEGV (128 plus 11); usual cause, A crash in compiled code, often a native library.

143: meaning, Ended by SIGTERM (128 plus 15); usual cause, A normal docker stop.

A 137 has two common causes, and docker inspect tells them apart:

The command is on the page.

OOM Killed equals true means the container hit its memory limit, or the host ran out of memory. OOM Killed equals false usually means docker stop sent SIGTERM, waited 10 seconds, and then sent SIGKILL, because the app ignored the first signal. That happens to many apps in containers for a specific reason: the app is the container's first process, PID 1, and the kernel doesn't apply the default terminate action to PID 1, so a program without its own SIGTERM handler never stops. Running with dash dash init puts a small init process in as PID 1, which passes the signal on; in a test, the same Python app then stopped at once with exit code 143 instead of waiting out the 10 seconds.

For the other codes, the logs have the story:

The code is on the page.

That's the most common first crash, and it isn't a Docker problem: it's a setting that wasn't passed in. The image is fine; the app stops the moment it runs because a value it expects isn't in its environment. the expression on the page lists the variables the container was started with.

The next most common is a permission error: the Dockerfile switched to a non-root user, and that user doesn't own a directory the app writes to.

The fix belongs in the Dockerfile, not the running container: create the directory and give it to appuser before the USER line (RUN mkdir slash app slash cache double ampersand chown appuser slash app slash cache), or point the app at a location it may write to, such as slash tmp.

In the first failure mode, the container never stayed up, and its exit code and logs usually explained why. In the second, nothing in docker ps looks wrong.

## Failure Mode Two: It Runs, But Nothing Responds.

Here the container is listed and looks healthy:

The code is on the page.

The status is Up and the port is published, yet curl localhost port 8000 fails.

How it fails is the clue. Connection reset by peer, or an empty reply, usually means the app is listening on 127 dot 0 dot 0 dot 1 instead of 0 dot 0 dot 0 dot 0. Every container has its own network namespace, with its own loopback address, so 127 dot 0 dot 0 dot 1 inside the container means this container only. A published port delivers traffic to the container's network interface, not to its loopback, so an app listening only on loopback never receives it, and the connection is dropped. On a laptop the distinction never came up, because the browser and the app shared one loopback. The fix is in the app's start command or configuration, not in Docker: listen on 0 dot 0 dot 0 dot 0, which means every interface the container has. Many frameworks' development servers default to 127 dot 0 dot 0 dot 1, for example flask run without dash dash host 0 dot 0 dot 0 dot 0.

Connection refused or could not connect usually means the port isn't published at all (no dash P, or a different port), which the PORTS column shows, or the app hasn't started listening yet.

Sometimes neither the logs nor these checks explain enough: the error is generic, or the app says it's listening and still can't be reached. Then the next step is the same for both failure modes: look from inside the container.

## Getting a Shell Inside a Running Container.

docker exec runs a command inside a running container, much as SSH runs one on a server. With a shell as the command, you can look around as the app sees things:

Caution (Runs Commands Inside the Container):

The command is on the page.

dash I T makes the session interactive. sh is the shell most likely to exist, since not every image includes bash. The dollar sign prompt shows the shell runs as the container's user, here appuser. From inside:

Did the setting reach the container?

Ls dash L eh slash app slash cache. Does the directory exist, and who owns it?

What is PID 1, the app, actually running? Slim images often lack ps, but slash proc is always there.

Leave with exit or Ctrl plus D. The session joins the existing container; it doesn't create a new one. Files changed inside stay changed for as long as the container exists, including across a restart, and disappear when it's removed.

That's the diagnostic sequence: is it running? If not, what exit code and logs did it leave? If it is, is it reachable, and how does the connection fail? And when the outside doesn't explain enough, look from inside.

## Watch Out For.

Three habits make debugging slower:

Fixing the problem by editing files inside the container. The change lives in that container's writable layer: it survives a restart but vanishes when the container is replaced, and every other container from the image still has the bug. Fix the Dockerfile or the code, rebuild, and replace the container.

Taking Up to mean healthy. It means the process hasn't exited, nothing more. Send it a request. Chasing a Docker problem that's an application problem. Most first container failures are ordinary application bugs (a missing setting, an unhandled exception, the wrong listen address) that look like container problems only because the setting is unfamiliar.

## Quick Recap.

Here are six symptoms and, for each one, the likely cause and where to look.

Not in docker ps, exit code 1: likely cause, App crashed on startup; where to look, docker logs.

Exit code 137, OOM Killed equals true: likely cause, Out of memory; where to look, Memory limit or host memory.

Exit code 137, OOM Killed equals false, after a 10-second docker stop: likely cause, App ignored SIGTERM as PID 1; where to look, Run with dash dash init, or handle SIGTERM in the app.

Up, but connections reset or come back empty: likely cause, App listening on 127 dot 0 dot 0 dot 1 instead of 0 dot 0 dot 0 dot 0; where to look, App's listen address.

curl refused outright: likely cause, No port published, wrong mapping, or app not listening yet; where to look, PORTS column, docker logs.

Unclear from logs alone: likely cause, Need to look inside; where to look, docker exec dash I T name sh.
