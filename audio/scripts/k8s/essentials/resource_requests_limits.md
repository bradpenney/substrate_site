---
title: "Resource Requests and Limits: What You're Actually Promising"
---

Substrate. Kubernetes, Workloads. Resource Requests and Limits: What You're Actually Promising.

[pause 1]

A common production puzzle: a service's CPU graph is a calm, flat line at 40 percent of its limit, yet latency dashboards show periodic spikes, and a request that should take 10 milliseconds sometimes takes 400 milliseconds. Nothing in kubectl top explains it, and nothing in kubectl describe pod either. The cause is in the kernel's own counters: the container is being throttled.

The Pod was never close to its limit on average. That distinction is the most misunderstood thing about Kubernetes resource settings, and it's worth understanding precisely, because raise the limit is usually not the fix.

What You'll Learn.

What requests control (scheduling, and your share under contention) and what limits control (runtime enforcement). Why CPU and memory fail in completely different ways when a container hits its ceiling. The throttling gotcha: why low average CPU usage doesn't mean you're safe from a CPU limit.

How the two settings together decide which Pods are evicted first when a node runs short. A defensible starting point for setting both.

In the figure: Two panels. Requests are what the scheduler books: Node A has 3.5 of its 4 CPU booked and Node B has 1.5, so a new Pod requesting 1.5 CPU fits on Node B only; bookings count, not actual use. Limits are what the kernel enforces: a container over its CPU limit is throttled, slowed down with no error, restart or status change; a container over its memory limit is OOMKilled and restarts, and repeated kills become Crash Loop Back Off. CPU can be slowed; memory can't be taken back.

## Requests and Limits Are Two Different Promises.

Requests: a scheduling promise.

What it does: the scheduler only places the Pod on a node whose unbooked capacity covers these amounts. Bookings count, not actual use.

Note one. 250 millicores: a quarter of one CPU core.

Note two. 256 mebibytes.

What it is not: a walled-off slice of CPU. Under contention, the CPU request becomes the container's relative weight when the kernel divides CPU time, closer to shares than a reservation; if nothing else on the node wants the CPU, the container can use far more than its request. A memory request isn't enforced at runtime at all, but it matters later: a Pod using more memory than it requested is among the first evicted when the node runs short.

Limits: a runtime ceiling.

What it does: caps how much of the resource the container may use while it runs, enforced by the kernel, not the scheduler.

Note one. Hard CPU ceiling. Reaching it slows the container down; see below.

Note two. Hard memory ceiling. Exceeding it kills the container.

The asymmetry that matters: CPU and memory are enforced completely differently, because one is compressible and the other isn't.

## CPU and Memory Fail Differently.

The asymmetry has a concrete consequence when a container reaches its ceiling: CPU and memory fail differently, and knowing which one you're looking at changes how you debug it.

There are two to cover here.

First: CPU: throttled, not killed.

CPU is compressible: the kernel can give a process less of it, moment to moment, without destroying anything. A container that reaches its CPU limit isn't killed; it's throttled, meaning the kernel refuses it CPU time until the next accounting window. The process is alive, just waiting.

100m equals 0.1 of a core. 500m equals half a core. 1000m or 1 equals one full core.

What throttling looks like from the outside: requests get slower, not rejected. No error, no restart, nothing in the Pod's status or events. You have to look for it, in the container's cgroup counters (nr throttled and throttled usec in cpu dot stat) or in the metric built from them, container cpu cfs throttled periods total.

Second: Memory: OOMKilled, not throttled.

Memory is incompressible: the kernel can't ask a process to slow down and use less RAM. A container that exceeds its memory limit is killed outright by the kernel's out-of-memory (OOM) killer: OOM Killed, exit code 137 (128 plus signal 9, SIGKILL).

256 Mi equals roughly 268 megabytes. 1 Gi equals roughly 1.07 gigabytes.

What it looks like from the outside: a hard, visible failure. The container restarts (if restart Policy allows), and kubectl describe pod shows Last State Terminated Reason OOM Killed. Unlike throttling, it's loud, which makes it the easier of the two to diagnose.

## The Part That Actually Confuses People: CPU Throttling With Room to Spare.

This is the mechanism behind the opening scenario, and it's worth understanding precisely rather than memorizing CPU limits can be bad.

None of it is specific to Kubernetes. A resources dot limits dot cpu value configures the Linux cgroups CPU controller underneath the container, through its cpu dot max setting: a quota per fixed period, by default 100 milliseconds. A 500m limit doesn't mean never exceed half a core, smoothly. It means in each 100 milliseconds window, this container gets 50 milliseconds of CPU time in total, across however many threads it runs, then it's stopped until the next window starts.

That's fine for a single-threaded process using CPU evenly. It's a trap for anything multi-threaded, including Go and Java runtimes that spread work across cores. If the container briefly runs 4 threads at once (a request handler, a garbage-collection pass, a background task and a log flush, all landing in the same few milliseconds), the 4 threads together spend the whole 50 milliseconds quota in 12.5 milliseconds of wall-clock time, then sit throttled for the remaining 87.5 milliseconds of the window. A few of those a second produce exactly the opening scenario: a CPU graph, averaged over a minute, nowhere near the limit, and repeated latency spikes the average hides.

In the figure: Three 100-millisecond periods for a container with a 500m CPU limit, which allows 50 milliseconds of CPU per period. Four threads run at once and each uses 12.5 milliseconds, spending the whole 50 millisecond quota in the first 12.5 milliseconds of wall-clock time; all four are then throttled for the remaining 87.5 milliseconds of every period. Below, the 1-minute average on a dashboard is a calm line well under the limit. Every request that lands in a throttled gap waits up to 87.5 milliseconds, and the average never shows it.

A warning: Averages Hide This On Purpose.

kubectl top and most dashboards report CPU as a time-averaged percentage. Throttling happens in bursts far shorter than any sampling interval you're likely watching, so a flat CPU graph is not evidence that a container isn't throttled. Check the throttling counters directly.

What this means in practice:

Set CPU requests honestly, at what the service typically uses: they decide where the Pod fits and its share under contention, and spare capacity on the node is still available above them. Think hard before setting a CPU limit at all, especially on latency-sensitive, multi-threaded, or multi-core-aware services. Many production teams deliberately request CPU but leave it unlimited, accepting that a runaway process could consume free node capacity, and defend against that at the namespace level instead with a Resource Quota.

Always set a memory limit. Memory has no throttling to fall back on: an unbounded container can consume everything the node has and push its neighbors into eviction or the node into an out-of-memory kill. If you do need a CPU limit (multi-tenant clusters where a noisy neighbor is a real risk, cost-control mandates), set it well above your actual steady-state usage rather than tight against it, and watch throttling metrics, not just usage, to know if it's biting.

## Recognizing OOMKilled.

CPU throttling hides; a memory limit does the opposite. A container killed repeatedly for memory looks like this:

STATUS shows OOM Killed only for the moment after a kill; once the restarts repeat, the kubelet waits longer between them and shows Crash Loop Back Off, so the reason is in Last State. The three usual causes: a memory leak (usage climbs steadily and the kills come at roughly the same uptime), a limit too low for legitimate peaks (the kills line up with traffic or particular operations), or a startup spike, where initialization briefly needs more than steady running does. kubectl logs dash dash previous shows what the container printed before the last kill.

A namespace can enforce all of this from above: a Resource Quota caps the namespace's total, and a Limit Range supplies per-container defaults, so one namespace can't starve the rest of a shared cluster.

## Who Gets Evicted First.

A memory limit protects the node from one container. A node can still run short when many containers use more than they requested, and then the kubelet evicts Pods (stops them so their controllers recreate them elsewhere). The kubelet evicts first the Pods whose usage exceeds their requests, then by Pod priority, then by how far usage exceeds the request. Kubernetes also sorts every Pod into a quality-of-service (QoS) class from its settings, and because of how the classes are defined, they line up with that order:

Guaranteed: when a Pod gets it, Every container sets CPU and memory limits equal to its requests; under memory pressure, Last to go.

Burstable: when a Pod gets it, At least one request or limit set, but not Guaranteed; under memory pressure, Evicted by how far usage exceeds requests.

BestEffort: when a Pod gets it, No requests or limits on any container; under memory pressure, First to go.

So the memory request is the line that matters under pressure: a service whose memory request matches its real usage, or whose memory request equals its limit, is near the back of the queue. the expression on the page shows a Pod's class.

## Setting Sane Starting Values.

The goal on day one isn't perfect numbers; it's not leaving them blank.

Never ship resources curly braces. With no requests, the scheduler treats the Pod as needing nothing, and with no limits nothing caps it at runtime. The Pod is also BestEffort: first to be evicted when the node runs short. It's the noisy neighbor and the first casualty. Run it under realistic load, then read kubectl top pod (which needs the cluster's metrics-server). Numbers chosen before seeing real usage either starve the Pod or book capacity nobody uses.

Set requests near typical usage, and limits dot memory above the observed peak with real headroom (20 to 30 percent is a reasonable starting buffer, not a rule). Setting the memory request equal to the limit buys the most protection from eviction, at the cost of booking the peak. For CPU, request what the service needs and skip the limit unless you have a specific reason (see above), then revisit once you have throttling data.

## Quick Recap.

Here are seven concepts and, for each one, what to know.

Requests: What the scheduler books, plus the CPU share under contention; not a hard reservation.

Limits: A runtime ceiling enforced by the kernel.

CPU over limit: Throttled: slowed, not killed, and invisible on averaged graphs; check cpu dot stat.

Memory over limit: OOMKilled: killed immediately, exit code 137.

Quota per period: CPU limits apply per 100 milliseconds window, so bursty multi-threaded apps are throttled well under their average.

QoS class: Guaranteed, Burstable or BestEffort; decides eviction order with usage above requests.

resources curly braces: BestEffort: no booking, no ceiling, first evicted.
