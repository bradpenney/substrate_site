---
title: "How C Compiles: Preprocessor, Compiler, Assembler, Linker"
heading: "From Source to Executable"
description: "gcc runs four programs in a row. Stop it after each one, see what comes out, and learn which stage 'undefined reference' and 'implicit declaration' come from."
date: "2026-12-28 07:10"
reviewed: "2026-12-28"
level: Essentials
---

Two error messages meet everyone who writes C, and they look like the same complaint:

```text title="Two errors about one missing function"
error: implicit declaration of function ‘greet’
undefined reference to `greet'
```

They come from different programs, minutes apart in a large build, and need different fixes. `gcc` isn't one tool. It runs four in a row, each turning one kind of file into the next, and knowing which one is complaining is most of the answer.

This article takes a three-file program through the four stages, stopping after each to see what it made. By the end, both messages explain themselves.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Name the four stages and what each one produces
- Stop `gcc` after any of them and read the result
- Tell a compiler error from a linker error, and fix each
- Explain what a header is for, and what it doesn't do
:::

<figure>
<img src="/images/c/compilation_process/four_stages.svg" alt="main.c and greet.c each go separately through the preprocessor, the compiler and the assembler, becoming main.o and greet.o. The linker then joins both object files and the C library into one executable, app. An implicit declaration error comes from the compiler, while looking at one file. An undefined reference error comes from the linker, while joining them." loading="lazy">
<figcaption>Three stages see one file at a time. Only the linker sees them all.</figcaption>
</figure>

## The Program

It's hello world, split across files the way real programs are:

```c title="greet.h"
void greet(const char *name);
```

```c title="greet.c"
#include <stdio.h>
#include "greet.h"

void greet(const char *name) {
    printf("hello, %s\n", name);
}
```

```c title="main.c"
#include "greet.h"

#define NAME "world"

int main(void) {
    greet(NAME);
    return 0;
}
```

One command builds it, and hides everything this article is about:

```bash title="Compile and Run"
gcc -std=c23 -Wall -Wextra -pedantic -o app main.c greet.c
./app
# hello, world
```

## Stage 1: The Preprocessor

The preprocessor handles every line that starts with `#`. It works on text and knows nothing about C. `-E` stops after it and prints the result:

```bash title="Stop After Preprocessing"
gcc -std=c23 -E main.c
```

```c title="Output (lines beginning with # left out)"
void greet(const char *name);

int main(void) {
    greet("world");
    return 0;
}
```

The `#include` line has been replaced by the contents of `greet.h`, and `NAME` by its text. That's all either of them does. Run the same thing on `greet.c` and several hundred lines come out, nearly all of them from `<stdio.h>`.

It also shows what a **header** is: a file of declarations to paste in. `greet.h` says that a function named `greet` exists and what it takes. It doesn't contain the function.

## Stage 2: The Compiler

The compiler proper takes that expanded text and turns it into **assembly language**, a readable form of the processor's own instructions. `-S` stops here and writes `main.s`:

```bash title="Stop After Compiling"
gcc -std=c23 -Wall -Wextra -pedantic -S main.c
```

```asm title="main.s (the instructions only, on 64-bit x86)"
main:
	pushq	%rbp
	movq	%rsp, %rbp
	movl	$.LC0, %edi
	call	greet
	movl	$0, %eax
	popq	%rbp
	ret
```

You don't need to read assembly to get something from it. `call greet` is there, and nothing in this file says where `greet` is. The compiler took the declaration's word for it.

This is the only stage that understands C, so type errors, syntax errors and nearly every warning come from here. So does the first message from the introduction. Delete `#include "greet.h"` from `main.c`, and the compiler meets a call to something nobody declared:

```text title="Compiler Output"
error: implicit declaration of function ‘greet’ [-Wimplicit-function-declaration]
```

The fix is to include the right header. Whether `greet` exists anywhere doesn't come into it yet.

## Stage 3: The Assembler

The assembler translates the instructions into machine code and writes an **object file**. `-c` stops here, and it's the flag you'll meet in real builds:

```bash title="Stop After Assembling"
gcc -std=c23 -Wall -Wextra -pedantic -c main.c greet.c
ls *.o
# greet.o  main.o
```

Each source file becomes its own object file, without any knowledge of the others. That's what makes large builds bearable: change one file, and only that one has to be compiled again. Tools such as `make` exist to work out which.

An object file is machine code with gaps. `nm` lists what it provides and what it's missing:

```bash title="List the Symbols"
nm main.o
nm greet.o
```

```text title="Output"
                 U greet
0000000000000000 T main

0000000000000000 T greet
                 U printf
```

`T` marks something defined in this file, and `U` something undefined that it needs. `main.o` needs a `greet`; `greet.o` has one, and needs a `printf`. The pieces fit, but they haven't been joined yet.

## Stage 4: The Linker

The linker does that. It takes all the object files and libraries, matches every `U` with a `T`, and writes the executable:

```bash title="Link"
gcc -o app main.o greet.o
```

Leave out `greet.o`, and one `U` has no partner:

```text title="Linker Output: gcc -o app main.o"
ld: main.o: in function `main':
main.c:(.text+0xa): undefined reference to `greet'
collect2: error: ld returned 1 exit status
```

That's the second message, and it tells you who's speaking: `ld` is the linker. The declaration was fine, the code compiled, and the function's body isn't in anything the linker was given. Including another header won't help. The fix is to add the missing file or library.

Libraries are the case that catches people. The maths functions live in a separate library, so a program that includes `<math.h>` correctly can still fail:

```text title="gcc -o mathy mathy.c"
undefined reference to `cos'
```

```bash title="Name the Library, After the Files That Use It"
gcc -std=c23 -o mathy mathy.c -lm
```

The opposite mistake has its own message. If two object files both define `greet`, the linker won't choose between them:

```text title="Linker Output"
multiple definition of `greet'; greet.o: first defined here
```

The usual cause is a function's body placed in a header, and so pasted into every file that includes it. Headers declare; source files define.

`printf` needed no flag because `gcc` links the C library by itself. By default it's linked **dynamically**: the executable records that it needs `libc.so.6`, and the system loads that when the program starts. `ldd app` lists what a program expects to find, which is also why a program built on one system can fail to start on another.

## Which Stage Is Complaining?

Look at the wording before the code:

| The message says | Stage | What to do |
|:-----------------|:------|:-----------|
| `No such file or directory`, on an `#include` line | Preprocessor | Correct the name, or add the directory with `-I` |
| `error: expected ';'`, `implicit declaration`, any `-W…` warning | Compiler | Fix the source, or include the right header |
| `undefined reference`, `multiple definition`, `ld returned 1` | Linker | Add, or remove, an object file or library |
| `error while loading shared libraries` | None: the program is starting | Install the library on this machine |

## Practice Problems

::::question[Practice Problem 1: Name the Stage]{collapsed}

Which stage replaces `NAME` with `"world"`? Which one would notice `greet(42)`? Which one would notice that `greet.c` was never compiled?

:::tip[Solution]{collapsed}

The preprocessor, the compiler and the linker, in that order.

The compiler can object to `greet(42)` because the declaration in `greet.h` says the argument is a `const char *`. Without the header, there'd be nothing to check the call against.
:::

::::

::::question[Practice Problem 2: Read the Symbols]{collapsed}

`nm parser.o` shows `T parse_line`, `U read_file` and `U strlen`. Your link fails with an undefined reference to `read_file` and doesn't mention `strlen`. Why only the one?

:::tip[Solution]{collapsed}

`strlen` is in the C library, which `gcc` links without being asked. `read_file` is your own, or belongs to a library you haven't named. Find the source file that defines it, and add its object file to the link.
:::

::::

::::question[Practice Problem 3: Rebuild as Little as Possible]{collapsed}

You change the message inside `greet.c`. Which commands are needed to rebuild `app`, and which files don't have to be touched? What if you change `greet.h`?

:::tip[Solution]{collapsed}

```bash title="Rebuild After Changing greet.c"
gcc -std=c23 -Wall -Wextra -pedantic -c greet.c
gcc -o app main.o greet.o
```

`main.o` is still good, since nothing it was made from has changed.

`greet.h` is pasted into both source files, so changing it means compiling both again. Forgetting that leaves two object files that disagree about the function, and the linker compares only names, so it won't notice.
:::

::::

## Key Takeaways

| Stage | Turns | Into | Stop there with |
|:------|:------|:-----|:----------------|
| **Preprocessor** | Source with `#` lines | Plain C | `-E` |
| **Compiler** | C | Assembly (`.s`) | `-S` |
| **Assembler** | Assembly | An object file (`.o`) | `-c` |
| **Linker** | Object files and libraries | The executable | |

## What's Next

**[How Parsers Work (Computer Science)](/cs/efficiency/how_parsers_work/)**: what happens inside stage 2 before the compiler can decide that a semicolon is missing.

## Further Reading

### Official Documentation

- [GCC: Overall Options](https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html): `-E`, `-S`, `-c` and the stages in GCC's own words
- [GCC: Options for Linking](https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html): `-l`, and why its position on the line matters

### Language Reference

- [cppreference: Phases of translation](https://en.cppreference.com/w/c/language/translation_phases): The standard's more detailed list

### Related Articles

- [Hello World](/c/hello_world/): The one-file version, and the compiler's flags
- [What Is a Pointer?](/c/what_is_a_pointer/): What `const char *name` means in the header
