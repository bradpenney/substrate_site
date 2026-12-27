---
title: "The Stack, the Heap, and Virtual Memory"
---

Substrate. Computer Science, The Machine. The Stack, the Heap, and Virtual Memory.

[pause 1]

In production, setting a memory limit (resources dot limits dot memory 512 Mi on a container, -Xmx2g on a JVM) is one of the most routine configuration steps there is, and one of the least understood. Cross a container's limit and the process doesn't slow down: the kernel kills it. A service's memory graph climbing steadily for days before a routine restart is common enough to have its own name: a slow leak.

Neither of those is about memory in the single, vague sense the word usually gets. This page builds the model in three layers: virtual memory (the private address space each process sees), and then the two regions inside it that cause most memory incidents, the stack and the heap.

## Where You Might Have Seen This.

Each of these is one of the three layers showing through:

A container gets OOM Killed even though the app shouldn't be using that much memory: the container was closer to a specific, real ceiling than the dashboard made obvious. Recursion Error or Stack Overflow Error or a C segfault from infinite recursion: a different, much smaller region ran out, independent of how much RAM the machine actually has free.

malloc failing, or a language runtime's garbage collector running: both are managing the other region, the one that doesn't clean up automatically just because a function returned. A JVM or Node process configured with dash X M X or dash dash max old space size: that flag places a ceiling on one region's growth (the garbage-collected heap), because left alone it will claim memory until something stops it.

## Every Process Gets Its Own Universe.

When a process starts, the operating system gives it its own range of memory addresses: on x86-64 Linux, 128 TiB of user address space. The process uses addresses in that range as if it had the machine to itself, with nothing else present. (The lowest page is deliberately left unmapped, so that dereferencing a null pointer crashes instead of reading something.)

This is called virtual memory, and it's an illusion in the most literal sense: those addresses aren't physical RAM locations. A component of the CPU (the memory management unit, or MMU) translates every memory access from the process's virtual address to a real physical address, using a lookup structure called a page table. Each process has its own page table, which the operating system builds and the CPU switches to whenever that process runs. Translation works in fixed-size pages (4 kilobytes on most systems), and a small cache inside the CPU, the translation lookaside buffer (TLB), remembers recent translations so most accesses skip the table walk entirely.

In the figure: Process A and Process B each read virtual address 0x1000 in their own address space. The MMU, using a page table per process, translates A's 0x1000 to physical address 0x7F2A0000 and B's 0x1000 to 0x91C40000. Neither process can even name the other's memory: isolation comes free with the translation.

Two processes can both use virtual address 0x1000 and never collide, because the MMU sends each of them to a completely different, private location in physical RAM. Neither can even express an address that lands in the other's memory. The translation simply doesn't exist for them. This is the actual mechanism behind process isolation: a hardware-enforced translation that makes another process's memory unaddressable. (Processes can share memory, such as the pages of a shared library or a region both explicitly map, but only when the operating system puts the same physical page into both page tables.)

The page table also lets the operating system be lazy. When a program allocates memory, the kernel usually just records that the range is valid; no physical page exists yet. The first access to it triggers a page fault, a trap into the kernel, which then finds a free physical page, maps it, and resumes the program. This is demand paging, and it's why a process's virtual size (VSZ in ps) is routinely far larger than its resident size (RSS), the physical memory it actually occupies. Linux goes one step further and overcommits: it promises more memory in total than the machine has, betting that most of it is never touched. When the bet loses, the out-of-memory (OOM) killer picks a process to end. Swap is the other pressure valve: the kernel copies rarely used pages to disk and frees the RAM, at the cost of a slow page fault when they're needed again.

Within its own virtual address space, a process's memory is divided into regions with very different rules (code, static data, memory-mapped files, and more). Two of them cause most of the day-to-day trouble.

## The Stack: Fast, Automatic, Bounded.

The stack is a contiguous region that grows and shrinks in a strict, predictable pattern: every function call pushes a new stack frame (its local variables, its arguments, the address to return to), and every return pops that frame off. Allocation is just moving a single pointer; deallocation is moving it back. There is no bookkeeping, because the order is guaranteed: whatever was allocated last is always freed first.

That guarantee is what makes the stack fast. It's also why it's bounded: typically a few megabytes per thread (on Linux, the main thread's stack may grow up to ulimit dash S, 8 megabytes by default, and each new thread gets a fixed-size stack when it starts; Go's goroutines are the exception, with small stacks the runtime grows on demand). Recurse too deep, and you run off the end of that fixed region: Stack Overflow Error on the JVM, a segfault in C. (Python raises Recursion Error at its own depth limit, 1,000 calls by default, to stop before the real stack runs out.) Recursion covers the call-stack mechanics of how that happens frame by frame; this article is about where those frames physically live and why the region has a ceiling at all.

## The Heap: Flexible, Manual (or Managed), Unbounded-ish.

The heap is the region for everything that has to outlive the function that created it, or whose size isn't known until runtime: an object returned from a function, a list that grows based on user input, anything with a lifetime that doesn't match the tidy push or pop discipline of the stack.

Because heap allocations can be freed in any order, not just last-in-first-out, an allocator (in the C library or the language runtime) has to track what's used and what's free, using structures far more complex than a single pointer. It requests large chunks from the operating system (with mmap or brk on Linux) and carves them up. That bookkeeping is real work, which is why heap allocation is measurably slower than stack allocation, and why deciding when heap memory can be freed is an entire subfield: manual (malloc or free in C, new or delete in C plus plus), reference-counted (Python's default, Swift), or tracing garbage collection (Java, Go, JavaScript). Different languages, same underlying problem: the stack's automatic bookkeeping doesn't apply here, so something else has to.

Here is how Stack and Heap compare, point by point.

Allocation speed: for Stack, Extremely fast (pointer move); for Heap, Slower (find free space, track it).

Lifetime: for Stack, Tied to the function call; for Heap, Independent, until explicitly or automatically freed.

Size: for Stack, Fixed, small (MBs), set at thread start; for Heap, Large, grows as needed (up to the process's virtual address space).

Failure mode: for Stack, Stack overflow: too much recursion or local data; for Heap, Out of memory: the allocator can't find or get more space.

Who manages it: for Stack, Compiler-generated code (the calling convention), automatically; for Heap, The allocator, plus either the programmer or a garbage collector.

## Why This Matters for Production Code.

The three layers explain four recurring production surprises:

Why does this recursive function crash on large input but the iterative version doesn't?: the iterative version uses a handful of stack frames or heap-allocated state; the recursive one adds a stack frame per call, and the stack's fixed size doesn't care how clean the solution reads.

Container memory limits count physical pages, not virtual addresses. A container's limit is enforced by a Linux control group (cgroup), which charges the container for the physical pages it actually uses (its resident memory, plus page cache for files it touched). Reserving virtual address space costs nothing against the limit; touching the pages does. Cross the limit and the kernel's OOM killer ends a process in the container, which is the mechanism behind OOM Killed in Kubernetes. A JVM's dash X M X is a different, inner ceiling: it caps the garbage-collected heap only, so a JVM with dash X M X equal to its container limit still gets killed once thread stacks, metaspace, and native buffers push it over.

Large objects on the heap are slow to allocate is specific, not vague. Every heap allocation involves the allocator searching for a suitable free block; a tight loop that allocates on every iteration (a common Python or JavaScript performance bug) is paying that search cost repeatedly, where a stack-based or preallocated alternative wouldn't.

Passing large structs by value versus by reference is a stack-size question. Every argument passed by value gets copied into the callee's stack frame; large value types passed deep into a call chain make every frame larger along the way.

## Key Takeaways.

Here are seven concepts and, for each one, what it means.

Virtual memory: Every process gets its own private address space, separate from physical addresses.

MMU or page table: The hardware and OS mechanism that translates virtual addresses to physical ones, one table per process, cached in the TLB.

Demand paging: Physical pages are assigned on first touch (a page fault), so virtual size far exceeds resident size.

Stack: Fast, automatic, fixed-size region for function calls and local variables, last-in-first-out.

Heap: Flexible, larger region for data that outlives its creating function; needs explicit or managed cleanup.

Container memory limit: Counts physical pages actually used, not reserved address space.

Isolation via translation: Two processes can't collide in memory because their virtual addresses don't even point to the same physical hardware.

The illusion every process is given, a private address space of its own, is also the reason a bug in one process can't silently corrupt another's data. Understanding where that lie is implemented is the last piece needed before the operating system itself: the program that hands out this fiction, one process at a time.
