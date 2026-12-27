---
title: "Containerizing the First Slice"
---

Substrate. Containers, Break Up a Monolith. Containerizing the First Slice.

[pause 1]

The starting point is a piece that passed data ownership and at least one other signal: say a notifications module like the email sender from the previous article's exercise, changed to consume events instead of querying other modules' tables. It still lives in the monolith's codebase and runs in the monolith's process. The first slice shows it doesn't have to.

The aim is to run one piece on its own, next to the unchanged monolith, and confirm the approach works before the rest of the application depends on it.

## Give the Slice an Interface.

To run on its own, the slice needs an explicit way in and out that doesn't assume a shared process, memory or database connection. There are two main options:

Events: the monolith publishes events (to a message queue, or a log the slice reads), and the slice consumes them and acts on its own. This is the looser coupling, the one Finding the Seams pointed toward. A synchronous API call: the monolith calls the slice over HTTP when it needs something done. It's simpler to build first, but adds a runtime dependency: if the slice is down, the call fails, where a queue would have held the event until the slice returned.

Neither is always right. A message queue that doesn't exist yet is real infrastructure work, and a synchronous call can be a reasonable first version, as long as it's understood as a step. What matters is choosing deliberately.

Either way, the slice is now a network service, so it has to check who's calling. Inside the monolith, only the monolith's own code could reach the notifications logic; once it's a container, anything that can reach its port can ask it to send email. So the slice should accept requests or events only from the monolith, proven by a credential: a token the monolith sends with each call, supplied to both as a secret, or mutual TLS (mTLS), where each side presents a certificate. And its port shouldn't be published beyond the network the monolith uses to reach it.

## Write the Dockerfile for Just This Piece.

The mechanics are those of Writing Your First Dockerfile: the same instructions, the same non-root user, the same dependencies-before-code order, applied only to the files the slice needs.

If the slice still lives in the monolith's repository, the build context should be limited to what it needs; otherwise the whole monolith's source is sent to every build. A dot dockerignore does that, or so does running the build from the subdirectory (docker build dash F Dockerfile notifications, with the COPY paths adjusted).

## Run It Beside the Monolith, Not Instead Of It.

Here the monolith path differs from the single-app path: nothing is replaced yet. The monolith keeps running as it did in Why the Monolith Has to Move, and the new container runs alongside it at its own address:

In the figure: The first slice beside the monolith. Users still reach the monolith, which still serves everything with its old notifications code intact. It publishes events or calls the API of the new notifications slice, which runs in its own image and container. The slice takes over the responsibility only after parity is proven.

For the monolith to call the slice by name, both containers join a user-defined network, on which container names resolve as hostnames:

Caution (Creates a Network and a Container):

Docker network create migration. A private network for the containers in the migration.

Docker network connect migration monolith. Attaches the already running monolith container to it.

The slice joins the same network, with no dash P: only containers on migration can reach it, at notifications port 8080 if it listens on 8080. dash dash secret is the Podman form from Building and Running Your Image; with Docker, mount the token file instead.

Safe (Read-Only, Checking Both Are Up):

The code is on the page.

The monolith still handles everything, including the notifications logic not yet cut over. The new container runs and responds, but nothing in production depends on it until that responsibility is deliberately moved. This is the strangler fig pattern on a small scale, named after a vine that grows around a tree: the new piece grows next to the old system and takes over one responsibility at a time, and the monolith shrinks only as pieces are handed off and verified.

## Prove Parity Before You Cut Over.

A running container isn't the test. The test is that the slice does what the code it replaces did, for the same inputs. Before redirecting real traffic or events to it:

Run the old code path (inside the monolith) and the new slice on the same input, and compare the output. Check timing: a function call inside a process and a network call to a container differ in latency and in how they fail, even when the logic is identical. Stop the slice and see what the monolith does: does it carry on, or hang on something it never depended on before?

Call the slice without the credential and confirm it refuses.

## Watch Out For.

Three mistakes undo most first slices:

Cutting over before proving parity. A running container is a successful build, not proof of behavior, and the two are easy to confuse under a deadline. Extracting more than one slice at once. A first slice is meant to be an isolated, reversible experiment. Two at once means two sets of new failures, with no clean way to tell which caused an incident.

Leaving both code paths running. After cutover, the old path should be switched off but kept, behind a configuration switch, so it can be switched back (Exercise 2 shows why). What causes trouble is both paths active: two systems sending the same emails, or sharing state inconsistently. Delete the old path once the new one has run in production long enough to trust.

## Quick Recap.

Here are five steps and, for each one, what changes.

Give the slice an interface: Events or a synchronous call, chosen deliberately, and authenticated.

Write the Dockerfile: Same mechanics as Your First Dockerfile, limited to this slice.

Run it beside the monolith: On a shared network, unpublished; nothing depends on it yet.

Prove parity: Same behavior, timing and failure handling before real traffic moves.

Cut over: Only after parity, with the old path switched off but kept for rollback.
