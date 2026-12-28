---
title: "Stack vs. Heap in C: Where Variables Live, and How Long"
heading: "The Stack and the Heap"
description: "Local variables vanish when their function returns; malloc memory stays until you free it. See both, and catch leaks and use-after-free with AddressSanitizer."
date: "2026-12-28 07:13"
reviewed: "2026-12-28"
level: Essentials
---

This function looks harmless, and returns something useless:

```c title="A function that returns a bad address"
int *next_id(void) {
    int id = 42;
    return &id;
}
```

The address was right while the function was running. When it returned, `id` stopped existing, and the caller was left with the address of nothing useful.

Every variable in C has a **lifetime**, and most memory bugs come from using something outside it. Where a value lives decides who ends its lifetime. On the **stack**, the function's return does. On the **heap**, you do, and nobody reminds you. This article takes the two in turn, then uses a tool to find the usual mistakes with the heap. It assumes you can read [a pointer](/c/what_is_a_pointer/).

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Say when a variable's memory is released, from where it was declared
- Allocate memory that outlives its function, and release it exactly once
- Decide between the stack and the heap for a given piece of data
- Find leaks, use-after-free and double frees with one compiler flag
:::

<figure>
<img src="/images/c/stack_vs_heap/two_lifetimes.svg" alt="A timeline of main calling make_ids. On the stack, make_ids has its own frame holding the variables count and ids; the frame disappears when the function returns. On the heap, the block of 4000 bytes from malloc appears during make_ids and stays after it returns, until main calls free." loading="lazy">
<figcaption>The function's own variables end with the function. The block it allocated doesn't.</figcaption>
</figure>

## The Stack: Memory That Cleans Up After Itself

Each time a function is called, it gets a block of memory for its local variables, called a **stack frame**. Frames pile up as functions call each other, and each is taken off when its function returns. That's all the cleanup there is, which makes the stack very fast: reserving a frame is one adjustment to one number.

Two limits come with it.

**The lifetime isn't yours to choose.** A local variable ends with its block, as `next_id` showed. GCC warns about the obvious cases:

```text title="Compiler Output"
warning: function returns address of local variable [-Wreturn-local-addr]
```

**The space is small.** On most Linux systems the main thread's stack may grow to 8 MB, which `ulimit -s` reports in kilobytes:

```bash title="Check the Limit"
ulimit -s
# 8192
```

A 50 MB array doesn't fit, and the compiler doesn't mention it:

```c title="deep.c"
#include <stdio.h>

int main(void) {
    char image[50 * 1024 * 1024];
    image[0] = 1;
    printf("%d\n", image[0]);
    return 0;
}
```

```text title="Output"
Segmentation fault (core dumped)
```

That's a **stack overflow**. The more usual way to cause one is a recursive function that never stops: every call adds a frame, until there's no room for the next.

## The Heap: Memory You Ask For

When data has to outlive the function that made it, or is large, or has a size known only once the program is running, it goes on the heap. `malloc` reserves a number of bytes and returns their address. They stay reserved until that address is given to `free`:

```c title="heap.c"
#include <stdio.h>
#include <stdlib.h>

int *make_ids(size_t count) {
    int *ids = malloc(count * sizeof *ids);  // (1)!
    if (ids == nullptr) {  // (2)!
        return nullptr;
    }
    for (size_t i = 0; i < count; i++) {
        ids[i] = (int)i + 1;
    }
    return ids;  // (3)!
}

int main(void) {
    int *ids = make_ids(1000);
    if (ids == nullptr) {
        fprintf(stderr, "out of memory\n");
        return 1;
    }
    printf("last id: %d\n", ids[999]);
    free(ids);  // (4)!
    return 0;
}
```

1. `malloc` counts in bytes, so multiply by the size of one element. Writing `sizeof *ids` instead of `sizeof(int)` keeps it right if the type changes later.
2. `malloc` returns a null pointer when it can't provide the memory. Check before using it.
3. This returns an address, just as `next_id` did. This one stays good, because the memory isn't tied to the function.
4. The end of the lifetime, written out by hand.

```text title="Output"
last id: 1000
```

The variable `ids` inside `make_ids` is itself on the stack, and vanishes on return like any other. What survives is the block it pointed to. A pointer and the thing it points at have separate lifetimes, and the rest of this article is about what happens when they get out of step.

`malloc` leaves whatever was in the memory before. Use `calloc(count, sizeof *ids)` when it should start as zeros; it also checks that the multiplication doesn't overflow.

## Three Ways to Get It Wrong

Each mistake is one line away from the correct program, and each is a `free` at the wrong time:

- **A leak:** no `free` at all. The program works, and grows. In a command that runs for a second it doesn't matter; in a server that leaks a little on every request, it ends with the kernel's [out-of-memory killer](/linux/efficiency/memory_swap_oom/).
- **Use after free:** the memory is read or written once it's been given back. It may still hold the old value, or something else's data by now, so the program can pass every test and fail in production.
- **Double free:** the same address is released twice, which corrupts the allocator's own records.

The last two are also security holes. Being able to steer what lands in freed memory is a standard way of taking over a program, and a large share of serious vulnerabilities in C code begin this way.

## Let the Compiler Find Them

Careful reading misses these. GCC and Clang include **AddressSanitizer**, which checks every access while the program runs. It's one flag:

```bash title="Build With AddressSanitizer"
gcc -std=c23 -Wall -Wextra -pedantic -g -fsanitize=address -o heap heap.c  # (1)!
./heap
```

1. `-g` adds line numbers to the reports. On Fedora and RHEL, the library is a separate package: `sudo dnf install libasan`.

The correct program prints its line and nothing else. With `free(ids)` deleted, the leak is reported when the program ends, along with the place the memory came from:

```text title="A Leak (shortened)"
==621153==ERROR: LeakSanitizer: detected memory leaks

Direct leak of 4000 byte(s) in 1 object(s) allocated from:
    #0 in malloc
    #1 in make_ids leak.c:5
    #2 in main leak.c:16

SUMMARY: AddressSanitizer: 4000 byte(s) leaked in 1 allocation(s).
```

Reading `ids[0]` after `free(ids)` stops the program on the spot, with all three places that matter:

```text title="Use After Free (shortened)"
==621162==ERROR: AddressSanitizer: heap-use-after-free on address 0x7da49b3e0100
READ of size 4 at 0x7da49b3e0100 thread T0
    #0 in main uaf.c:23
freed by thread T0 here:
    #1 in main uaf.c:22
previously allocated by thread T0 here:
    #1 in make_ids uaf.c:5
```

It shows where the memory was used, where it was freed, and where it was allocated. Without the tool, finding those can take an afternoon.

Programs run noticeably slower and use more memory this way, so it's for development and tests rather than release builds. Turn it on for every test run, and it checks whatever your tests reach.

## Choosing Between Them

Use the stack unless there's a reason not to. There are three reasons:

| Reason | Example |
|:-------|:--------|
| It has to outlive the function | A record that's loaded once and used by the rest of the program |
| It's large | An image, a file's whole contents |
| Its size isn't known until the program runs | However many lines the input turns out to have |

When it does go on the heap, decide at the same moment who frees it. The usual convention is that a function which returns allocated memory says so in its comment, and the caller frees it. Matching pairs help too: a `config_load` with a `config_free` beside it is hard to misuse.

## Practice Problems

::::question[Practice Problem 1: Where Does It Go?]{collapsed}

Stack or heap: a loop counter; a 200 MB file read into memory; a 64-byte buffer for formatting one log line; a list of users returned to the caller?

:::tip[Solution]{collapsed}

- **Loop counter:** stack.
- **200 MB file:** heap. It's 25 times the usual stack limit.
- **64-byte buffer:** stack. It's small and finished with when the function is.
- **List of users:** heap, because it outlives the function that builds it.
:::

::::

::::question[Practice Problem 2: Spot the Leak]{collapsed}

```c
char *buffer = malloc(1024);
if (buffer == nullptr) {
    return -1;
}
if (read_request(buffer, 1024) < 0) {
    return -1;
}
free(buffer);
return 0;
```

When does this leak, and what would find it?

:::tip[Solution]{collapsed}

Whenever `read_request` fails: that path returns without freeing `buffer`. Early returns are where most leaks live, because the normal path is the one that gets tested.

AddressSanitizer finds it, provided a test makes `read_request` fail. The fix is a `free(buffer);` before the second `return -1;`.
:::

::::

::::question[Practice Problem 3: One Pointer Left Behind]{collapsed}

After `free(ids);`, a colleague adds `ids = nullptr;`. What does it achieve, and what doesn't it?

:::tip[Solution]{collapsed}

It makes later mistakes through *that variable* safe or obvious: `free(nullptr)` does nothing, and following a null pointer crashes at once instead of quietly reading freed memory.

It does nothing for any other copy of the address. If `make_ids`'s caller stored the pointer in two places, the second one is still dangling.
:::

::::

## Key Takeaways

| | Stack | Heap |
|:--|:------|:-----|
| **Reserved by** | Calling the function | `malloc` or `calloc` |
| **Released by** | Returning from it | `free`, exactly once |
| **Size** | Small: 8 MB is usual on Linux | Limited by the machine's memory |
| **Typical mistake** | Returning a local's address | Leaks, use after free, double free |
| **What catches it** | `-Wall` | `-fsanitize=address` |

## What's Next

**[From Source to Executable](/c/compilation_process/)**: what `gcc` does between your source file and the program, and which step each error comes from.

## Further Reading

### Official Documentation

- [GCC instrumentation options](https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html): `-fsanitize=address` and the other sanitizers
- [Clang: AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html): What it detects, and what it costs

### Language Reference

- [cppreference: Storage duration](https://en.cppreference.com/w/c/language/storage_duration): The standard's own terms for these lifetimes
- [cppreference: `malloc`](https://en.cppreference.com/w/c/memory/malloc): What it promises and what it doesn't

### Related Articles

- [What Is a Pointer?](/c/what_is_a_pointer/): Addresses, and how to follow them
- [Swap and the OOM Killer (Linux)](/linux/efficiency/memory_swap_oom/): What happens when a leak reaches the end of memory
