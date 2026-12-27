---
title: "Pointers in C: What They Hold and Why They Exist"
heading: "What Is a Pointer?"
description: "A pointer is a variable that holds an address. See real addresses print, change a value through one, pass one to a function, and read the errors they cause."
date: ""
level: Essentials
---

A function in C can't change a variable that belongs to its caller. It's given a copy, works on the copy, and the copy disappears when it returns. Yet `scanf` manages to fill in a variable you hand it, and every `scanf` example has a mysterious `&` in front of the name.

That `&` is the whole subject. Instead of the value, the caller hands over the value's *location*, and with a location a function can reach the original. A **pointer** is a variable that holds such a location. This article prints some real ones, uses one to change a variable from somewhere else, and then looks at the ways a location can be wrong, which is where C gets its reputation.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Read a declaration such as `int *p` and say what's stored where
- Use `&` to get an address and `*` to follow one
- Write a function that changes its caller's variable
- Recognize the crash and the compiler warnings that a bad pointer causes
:::

## Every Variable Has an Address

Memory is a long row of bytes, and each byte has a number, its **address**. A variable occupies some of those bytes. An `int` on today's desktops and servers takes four, and its address is the number of the first one.

A pointer is an ordinary variable whose value happens to be one of those numbers:

<figure>
<img src="/images/c/what_is_a_pointer/two_variables.svg" alt="Two boxes in memory. The first is the variable port, at address 0x7ffebc963d54, holding 8080. The second is the variable p, somewhere else in memory, holding the value 0x7ffebc963d54. An arrow runs from p to port. Below: ampersand port gives the address; star p follows it to 8080." loading="lazy">
<figcaption>Two variables. One holds a port number; the other holds the first one's address.</figcaption>
</figure>

This program makes the picture real:

```c title="pointer.c"
#include <stdio.h>

int main(void) {
    int port = 8080;
    int *p = &port;  // (1)!

    printf("port lives at %p and holds %d\n", (void *)&port, port);  // (2)!
    printf("p holds       %p\n", (void *)p);
    printf("*p is         %d\n", *p);  // (3)!

    *p = 9090;  // (4)!
    printf("port is now   %d\n", port);
    return 0;
}
```

1. `int *p` declares `p` as a pointer to an `int`. `&port` is the address of `port`, so `p` now holds that address.
2. `%p` prints an address, and expects a `void *`, which is why the pointers are converted first.
3. `*p` follows the address and reads the `int` that's there. This is called **dereferencing**.
4. The same thing on the left of `=` writes there instead.

```bash title="Compile and Run"
gcc -std=c23 -Wall -Wextra -pedantic -o pointer pointer.c
./pointer
```

```text title="Output (your addresses will differ, and change on every run)"
port lives at 0x7ffebc963d54 and holds 8080
p holds       0x7ffebc963d54
*p is         8080
port is now   9090
```

The last line is the one to stop at. Nothing in the program assigned to `port` by name after the first line, and it changed anyway, because `p` led to it.

:::tip[Two Jobs for One Star]
`*` means different things in a declaration and in an expression. In `int *p` it's part of the type: "p is a pointer to int". In `*p = 9090` it's an instruction: "go to where p points". Reading the declaration as "`*p` is an int" makes both fit.
:::

## Letting a Function Change Your Variable

With that in hand, the opening puzzle is easy to take apart. C passes every argument by value, so a function always gets a copy. Here are two functions trying to do the same job:

```c title="copy.c"
#include <stdio.h>

void retry_copy(int attempts) {
    attempts = attempts + 1;  // (1)!
}

void retry_shared(int *attempts) {
    *attempts = *attempts + 1;  // (2)!
}

int main(void) {
    int attempts = 0;

    retry_copy(attempts);
    printf("after retry_copy:   %d\n", attempts);

    retry_shared(&attempts);  // (3)!
    printf("after retry_shared: %d\n", attempts);
    return 0;
}
```

1. Adds one to this function's own copy, which is discarded on the next line.
2. Follows the address and adds one to whatever is there: the caller's variable.
3. The `&` is visible at the call, so a reader can see which calls might change `attempts`.

```text title="Output"
after retry_copy:   0
after retry_shared: 1
```

The pointer is copied too, as every argument is. A copy of an address still leads to the same place, and that's enough. `scanf("%d", &n)` works the same way: it needs to know where to put what it read.

The same trick serves a second purpose. Copying four bytes costs nothing, but copying a structure of several kilobytes on every call does, and a pointer to it is eight bytes on a 64-bit machine whatever the size. When a function only reads what it's pointed at, say so with `const`, as in `void print_config(const struct config *c)`, and the compiler rejects any attempt to write through it.

## Arrays Are Rows of Addresses

An array's elements sit side by side in memory, so knowing where the first one is means knowing where all of them are. In most expressions, C turns an array's name into exactly that, a pointer to its first element:

```c title="array.c"
#include <stdio.h>

int main(void) {
    int ports[3] = {80, 443, 8080};
    int *p = ports;  // (1)!

    for (int i = 0; i < 3; i++) {
        printf("%p holds %d\n", (void *)(p + i), *(p + i));  // (2)!
    }
    return 0;
}
```

1. No `&` needed: `ports` becomes a pointer to `ports[0]`.
2. `p + i` moves on by `i` *elements*, not `i` bytes.

```text title="Output"
0x7ffe5aa64794 holds 80
0x7ffe5aa64798 holds 443
0x7ffe5aa6479c holds 8080
```

The addresses go up by four, the size of an `int`, although the code only added one. That's why a pointer has a type: `int *` tells the compiler how far apart the elements are. And `ports[i]` is defined as `*(ports + i)`, so the square brackets have been doing this all along.

One thing gets lost on the way. A pointer doesn't know how many elements follow it. A function that receives an array receives only a pointer, so the length has to be passed beside it, and nothing stops a loop that runs too far.

## When the Address Is Wrong

C follows whatever address it's given. There are three common ways to give it a bad one, and compiling with warnings on catches some of them before the program ever runs.

**A null pointer** points at nothing, on purpose. It's how C says "there isn't one", and following it is a crash:

```c title="null.c"
int *p = nullptr;  // (1)!
printf("%d\n", *p);
```

1. `nullptr` arrived in C23. Older code uses `NULL`, which does the same job here.

```text title="Output"
Segmentation fault (core dumped)
```

A **segmentation fault** is the operating system stopping a program that touched memory it doesn't own. The exit status is 139, which is 128 plus the signal's number, 11. If a function can return a null pointer, check before following it.

**A value where an address belongs** is what happens when the `&` is forgotten. The number itself gets treated as a location, and GCC points it out:

```text title="scanf without the ampersand"
warning: format ‘%d’ expects argument of type ‘int *’, but argument 2 has type ‘int’ [-Wformat=]
```

**An address that used to be right** is the subtle one. This function returns the location of a variable that stops existing as the function returns:

```c title="dangling.c"
int *next_id(void) {
    int id = 42;
    return &id;
}
```

```text title="Compiler Output"
dangling.c:5:12: warning: function returns address of local variable [-Wreturn-local-addr]
```

It's called a **dangling pointer**. A null pointer fails loudly and at once; a dangling one may crash, or may appear to work for months. Why the variable stops existing, and where to put a value that has to outlive its function, is the subject of [The Stack and the Heap](/c/stack_vs_heap/).

## Practice Problems

::::question[Practice Problem 1: Follow the Assignments]{collapsed}

What does this print?

```c
int a = 10;
int b = 20;
int *p = &a;
*p = b;
p = &b;
*p = 30;
printf("%d %d\n", a, b);
```

:::tip[Solution]{collapsed}

`20 30`. `*p = b` writes 20 to where `p` points, which is `a`. `p = &b` changes the pointer itself, and touches neither number. `*p = 30` then writes to `b`.

Assigning to `*p` changes what's at the address. Assigning to `p` changes which address.
:::

::::

::::question[Practice Problem 2: Swap]{collapsed}

Write `swap`, a function that exchanges two `int` variables belonging to its caller. How is it called?

:::tip[Solution]{collapsed}

```c title="swap"
void swap(int *a, int *b) {
    int saved = *a;
    *a = *b;
    *b = saved;
}
```

It's called with two addresses: `swap(&x, &y);`. A version that takes plain `int` parameters exchanges two copies and changes nothing.
:::

::::

::::question[Practice Problem 3: The Missing Length]{collapsed}

A function is declared as `int sum(const int *values)`. What's missing, and why can't the function work it out?

:::tip[Solution]{collapsed}

The number of elements. The function receives one address, and nothing at that address says where the array ends. `sizeof values` doesn't help: it gives the size of the pointer, usually 8.

The usual form is `int sum(const int *values, size_t count)`.
:::

::::

## Key Takeaways

| Written | Meaning |
|:--------|:--------|
| **`int *p`** | `p` holds the address of an `int` |
| **`&x`** | The address of `x` |
| **`*p`** | The value at the address in `p`, to read or to write |
| **`p + 1`** | The next element, however many bytes that is |
| **`nullptr`** | A pointer to nothing; following it is a crash |
| **`const int *p`** | The value can be read through `p`, not changed |

## What's Next

**[The Stack and the Heap](/c/stack_vs_heap/)**: where variables live, how long for, and why `next_id` handed back an address that was no longer any good.

## Further Reading

### Language Reference

- [cppreference: Pointer declaration](https://en.cppreference.com/w/c/language/pointer) - The full syntax, including pointers to functions
- [cppreference: Array to pointer conversion](https://en.cppreference.com/w/c/language/array) - When an array's name becomes a pointer, and the few cases when it doesn't

### Related Articles

- [Hello World](/c/hello_world/) - The compiler flags used here, one by one
