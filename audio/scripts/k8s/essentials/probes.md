---
title: "Health Checks and Probes"
---

Substrate. Kubernetes, Workloads. Health Checks and Probes.

[pause 1]

A Pod can be Running and still be broken. A deadlocked process is alive, so kubectl get pods shows 1 slash 1, but every request to it hangs. A process that's still loading its data at startup is alive too, and not ready to answer. By default, Kubernetes only knows whether the process exists, so it treats both as healthy.

Probes tell it more. They define alive and ready on the application's terms, and Kubernetes acts on those definitions: it restarts containers that are stuck, and sends traffic only to Pods that are ready for it.

What You'll Learn.

The three probe types, and what each one triggers when it fails. The four probe mechanisms (HTTP, TCP, gRPC and exec), and the defaults behind the timing fields. The mistake that turns a brief dependency outage into a crash loop. How a Pod shuts down without dropping requests.

In the figure: A timeline. First the startup probe checks until it passes once, giving a slow-booting app time; liveness and readiness are held off meanwhile, and if startup fails for too long the container is restarted. After it passes, two probes run side by side and independently. Liveness: when it fails, the container is restarted. Readiness: when it fails, the Pod is taken out of the Service until it passes again. A Pod can be alive and not ready.

## Three Probes, Three Different Actions.

Liveness: is it alive?

On failure: the container is restarted.

Use for: deadlocks, hung states, anything a restart would actually fix.

Don't use for: anything a restart won't fix; see below. It's the most common probe mistake.

Readiness: is it ready for traffic?

On failure: the Pod is marked not ready, and its address is marked not ready in the Service's EndpointSlice, so it gets no new traffic. The container is not restarted; it's only out of rotation until the probe passes again.

Use for: startup warm-up, temporary overload, and dependencies the app can't serve any request without (with the caveat below).

Startup: has it finished starting?

What it does: holds off the liveness and readiness probes until it passes once. It exists for applications with long, unpredictable startup times that a normal liveness probe would kill mid-startup.

Use for: legacy apps, anything that takes minutes rather than seconds to become ready.

## The Mistake: Checking Dependencies in the Liveness Probe.

This is the most common probe mistake, and it's worth understanding why it's wrong.

What happens when the database has a brief outage: the database is unreachable, then slash healthz fails, then Kubernetes restarts the container, then the database is still unreachable (restarting the app didn't fix it), then the new container fails its liveness probe too, then another restart. And because every replica checks the same database, every replica restarts at once. The delays between restarts grow each time (the Crash Loop Back Off back-off), so a five-second blip can leave the application down for minutes after the database is back.

The fix is a division of labor: liveness checks only whether the process itself is stuck; readiness checks whether it can currently serve traffic, dependencies included.

When the database goes down under this setup, the readiness probe fails and the Pod stops getting new traffic. Nothing restarts. When the database recovers, the probe passes again and the Pod rejoins on its own: no crash loop, no manual intervention.

One caveat. If every replica depends on the same database, every replica goes not ready at once, and the Service has no ready endpoints: callers get connection errors instead of a response. Sometimes that's right. Often it's better for the application to stay ready and answer quickly with an error of its own (an HTTP 503, say), which callers and dashboards understand, and to keep readiness for what's specific to one Pod: still starting, or overloaded.

## Probe Mechanisms.

Every example so far used http Get, but Kubernetes can probe a container four ways, and the right one depends on what the container exposes:

There are four to cover here: HTTP, TCP, gRPC, and Exec.

First: HTTP.

The most common type. The kubelet sends an HTTP GET; any status from 200 to 399 is a success.

Note one. The application must implement this endpoint, and it should be cheap: it's called every few seconds.

Note two. The container's port (or its name from ports), not the Service's port.

Use for: anything with an HTTP interface, which is most services.

Next: TCP.

The simplest check: can the kubelet open a TCP connection to the port?

For example, 6379 for Redis.

Use for: services that speak neither HTTP nor gRPC. Limitation: it confirms something is listening, nothing about whether the application behind the port works.

Next: gRPC.

For services that implement the standard gRPC health checking protocol, the kubelet can call it directly (stable since Kubernetes 1.27):

The port the gRPC server listens on. The service must answer the standard grpc dot health dot v1 dot Health slash Check call with SERVING.

Use for: gRPC services, which otherwise needed a helper binary inside the image and an exec probe.

Last: Exec.

Runs a command inside the container; success is exit code 0.

The command must exist inside the container image, and runs without a shell unless you call one.

Use for: checks the other mechanisms can't express. Caution: starting a process for every probe has real overhead on a busy node; prefer HTTP or gRPC when you can.

## Timing Fields.

Every probe shares the same timing fields, and the defaults matter, because most probes rely on them:

The page has a table here of five fields. For each one, it gives the purpose, the default, and the recommendation.

A fast-starting service (a small Go binary, say) needs little beyond the defaults. A slow-starting one (a JVM application warming up for a minute or two) needs a startup probe, so the liveness probe isn't racing the startup:

The code is on the page.

Without the startup probe, the liveness probe would fail three times, 30 seconds in, long before a two-minute startup finished, and Kubernetes would restart the container again and again without ever letting it finish starting.

## Graceful Shutdown.

Readiness decides when a Pod starts getting traffic; shutdown decides how it stops. Every rolling update and every node drain deletes Pods, and a Pod that drops its in-flight requests on the way out turns each of those into a burst of errors.

When a Pod is deleted, two things start at the same time:

The Pod's address is marked terminating (and not ready) in the Service's EndpointSlices, and every node's kube-proxy, plus any ingress controller, updates its rules to stop sending new traffic. That takes a moment to reach everywhere. The kubelet runs the container's pre Stop hook, if it has one, then sends the main process SIGTERM. If the container is still running when the grace period (termination Grace Period Seconds, 30 seconds by default) runs out, it gets SIGKILL.

Two things follow. The application must handle SIGTERM by finishing the requests it has and then exiting, rather than dying on the spot (many runtimes and frameworks exit immediately by default). And because the routing update races the signal, a few new requests can still arrive just after SIGTERM. A short pre Stop sleep keeps the old Pod serving while the routing catches up:

Note one. The whole budget: the pre Stop hook plus the application's own shutdown must fit inside it.

Note two. Keep serving for 5 seconds before SIGTERM is sent, while load balancers stop routing to this Pod. The built-in sleep action (stable since Kubernetes 1.34) works even in images with no sleep binary.

With readiness probes on the way in and graceful shutdown on the way out, a rolling update can replace every Pod without a caller noticing. Pod Termination in the official docs walks through the sequence in full.

## Quick Recap.

Here are three probes and, for each one, the purpose and what happens when it fails.

Liveness: purpose, Is the process alive?; on failure, Container restarted.

Readiness: purpose, Ready for traffic?; on failure, Marked not ready in the EndpointSlice; not restarted.

Startup: purpose, Finished starting?; on failure, Holds off liveness and readiness until it passes once.

Mechanisms: HTTP (most common), TCP (port open only), gRPC (the standard health protocol), exec (a custom command, with overhead).

Defaults to override: timeout Seconds is 1 second.

The rule that prevents crash loops: shared dependencies never go in liveness, and rarely in readiness.

Graceful shutdown: handle SIGTERM, finish in-flight requests, and add a short pre Stop sleep so routing catches up.
