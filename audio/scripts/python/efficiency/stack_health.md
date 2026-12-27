---
title: "Is This Whole Stack Healthy?"
---

Substrate. Python, Configuration and Services. Is This Whole Stack Healthy?

[pause 1]

Is It Still Up? covered polling one service until it comes back healthy. A real deploy rarely touches one service: it's a stack of them, and is this whole stack healthy means running that same check against 40 URLs, not one.

Loop over the list and check each one in turn, and the total wait is the sum of every service's response time. With the 3-second request timeout below, a bad deploy that leaves forty services hanging costs two full minutes before the script can say so, and even a healthy stack pays every response time back to back. Almost all of that time is each request sitting on the network waiting for a reply, not doing anything that needs your CPU.

This page fixes that with threads, explains why threads work here despite Python's Global Interpreter Lock (GIL), then measures where they stop working, and what separate processes buy instead.

## The Sequential Version and Its Problem.

The starting point checks each service, one after another:

Each iteration blocks until that request completes before the next one even starts. The CPU is idle almost the entire time, waiting on the network.

That idle time is the tell. This is an I O-bound problem (the bottleneck is waiting on other machines to respond, not computing anything), and I O-bound problems are exactly what threads are good at.

## Checking Them All at Once with Threads.

concurrent dot futures dot Thread Pool Executor runs multiple calls to check one on separate threads, so the waiting overlaps instead of stacking up:

Note one. max workers equals 20 caps how many requests are in flight at once: unbounded concurrency against 40 internal services is its own way to cause an incident.

Note two. as completed yields each result as soon as it finishes, not in submission order: the fastest service reports first instead of waiting behind whichever URL happened to be listed earlier.

Forty checks now take about as long as the slowest one, not the sum of all forty: with twenty workers, two rounds of requests at most. Even when every service hangs to its 3-second timeout, the run finishes in about 6 seconds instead of 120.

## Why This Actually Works: the GIL Steps Aside for I O.

Python's GIL, covered in depth in Processes and Threads, means that in the standard build of Python only one thread in a process executes Python bytecode at a time. That sounds like it should rule out any benefit from threading at all. It doesn't, for one specific reason: a thread that's blocked waiting on network I O releases the GIL while it waits.

requests dot get spends nearly all of its time inside that blocked, GIL-released state: the socket is waiting on a reply, not running Python. That's the window every other thread in the pool uses to make progress. Twenty threads can all be legitimately blocked on twenty different sockets at once; the GIL only matters for the brief moments a thread is actually executing Python bytecode, and for an I O-bound function like this one, that's a small fraction of its total runtime.

## What Threads Don't Fix: CPU-Bound Work.

Health checks aren't the only thing you'd run against a stack. Say each service also exposes its live config, and you want to catch drift by comparing it against a known-good baseline: the same comparison Did the Config Change? builds for one service, now run across all forty. The find differences function is imported from that page's compare json dot py, not copied:

Note one. Each service's live config URL, mapped to the known-good baseline committed alongside the deploy manifests.

Note two. The fetch is I O-bound; find differences (walking two dicts, comparing keys, recursing into nested ones) is pure Python doing CPU work.

Note three. pool dot map returns results in input order, and re-raises a worker's exception when its result is reached, so an unreachable service stops the run with a traceback rather than vanishing.

Fetching each config is I O-bound, so the threads help there exactly as they did for the health check. For typical service configs (a few dozen keys), the diff is trivial and nothing else matters. It starts to matter once the configs are large (hundreds of services' worth of feature flags, deeply nested generated manifests), where the diff itself becomes measurable CPU time, and threads stop helping.

Here is that effect measured: four large configs (60,000 entries each), four workers, Python 3.14.11 (the standard build, with the GIL) on a 16-core laptop, the median of three runs:

Sequential: for Diff configs already in memory, 1.0 s; for Each worker loads its own configs, 2.1 s.

Threads: for Diff configs already in memory, 1.1 s; for Each worker loads its own configs, 2.3 s.

Processes: for Diff configs already in memory, 1.7 s; for Each worker loads its own configs, 0.6 s.

The thread column is the GIL doing what it's designed to do: only one thread executes Python bytecode at a time, and find differences never blocks on anything that would release it. Four threads computing four diffs take turns, with the cost of switching between them on top of the same total work, so they're never meaningfully faster than sequential and often a little slower. The process column needs the next section to explain, including why it loses in the first case and wins by more than three times in the second.

## Multiprocessing: Separate Processes, Separate GILs.

concurrent dot futures dot Process Pool Executor has the same interface as Thread Pool Executor, but each worker is a separate operating system process with its own Python interpreter and its own GIL. Four processes really do run four diffs on four CPU cores at the same time. The drift check changes in exactly two places:

Note one. The worker function must be defined at the top level of the module, so each worker process can import it by name. It receives only a URL and a file path, and returns only the list of differences.

Note two. The if name double equals main guard is required wherever worker processes start by re-importing your script: the spawn start method (the default on Windows and macOS) and forkserver (the default on Linux since Python 3.14). Without it, each new process re-runs the whole module and tries to start its own pool.

Note three. Size a process pool to the CPU cores you can spare (os dot cpu count is the ceiling); a process per service, as with threads, would just make them queue for cores.

The two columns of the measurement are the whole lesson. Unlike threads, which share memory for free, processes share nothing: every argument and every return value is serialized (pickled), sent to the other process, and rebuilt there. Starting the processes costs time too. In the first column, the large configs were built in the parent and shipped to the workers, and pickling them cost more than the parallel diffing saved: processes came out slower than doing nothing in parallel at all. In the second, each worker fetched and loaded its own configs and returned only the result, so almost nothing crossed the process boundary, and four cores did the work in under a third of the time.

So multiprocessing pays off in proportion to how heavy the computation is relative to how much data has to cross the process boundary. Send each worker the smallest description of its job (a URL, a path), let it fetch its own data, and return a summary rather than the data itself.

Free-threaded Python.

Python 3.13 added an optional free-threaded build without the GIL (PEP 703), and 3.14 made it officially supported. In that build, threads can run Python bytecode on several cores at once, and the thread column above would look more like the process column. It ships as a separate interpreter (python3 dot 14t), and the standard build that distributions and the python.org installers default to still has the GIL, so measure on the interpreter you actually deploy. sys dot is gil enabled reports which one you're running.

## Choosing Between Threads and Processes.

In the figure: Two bar charts. Forty hanging services take 120 seconds one at a time and 6 seconds with 20 threads. Loading and comparing four large configs takes 2.1 seconds one at a time, 2.3 with threads and 0.6 with processes.

The measurements reduce to a short decision table:

Waiting on network calls (HTTP requests, database queries): Thread Pool Executor: the GIL releases during the wait.

Heavy pure-Python computation where each worker can fetch or load its own input: Process Pool Executor: sidesteps the GIL entirely.

Heavy computation on large data that already sits in the parent process: Measure first: pickling the data across can cost more than the parallelism saves.

Light computation on small inputs: Neither: process startup and serialization overhead cost more than sequential execution saves.

The fastest way to get this wrong is guessing. If a change to max workers doesn't move the needle, the bottleneck probably isn't where you assumed: time each stage with time dot perf counter, or profile with python dash M c Profile, before reaching for a bigger pool.

## Quick Recap.

Here are seven concepts and, for each one, what it does.

Thread Pool Executor: Runs calls on separate threads; helps when work is I O-bound (the GIL releases during blocking waits).

Process Pool Executor: Runs calls on separate operating system processes, each with its own GIL; helps for CPU-bound pure-Python work.

as completed: Yields results as they finish, not in submission order.

pool dot map: Simplest fan-out when you don't need results in completion order.

if name double equals main: Required around code that starts a Process Pool Executor, to avoid runaway re-imports.

Process overhead: Startup cost plus pickling arguments or results: only worth it when the computation is heavy relative to the data that crosses.

Free-threaded build: Optional GIL-free Python (3.13 or more, supported from 3.14); measure on the interpreter you deploy.
