---
title: "Processes and Threads: What the OS Actually Schedules"
---

Substrate. Computer Science, The Machine. Processes and Threads: What the OS Actually Schedules.

[pause 1]

A Python service pinning one CPU core at 100 percent while seven others sit idle gets explained away with the GIL (Global Interpreter Lock), an answer that's often accepted without knowing what it explains. A race condition that only shows up in production gets filed under threading issue as if that settles anything. nginx answers concurrency with a handful of worker processes; Node.js answers it with a single thread handling thousands of connections: two completely different answers to what looks like the same problem.

Both are real architectural choices, and the choice is between two different units the operating system schedules: the process and the thread. This page defines each, shows how processes are created and cleaned up, explains the context switch that makes them look simultaneous, and separates concurrency from parallelism.

## Where You Might Have Seen This.

The process or thread distinction shows up across familiar systems:

The Python GIL: a rule that only one thread in a CPython process may execute Python bytecode at a time, which only matters because threads share memory in the first place. nginx's worker processes versus Node.js's single-threaded event loop: two opposite bets about whether isolation or shared-memory speed matters more for a web server's workload.

A crash in one browser tab that doesn't take down the whole browser: modern browsers run tabs (more precisely, sites) in separate OS processes specifically to buy that isolation. ulimit dash U or a container's PID limit: a cap on how many tasks a user or container may create. On Linux both count threads as well as processes, because the kernel schedules each thread as its own task, which is why a thread-hungry Java service can hit a PID limit with only one process.

## The Process: An Isolated Universe.

A process is a running instance of a program, and the operating system gives it everything The Stack, the Heap, and Virtual Memory described as private: its own virtual address space, its own file descriptors, its own security context (which user it runs as). Two processes cannot see or corrupt each other's memory, because their virtual addresses don't translate into the same physical RAM (except for regions both deliberately share).

That isolation is valuable and expensive at the same time. Valuable, because one process crashing doesn't take down another: the reason browsers moved from one giant process to many, and a foundation for containers running unrelated workloads on the same kernel (namespaces and cgroups add the rest). Expensive, because creating a process means the kernel building a new address space, page tables, and set of kernel data structures: real, measurable work.

On Linux and other Unix systems, a process is created in two steps. fork duplicates the calling process; the copy is cheap because of copy-on-write: parent and child share the same physical pages, marked read-only, and the kernel copies a page only when one side writes to it. Then the child usually calls exec, which replaces its program with a new one; that's how a shell runs every command. When a process exits, it lingers as a zombie (state Z in ps) until its parent collects the exit status with wait. A process whose parent dies first is adopted by PID 1, which is expected to reap it.

That last duty matters in containers, where the application often is PID 1. A PID 1 that never calls wait accumulates zombies, and the kernel delivers signals to a namespace's PID 1 only if it installed a handler (pid namespaces(7)), so a SIGTERM that would stop the program anywhere else is silently ignored and the container takes the full grace period to die. A minimal init such as tini (docker run dash dash init, podman run dash dash init) or a shell-free entrypoint that handles signals fixes both.

## The Thread: Doing Several Things, Sharing One Address Space.

A thread is a separate sequence of execution within a process: its own program counter, registers, and stack, but sharing that process's heap, file descriptors, and everything else. Spawning a new thread is far cheaper than a new process, because there's no new address space to build, just a new execution context inside the one that already exists.

That shared memory is the entire trade. It's what makes threads fast to create and fast to communicate through (no serialization, no inter-process communication (IPC), just a shared variable). It's also what makes them dangerous: two threads writing the same variable at the same time, with no coordination, produce a race condition, a bug whose entire cause is that the OS makes no promise about which thread's instructions interleave with which. Locks, mutexes, and Python's GIL all exist to put rules back on top of a mechanism that, left alone, guarantees nothing about ordering.

Here is how Process and Thread compare, point by point.

Memory: for Process, Fully isolated: separate virtual address space; for Thread, Shared with every other thread in the same process.

Creation cost: for Process, High: new address space, page tables, kernel structures; for Thread, Low: reuses the existing address space.

Crash impact: for Process, Contained to that process; for Thread, Can corrupt or crash the entire process.

Communication: for Process, Explicit: pipes, sockets, shared memory segments; for Thread, Implicit: just read or write a shared variable.

Failure mode: for Process, Isolated crash; for Thread, Race conditions, deadlocks.

## The Switch That Makes This All Look Simultaneous.

A CPU core runs one instruction stream at a time (two with simultaneous multithreading, hyper-threading, which shares one core's execution units). Whenever there are more runnable threads than cores, which is common on a busy machine, the illusion of everything happening at once comes from context switching: the kernel periodically stops the running thread, saves its state (registers and program counter: everything needed to resume it later, exactly where it left off), and loads a different thread's saved state in its place.

In the figure: Three lanes over time: Thread A, the kernel and Thread B. Thread A is running when a timer interrupt fires; the kernel takes over, saves A's registers and program counter into A's saved context, loads B's registers and program counter from B's saved context, and returns, so Thread B resumes running. Thread A is paused, unaware that any time has passed.

What decides when this switch happens, and which thread runs next, is the kernel's scheduler.

Like the syscall crossing from Operating System Basics, a context switch costs real cycles: saving and restoring CPU state, and switching between threads of different processes costs more still, because the memory management unit has to load a different page table, and the cached translations and data the previous thread had warmed up are no longer useful. This is the mechanism behind oversubscription (sometimes loosely called thrashing, a term borrowed from memory paging): run far more busy threads than there are cores, and the CPU spends a growing share of its time switching between work instead of doing it.

## Concurrency versus Parallelism.

These two words get used interchangeably and shouldn't be:

Concurrency is structuring a program as multiple independent, interleavable tasks, which works even on a single core, via context switching. A single-threaded async event loop is concurrent: many tasks in flight, one at a time, none of them blocking the others for long. Parallelism is actually running more than one instruction stream at the exact same instant, which requires more than one CPU core.

A single-core machine can be concurrent but never parallel. A multi-core machine doing genuinely independent work on each core is both.

## Why This Matters for Production Code.

The process or thread choice shows up in four recurring production questions:

Why doesn't adding more threads make my Python CPU-bound code faster?: on the default CPython build, the GIL lets only one thread execute Python bytecode at a time, so extra threads buy concurrency (useful for I O-bound waiting) but not parallelism for CPU-bound work. multiprocessing (separate processes, separate GILs) is the established fix, at the cost of process-creation overhead and explicit inter-process communication. C extensions such as NumPy release the GIL during heavy computation, and CPython's free-threaded build removes the GIL entirely: experimental in 3.13 (PEP 703), officially supported but still optional since 3.14 (PEP 779).

Choosing processes versus threads for a service architecture is an isolation-vs-speed trade, made explicit. nginx's multi-process model survives a worker crash without taking down the server (the master process starts a replacement); Node.js runs JavaScript on one thread, avoiding the memory and creation overhead of processes entirely and betting that async I O covers most of the workload (it still uses a small background thread pool for file system and DNS work).

A hang that's actually oversubscription looks identical to a hang on blocked I O until the context-switch rate is checked (vmstat, pidstat dash W): high, sustained switching between too many runnable threads is a distinct, diagnosable problem from a thread stuck waiting on a lock or a socket.

Container CPU limits interact directly with thread count. A CPU limit is a time quota, not a core count: a container limited to one CPU gets 100 milliseconds of CPU time per 100 milliseconds period. Eight busy threads can run on eight cores at once and spend the whole quota in about 12.5 milliseconds, then the container is throttled for the rest of the period, which shows up as latency spikes rather than slow, steady work (kernel CFS bandwidth docs). Sizing worker pools to the CPU limit, not the node's core count, avoids it.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

Process: An isolated unit with its own virtual address space: expensive to create, safe to crash.

Thread: A lightweight execution context sharing its process's memory: cheap to create, dangerous to share carelessly.

Context switch: The kernel saving one thread's state and loading another's: the mechanism behind simultaneous execution.

fork and exec: Copy-on-write duplication, then program replacement; exited children are zombies until reaped.

Race condition: Two threads accessing shared memory with no coordination, and no guaranteed ordering.

Concurrency versus parallelism: Structuring work as interleavable (possible on one core) versus actually running it at once (needs multiple cores).

A piece of kernel code decides which thread or process runs next, thousands of times a second.
