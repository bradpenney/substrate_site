---
title: "The Stack and the Heap"
---

Substrate. Computer Science, Programming in C. The Stack and the Heap.

[pause 1]

This function looks harmless, and returns something useless:

The code is on the page.

The address was right while the function was running. When it returned, id stopped existing, and the caller was left with the address of nothing useful.

Every variable in C has a lifetime, and most memory bugs come from using something outside it. Where a value lives decides who ends its lifetime. On the stack, the function's return does. On the heap, you do, and nobody reminds you. This article takes the two in turn, then uses a tool to find the usual mistakes with the heap. It assumes you can read a pointer.

What You'll Learn.

By the end of this article, you'll be able to:

Say when a variable's memory is released, from where it was declared. Allocate memory that outlives its function, and release it exactly once. Decide between the stack and the heap for a given piece of data. Find leaks, use-after-free and double frees with one compiler flag.

In the figure: A timeline of main calling make ids. On the stack, make ids has its own frame holding the variables count and ids; the frame disappears when the function returns. On the heap, the block of 4000 bytes from malloc appears during make ids and stays after it returns, until main calls free.

## The Stack: Memory That Cleans Up After Itself.

Each time a function is called, it gets a block of memory for its local variables, called a stack frame. Frames pile up as functions call each other, and each is taken off when its function returns. That's all the cleanup there is, which makes the stack very fast: reserving a frame is one adjustment to one number.

Two limits come with it.

The lifetime isn't yours to choose. A local variable ends with its block, as next id showed. GCC warns about the obvious cases:

The page shows it.

The space is small. On most Linux systems the main thread's stack may grow to 8 megabytes, which ulimit dash S reports in kilobytes:

The command is on the page.

A 50 megabytes array doesn't fit, and the compiler doesn't mention it:

The code is on the page.

That's a stack overflow. The more usual way to cause one is a recursive function that never stops: every call adds a frame, until there's no room for the next.

## The Heap: Memory You Ask For.

When data has to outlive the function that made it, or is large, or has a size known only once the program is running, it goes on the heap. malloc reserves a number of bytes and returns their address. They stay reserved until that address is given to free:

Note one. malloc counts in bytes, so multiply by the size of one element. Writing sizeof star ids instead of sizeof int keeps it right if the type changes later.

Note two. malloc returns a null pointer when it can't provide the memory. Check before using it.

Note three. This returns an address, just as next id did. This one stays good, because the memory isn't tied to the function.

Note four. The end of the lifetime, written out by hand.

The variable ids inside make ids is itself on the stack, and vanishes on return like any other. What survives is the block it pointed to. A pointer and the thing it points at have separate lifetimes, and the rest of this article is about what happens when they get out of step.

malloc leaves whatever was in the memory before. Use calloc count sizeof star ids when it should start as zeros; it also checks that the multiplication doesn't overflow.

## Three Ways to Get It Wrong.

Each mistake is one line away from the correct program, and each is a free at the wrong time:

A leak: no free at all. The program works, and grows. In a command that runs for a second it doesn't matter; in a server that leaks a little on every request, it ends with the kernel's out-of-memory killer. Use after free: the memory is read or written once it's been given back. It may still hold the old value, or something else's data by now, so the program can pass every test and fail in production.

Double free: the same address is released twice, which corrupts the allocator's own records.

The last two are also security holes. Being able to steer what lands in freed memory is a standard way of taking over a program, and a large share of serious vulnerabilities in C code begin this way.

## Let the Compiler Find Them.

Careful reading misses these. GCC and Clang include AddressSanitizer, which checks every access while the program runs. It's one flag:

dash G adds line numbers to the reports. On Fedora and RHEL, the library is a separate package: sudo dnf install libasan.

The correct program prints its line and nothing else. With free ids deleted, the leak is reported when the program ends, along with the place the memory came from:

The page shows it.

Reading ids 0 after free ids stops the program on the spot, with all three places that matter:

The page shows it.

It shows where the memory was used, where it was freed, and where it was allocated. Without the tool, finding those can take an afternoon.

Programs run noticeably slower and use more memory this way, so it's for development and tests rather than release builds. Turn it on for every test run, and it checks whatever your tests reach.

## Choosing Between Them.

Use the stack unless there's a reason not to. There are three reasons:

It has to outlive the function: A record that's loaded once and used by the rest of the program.

It's large: An image, a file's whole contents.

Its size isn't known until the program runs: However many lines the input turns out to have.

When it does go on the heap, decide at the same moment who frees it. The usual convention is that a function which returns allocated memory says so in its comment, and the caller frees it. Matching pairs help too: a config load with a config free beside it is hard to misuse.

## Key Takeaways.

Here is how Stack and Heap compare, point by point.

Reserved by: for Stack, Calling the function; for Heap, malloc or calloc.

Released by: for Stack, Returning from it; for Heap, free, exactly once.

Size: for Stack, Small: 8 megabytes is usual on Linux; for Heap, Limited by the machine's memory.

Typical mistake: for Stack, Returning a local's address; for Heap, Leaks, use after free, double free.

What catches it: for Stack, dash Wall; for Heap, -fsanitize equals address.
