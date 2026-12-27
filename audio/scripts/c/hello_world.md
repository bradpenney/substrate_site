---
title: "Hello World"
---

Substrate. Computer Science, Programming in C. Hello World.

[pause 1]

Every C program, from a five-line utility to the Linux kernel, has the same outline: headers that declare what the code uses, a main function where execution starts, and a compiler that turns the source into a native executable. Hello, world, the first example in Kernighan and Ritchie's The C Programming Language (1978), is the smallest program that shows all three.

This page writes that program, explains each line, compiles it with strict warnings, and shows the exit status it hands back to the shell.

In the figure: hello dot c goes into gcc with -std equals c23 dash Wall -Wextra -pedantic. If the stdio dot h include is missing, gcc stops with error: implicit declaration of function printf and no executable. Otherwise it builds the native executable hello. Running dot slash hello produces two things: the text hello, world on standard output, and exit status 0, which echo dollar question mark reads.

## Installing a Compiler.

C source has to be compiled before it runs, so a compiler comes first. The examples use gcc; clang accepts the same flags. C23 support (-std equals c23) needs GCC 14 or Clang 18 or later; older compilers spell it -std equals c2x.

The page covers this for Linux, macOS, and Windows.

For Linux, the commands are on the page.

Now, for macOS.

Xcode-select dash dash install.

This installs Apple's Command Line Tools. On macOS, gcc runs Apple's clang, which accepts the same commands.

Now, for Windows.

Install a Linux distribution under Windows Subsystem for Linux (WSL), then follow the Debian or Ubuntu instructions inside it.

Check the installed version with gcc dash dash version.

## The Program.

The whole program is six lines:

Note one. Includes the standard input or output header, which declares printf. The include line is handled by the preprocessor, which pastes the header's declarations in before compilation proper begins.

Note two. main is where execution starts. int is its return type, the exit status handed back to the operating system; void says it takes no arguments.

Note three. printf writes the string to standard output. n is a newline: without it, the shell prompt appears on the same line as the text.

Note four. Returns exit status 0, the convention for success. Since C99, reaching the closing brace of main without a return also returns 0, but writing it out keeps the intent visible.

Note five. Ends the body of main.

## Compiling and Running.

The compiler turns hello dot c into an executable file, which then runs like any other program:

Compiles hello dot c into an executable named hello:

Dot slash hello. Runs the program. The dot slash is needed because the current directory isn't on the shell's PATH.

The program prints one line:

The page shows it.

## The Exit Status.

The value main returns doesn't print anywhere, but the shell keeps it. Right after a command, dollar question mark holds its exit status:

Dot slash hello. Echo dollar question mark.

Shell scripts, make and CI systems all decide whether a step succeeded from this number: 0 means success, anything from 1 to 255 means some kind of failure. Conditionals in the Linux section shows how a Bash if branches on it.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

include stdio dot h: Declares printf and the rest of standard I O; required before use.

int main void: Where execution starts; its return value is the exit status.

return 0: Success; reaching the end of main also returns 0 (since C99).

gcc -std equals c23 dash Wall -Wextra -pedantic: Compile against the current standard, with strict warnings.

dash O hello: Name the executable (default a dot out).

echo dollar question mark: Show the exit status of the last command.
