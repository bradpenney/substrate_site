---
title: "How the OS Scheduler Actually Decides"
---

Substrate. Computer Science, The Machine. How the OS Scheduler Actually Decides.

[pause 1]

nice dash N 19 my batch job is a routine prefix before a backup or a compile, usually with no clear picture of what the number does. top's state column shows R for a process that may not be on a CPU at all, because R means runnable, not running. And noisy neighbor incidents on shared hosts keep happening, where one process starves everything else of CPU time it should have been entitled to.

Processes and Threads established that the kernel context-switches between runnable threads to create the illusion of simultaneity. It left one question open: which thread runs next? That's the scheduler's entire job. This page covers the problem it solves, Linux's fairness model and its vruntime bookkeeping, what nice really changes, and how the same machinery produces container CPU throttling.

## Where You Might Have Seen This.

Scheduler decisions surface in everyday tools:

nice and renice: directly adjusting an input to the scheduler's decision. A process stuck in D state in top: uninterruptible sleep, usually waiting on disk or network storage I O, during which the process can't even be killed and isn't competing for CPU time at all. CPU throttling in a container with a CPU limit set, even though average usage looks fine: a scheduling mechanism, not a bug, and the theory behind Kubernetes resource limits.

A shell that stays responsive while a compile saturates every core: the scheduler favors threads that have recently been waiting (interactive work) over ones that have been running flat out, with no configuration.

## The Problem: More Runnable Threads Than Cores.

A busy machine routinely has more threads in the runnable state (ready to execute, waiting only for a CPU core) than it has cores. The scheduler's job is to pick, thousands of times a second, which runnable thread gets the next slice of core time, and for how long. It can also preempt: interrupt a running thread without its cooperation, on a timer tick or when a more deserving thread wakes up, so no thread has to give up the CPU voluntarily for others to run.

Get this wrong and the symptoms are specific and painful: an interactive process (a shell, a request handler) waits behind a CPU-hungry batch job and feels laggy even though the machine isn't that busy on average; a low-priority background task somehow eats disproportionate CPU; a workload that should be evenly shared instead has one thread monopolizing a core while three others starve.

## Linux's Answer: The Completely Fair Scheduler.

Since kernel 2.6.23, Linux's default scheduler for ordinary processes is the Completely Fair Scheduler (CFS). Its guiding idea is simple, even though the implementation isn't: every runnable thread should get a share of CPU time proportional to its weight, over any given interval, as if one CPU could be divided infinitely among every runnable thread at once. CFS simulates that ideal on real, one-thread-at-a-time hardware.

CFS tracks, for every runnable thread, a value called virtual runtime (vruntime): roughly, how much CPU time has this thread actually received, adjusted by its priority weight. The decision at every reschedule point is short: run whichever runnable thread has the lowest vruntime. A thread that's run a lot recently has a high vruntime and waits; a thread that's been starved has a low vruntime and goes first. Runnable threads are kept in a red-black tree, a self-balancing binary search tree (see Trees) ordered by vruntime: inserting and removing a thread costs O of log n, and the kernel caches the leftmost node, so finding the thread with the least vruntime is O of 1 rather than a scan.

In the figure: Two snapshots of runnable threads on a vruntime axis. First, A at 120 milliseconds, B at 135 and C at 160: the scheduler picks the leftmost, A. A runs for 20 milliseconds, so its vruntime rises to 140 and it is reinserted after B, which now has the least and runs next. The threads are kept in a red-black tree, so finding the leftmost is cheap. The values are illustrative.

Kernels from 6.6 onward replace CFS's pick rule with EEVDF (Earliest Eligible Virtual Deadline First), described in the kernel's EEVDF documentation. It keeps the weights, vruntime, and red-black tree, but instead of lowest vruntime it picks, among threads that haven't received more than their fair share (the eligible ones), the one with the earliest virtual deadline, which gives latency-sensitive threads tighter guarantees. Current distributions run EEVDF; the proportional-fairness model above describes both.

## nice: Adjusting the Weight, Not a Suggestion.

nice values range from -20 (highest priority) to 19 (lowest), and they aren't a hint: they directly set a thread's weight, which controls how fast its vruntime accumulates. Each step is about a 1.25 times change in weight (nice 0 is 1024, nice 19 is 15), and a nicer process's vruntime climbs faster per unit of real CPU time, so it loses the least vruntime race more often. It still gets real CPU time, just proportionally less of it, and reliably so.

The effect only shows when the two processes compete for the same core; on a multi-core machine they'd otherwise each get a core of their own. taskset pins both to one:

A deprioritized CPU-bound loop, pinned to core 0.

A normal-priority loop pinned to the same core.

Compare the CPU column. In a test run the normal process got 98 percent and the nice 19 process 1.2 percent, close to the 15 / (1024 plus 15) about 1.4 percent the weights predict.

Even at nice 19, the deprioritized process still gets some CPU time: the fairness model doesn't allow outright starvation within the normal scheduling class, just a smaller proportional share. (On desktop systems with autogroup enabled, nice acts between processes of the same terminal session; across sessions, each session's group shares fairly first.)

## Why This Matters for Production Code.

The scheduler explains four recurring production behaviors:

Container CPU limits are implemented as a scheduling constraint, not a hard cap on a single moment. A cgroup CPU quota (covered in depth in Kubernetes Resource Requests and Limits) tells the kernel this group of threads may only be scheduled for X milliseconds out of every Y-millisecond period. The scheduler enforces it by simply refusing to run those threads once the quota's spent for the period, which is the actual mechanism behind CPU throttling with room to spare on the usage graph.

Noisy neighbor incidents on shared hosts are often a fairness-weight problem with a direct fix. nice or renice on a batch job changes its weight in exactly the vruntime mechanism above; cgroup CPU weights (cpu dot weight) do the same for a whole group of processes, such as a container.

A process in D state doesn't compete for CPU at all. It's blocked, off the runnable list entirely, yet Linux counts it in the load average, which is why a host can show a load of 40 with idle CPUs: the bottleneck is I O (often a hung network file system), not CPU fairness. Real-time or latency-sensitive workloads sometimes need a different scheduling class entirely (SCHED FIFO or SCHED RR, set with chrt). Real-time classes don't use vruntime at all: a runnable real-time thread always beats every normal thread, which is what latency guarantees need and also why a runaway real-time thread can lock up a core (the kernel reserves a slice of each second for normal tasks by default to limit the damage).

## Key Takeaways.

CFS and EEVDF: Linux's fair schedulers (EEVDF since 6.6): every runnable thread gets a weight-proportional share of CPU.

vruntime: Per-thread accumulated, weight-adjusted CPU time; the scheduler always favors the lowest value.

nice: Directly sets scheduling weight: changes proportional share, does not set a hard ceiling.

Runnable versus blocked (R versus D): Only runnable threads compete for scheduling at all; blocked threads are off the list entirely.

Preemption: The kernel interrupting a running thread so a more deserving one can run.

cgroup CPU quota: A hard ceiling enforced by refusing to schedule a group's threads once a period's budget is spent: the mechanism behind container CPU throttling.

This problem (many contenders, one resource, a rule for who goes next) doesn't disappear when a process is wrapped in a container. It moves up a level: from threads competing for a core, to Pods competing for a Node, decided by a different piece of software solving the same shape of problem.
