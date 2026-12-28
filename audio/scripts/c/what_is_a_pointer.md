---
title: "What Is a Pointer?"
---

Substrate. Computer Science, Programming in C. What Is a Pointer?

[pause 1]

A function in C can't change a variable that belongs to its caller. It's given a copy, works on the copy, and the copy disappears when it returns. Yet scanf manages to fill in a variable you hand it, and every scanf example has a mysterious ampersand in front of the name.

The ampersand hands over the value's location instead of the value itself, and with a location a function can reach the original. A pointer is a variable that holds such a location. This article prints some real ones, uses one to change a variable from somewhere else, and then looks at the ways a location can be wrong.

What You'll Learn.

By the end of this article, you'll be able to:

Read a declaration such as int star p and say what's stored where. Use ampersand to get an address and star to follow one. Write a function that changes its caller's variable. Recognize the crash and the compiler warnings that a bad pointer causes.

## Every Variable Has an Address.

Memory is a long row of bytes, and each byte has a number, its address. A variable occupies some of those bytes. An int on today's desktops and servers takes four, and its address is the number of the first one.

A pointer is an ordinary variable whose value happens to be one of those numbers:

In the figure: Two boxes in memory. The first is the variable port, at address 0x7ffebc963d54, holding 8080. The second is the variable p, somewhere else in memory, holding the value 0x7ffebc963d54. An arrow runs from p to port. Below: ampersand port gives the address; star p follows it to 8080.

This program prints both:

Note one. int star p declares p as a pointer to an int. port is the address of port, so p now holds that address.

Note two. p prints an address, and expects a void star, which is why the pointers are converted first.

Note three. star p follows the address and reads the int that's there. This is called dereferencing.

Note four. The same thing on the left of equals writes there instead.

Look at the last line. Nothing in the program assigned to port by name after the first line, and it changed anyway, because p led to it.

A tip: Two Jobs for One Star.

star means different things in a declaration and in an expression. In int star p it's part of the type: p is a pointer to int. In star p equals 9090 it's an instruction: go to where p points. Reading the declaration as star p is an int makes both fit.

## Letting a Function Change Your Variable.

That explains the ampersand in scanf. C passes every argument by value, so a function always gets a copy. Here are two functions trying to do the same job:

Note one. Adds one to this function's own copy, which is discarded on the next line.

Note two. Follows the address and adds one to whatever is there: the caller's variable.

Note three. The ampersand is visible at the call, so a reader can see which calls might change attempts.

The pointer is copied too, as every argument is. A copy of an address still leads to the same place, and that's enough. scanf open paren percent D comma ampersand N close paren works the same way: it needs to know where to put what it read.

The same trick serves a second purpose. Copying four bytes costs nothing, but copying a structure of several kilobytes on every call does, and a pointer to it is eight bytes on a 64-bit machine whatever the size. When a function only reads what it's pointed at, say so with const, as in void print config const struct config star c, and the compiler rejects any attempt to write through it.

## Arrays Are Rows of Addresses.

An array's elements sit side by side in memory, so knowing where the first one is means knowing where all of them are. In most expressions, C turns an array's name into exactly that, a pointer to its first element:

Note one. No ampersand needed: ports becomes a pointer to ports 0.

Note two. p plus i moves on by i elements, not i bytes.

The addresses go up by four, the size of an int, although the code only added one. That's why a pointer has a type: int star tells the compiler how far apart the elements are. And ports i is defined as star open paren ports plus I close paren, so the square brackets have been doing this all along.

One thing gets lost on the way. A pointer doesn't know how many elements follow it. A function that receives an array receives only a pointer, so the length has to be passed beside it, and nothing stops a loop that runs too far.

## When the Address Is Wrong.

C follows whatever address it's given. There are three common ways to give it a bad one, and compiling with warnings on catches some of them before the program ever runs.

A null pointer points at nothing, on purpose. It's how C says there isn't one, and following it is a crash:

nullptr arrived in C23. Older code uses NULL, which does the same job here.

A segmentation fault is the operating system stopping a program that touched memory it doesn't own. The exit status is 139, which is 128 plus the signal's number, 11. If a function can return a null pointer, check before following it.

A value where an address belongs is what happens when the ampersand is forgotten. The number itself gets treated as a location, and GCC points it out:

The page shows it.

An address that used to be right is the subtle one. This function returns the location of a variable that stops existing as the function returns:

The code is on the page.

It's called a dangling pointer. A null pointer fails loudly and at once; a dangling one may crash, or may appear to work for months. Why the variable stops existing, and where to put a value that has to outlive its function, is the subject of The Stack and the Heap.

## Key Takeaways.

Here are six writtens and, for each one, the meaning.

int star p: p holds the address of an int.

x: The address of x.

star p: The value at the address in p, to read or to write.

p plus 1: The next element, however many bytes that is.

nullptr: A pointer to nothing; following it is a crash.

const int star p: The value can be read through p, not changed.
