---
title: "From Source to Executable"
---

Substrate. Computer Science, Programming in C. From Source to Executable.

[pause 1]

Two error messages meet everyone who writes C, and they look like the same complaint:

The page shows it.

They come from different programs, minutes apart in a large build, and need different fixes. gcc isn't one tool. It runs four in a row, each turning one kind of file into the next, and knowing which one is complaining is most of the answer.

This article takes a three-file program through the four stages, stopping after each to see what it made. By the end, both messages explain themselves.

What You'll Learn.

By the end of this article, you'll be able to:

Name the four stages and what each one produces. Stop gcc after any of them and read the result. Tell a compiler error from a linker error, and fix each. Explain what a header is for, and what it doesn't do.

In the figure: main dot c and greet dot c each go separately through the preprocessor, the compiler and the assembler, becoming main dot o and greet dot o. The linker then joins both object files and the C library into one executable, app. An implicit declaration error comes from the compiler, while looking at one file. An undefined reference error comes from the linker, while joining them.

## The Program.

It's hello world, split across files the way real programs are:

The code is on the page.

One command builds it, and hides everything this article is about:

The code is on the page.

## Stage 1: The Preprocessor.

The preprocessor handles every line that starts with hash. It works on text and knows nothing about C. dash capital E stops after it and prints the result:

The command is on the page.

The include line has been replaced by the contents of greet dot h, and NAME by its text. That's all either of them does. Run the same thing on greet dot c and several hundred lines come out, nearly all of them from stdio dot h.

It also shows what a header is: a file of declarations to paste in. greet dot h says that a function named greet exists and what it takes. It doesn't contain the function.

## Stage 2: The Compiler.

The compiler proper takes that expanded text and turns it into assembly language, a readable form of the processor's own instructions. dash capital S stops here and writes main dot s:

The command is on the page.

You don't need to read assembly to get something from it. call greet is there, and nothing in this file says where greet is. The compiler took the declaration's word for it.

This is the only stage that understands C, so type errors, syntax errors and nearly every warning come from here. So does the first message from the introduction. Delete include greet dot h from main dot c, and the compiler meets a call to something nobody declared:

The page shows it.

The fix is to include the right header. Whether greet exists anywhere doesn't come into it yet.

## Stage 3: The Assembler.

The assembler translates the instructions into machine code and writes an object file. dash C stops here, and it's the flag you'll meet in real builds:

The code is on the page.

Each source file becomes its own object file, without any knowledge of the others. That's what makes large builds bearable: change one file, and only that one has to be compiled again. Tools such as make exist to work out which.

An object file is machine code with gaps. nm lists what it provides and what it's missing:

Nm main dot o. Nm greet dot o.

T marks something defined in this file, and U something undefined that it needs. main dot o needs a greet; greet dot o has one, and needs a printf. The pieces fit, but they haven't been joined yet.

## Stage 4: The Linker.

The linker does that. It takes all the object files and libraries, matches every U with a T, and writes the executable:

Gcc dash O app main dot o greet dot o.

Leave out greet dot o, and one U has no partner:

The page shows it.

That's the second message, and it tells you who's speaking: ld is the linker. The declaration was fine, the code compiled, and the function's body isn't in anything the linker was given. Including another header won't help. The fix is to add the missing file or library.

Libraries are the case that catches people. The maths functions live in a separate library, so a program that includes math dot h correctly can still fail:

The page shows it.

The opposite mistake has its own message. If two object files both define greet, the linker won't choose between them:

The page shows it.

The usual cause is a function's body placed in a header, and so pasted into every file that includes it. Headers declare; source files define.

printf needed no flag because gcc links the C library by itself. By default it's linked dynamically: the executable records that it needs libc dot so dot 6, and the system loads that when the program starts. ldd app lists what a program expects to find, which is also why a program built on one system can fail to start on another.

## Which Stage Is Complaining?

Look at the wording before the code:

No such file or directory, on an include line: stage, Preprocessor; what to do, Correct the name, or add the directory with dash capital I.

error expected, implicit declaration, any -W, warning: stage, Compiler; what to do, Fix the source, or include the right header.

undefined reference, multiple definition, ld returned 1: stage, Linker; what to do, Add, or remove, an object file or library.

error while loading shared libraries: stage, None: the program is starting; what to do, Install the library on this machine.

## Key Takeaways.

The page has a table here of four stages. For each one, it gives the turns, the into, and the stop there with.
