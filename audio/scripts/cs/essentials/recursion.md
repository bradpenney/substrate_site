---
title: "Recursion: Solving Problems by Dividing Them"
---

Substrate. Computer Science, Recursion and Data Structures. Recursion: Solving Problems by Dividing Them.

[pause 1]

A function raises a Recursion Error or a stack overflow, and the stack trace shows the same function name repeated hundreds of times. Recursive functions for tree traversal or directory walking read cleanly, right up until someone asks why recursion instead of a loop, and the answer doesn't come easily.

The why is divide-and-conquer. Recursion is the natural computational strategy for problems with self-similar structure, not a syntax trick. Seen from the CS theory side, it becomes clear which problems suit recursion and which are just loops in disguise. This page covers the two parts every recursive procedure has, traces execution with the substitution model, works through three classic algorithms, and ends at the call stack, where recursion's limits come from.

Learning Objectives.

By the end of this article, you'll be able to:

Identify the base case and recursive step in any recursive function. Trace recursive execution using the substitution model. Apply the divide-and-conquer pattern to self-similar problems. Recognize which problems call for recursion and which are iteration in disguise. Reason about call stack depth and explain what causes a stack overflow.

## Where You Might Have Seen This.

Recursive structure appears in the code you work with every day:

Stack traces: the same function repeated in a stack trace is recursion consuming the call stack; the number of repeats is the recursion depth. File system traversal: find, os dot walk, and filepath dot Walk Dir descend into subdirectories of unknown depth, either by recursing or by managing an explicit stack (Python 3.12's os dot walk switched to an explicit stack).

JSON or XML parsing: nested objects inside arrays inside objects; recursive descent parsers handle arbitrary nesting naturally. Dependency resolution: npm, pip, and cargo resolve packages by expanding dependencies of dependencies. DOM (Document Object Model) traversal: query Selector All walks a recursive tree structure; every React component renders child components.

Database queries: recursive common table expressions (CTEs, WITH RECURSIVE) express hierarchical queries the same way recursive procedures express hierarchical computation.

## Why This Matters for Production Code.

Recursion shows up in four production decisions: choosing it over a loop, surviving deep inputs, arguing correctness, and querying hierarchical data.

When to Choose Recursion Over Loops.

The rule of thumb: use recursion when the data structure or problem is recursive.

If you're processing a list of known size, a loop is fine. If you're processing a tree, a nested structure, or something of unknown depth, recursion is the natural fit because the code structure mirrors the data structure.

Iterative tree traversal with an explicit stack (simulating what the call stack does in recursion) is more code and harder to read, because it manually reimplements what recursion gives for free. It's still the right call when the input can be deeper than the call stack allows, as the next tab explains.

Stack Overflow and Tail Recursion.

Every recursive call adds a frame to the call stack, which consumes memory. Deep recursion (thousands of levels) can exhaust the stack and crash with Recursion Error (Python), Stack Overflow Error (Java Virtual Machine), or a segmentation fault (C or C plus plus).

Tail recursion is a specific recursive form where the recursive call is the last thing the function does, with no pending work waiting for the result. Scheme guarantees that such calls run in constant stack space (tail-call optimization, TCO); Scala optimizes a function's tail calls to itself (and tailrec makes the compiler confirm it). Python and Java don't perform TCO, and Rust doesn't guarantee it.

When Python hits its recursion limit, sys dot setrecursionlimit buys headroom, but only up to the real size of the underlying C stack; past that, the interpreter crashes outright instead of raising a catchable error. For input whose depth you don't control, convert to an iterative loop with an explicit stack. Knowing why the limit exists (call stack memory) tells you which fix fits.

Reasoning About Correctness.

The substitution model makes recursive correctness arguments remarkably clean. To prove a recursive function is correct, you only need to show two things:

Base case is correct: the trivial case produces the right answer directly. Recursive case is correct: if the recursive call would produce the right answer for its input, does the current call produce the right answer for its input?

This is mathematical induction. If both conditions hold, and every call moves toward the base case, the function is correct for all inputs. That's why recursive algorithms are proved correct by induction: it's the natural tool for this structure.

Recursive SQL and Data Processing.

Recursive CTEs (WITH RECURSIVE) solve hierarchical queries (org charts, category trees, bills of materials) whose depth isn't known in advance, which a fixed number of joins can't express. They follow the same pattern: a base case (the root rows) and a recursive case (rows connected to the previous level).

The base case runs once; the recursive case runs until no new rows are found. Same structure as a recursive procedure.

## The Core Idea: Divide and Conquer.

Recursion is the primary technique for divide-and-conquer problem solving: take a problem you don't know how to solve directly, break it into simpler subproblems, solve those, and combine the results.

For recursive problems, the subproblem is the same problem on a smaller input. This is what distinguishes recursion from other divide-and-conquer strategies: the recursive call solves an identical version of the problem, just with less input.

Every recursive procedure has exactly two parts:

Base case: a direct answer for the trivial input (no recursion needed). Recursive case: the answer defined in terms of the same function on smaller input.

If there's no base case, the function recurses forever. If the recursive case doesn't make the input smaller, it recurses forever. Both are bugs.

## Tracing Recursive Execution: The Substitution Model.

When a recursive call happens, the current function call suspends and waits for the inner call to complete. The call stack tracks all suspended calls. When the base case fires, results flow back up through each waiting call.

## Example: Factorial.

The factorial of n (n factorial) is the product of all integers from 1 to n. It's defined recursively:

the formula on the page.

Tracing factorial 4:

The recursion descends to the base case, then unwinds, combining results at each level. The call stack holds 5 frames at peak depth (for factorial 4).

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Base case: 0! equals 1 by definition.

Note two. Recursive case: n! equals n times (n-1)!

## Example: Finding the Maximum.

Factorial has one base case and one recursive path. Problems with lists often demonstrate the pattern more clearly, because the list itself is a recursive structure (see Lists as Recursive Data Structures).

To find the maximum of a list:

Base case: a list of one element; that element is the maximum. Recursive case: the maximum is whichever is larger between the first element and the maximum of the rest.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Base case: single element is the maximum.

Note two. Recursively find maximum of everything after the first element.

Note three. Return the larger of the first element and the recursive result.

Two costs hide in this version. In Python and JavaScript, lst open bracket 1 colon close bracket and lst dot slice 1 copy the rest of the list on every call, so the total work is O of n squared, not O of n; Go and Rust slices are views into the same array, and the Java and C plus plus versions pass an index, so they stay O of n. And none of them handle an empty list: the Python version never reaches its base case and recurses until Recursion Error, and the Go version panics. Check if not lst first and raise a clear error, the way the built-in max open paren open bracket close bracket close paren raises Value Error.

## Classic Recursive Algorithms.

Euclid's algorithm is the classic that shows how fast a well-chosen recursive step can shrink a problem.

## Euclid's GCD.

The greatest common divisor (GCD) of two numbers is the largest number that divides both. Euclid's algorithm, over 2,000 years old, is recursive:

the formula on the page.

The key insight: the GCD of eh and b equals the GCD of b and a mod b. The recursive case shrinks the numbers rapidly, not just by 1 each step: the number of steps grows only with the number of digits, O(log (a, b)), which is why it's still the standard algorithm.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Base case: GCD(a, 0) equals a, because a divides itself and 0.

Note two. Recursive case: GCD(a, b) equals GCD(b, a mod b).

Notice that GCD is tail-recursive: the recursive call gcd open paren B comma eh percent B close paren is the very last thing the function does. There's no pending multiplication or addition waiting for the result. Scheme is guaranteed to run this in O of 1 stack space, and Scala does the same for a function calling itself; in Python, Java, and C plus plus it still uses one frame per step (which, for GCD, is never many).

## The Call Stack in Depth.

Each recursive call creates a new stack frame holding the function's local variables and return address. The frames pile up until the base case fires, then unwind one by one.

In the figure: The call stack during factorial(3). Frames are pushed one per call: factorial(3) waits on factorial(2), which waits on factorial(1), which waits on factorial(0), the base case, which returns 1. Then the stack unwinds: factorial(1) returns 1 times 1 equals 1, factorial(2) returns 2 times 1 equals 2, and factorial(3) returns 3 times 2 equals 6.

Stack frames consume memory proportional to their number. factorial 3 needs 4 frames; factorial 10000 needs 10,001 frames. That's why Python's default recursion limit is 1,000: deep recursion is a memory concern, not a correctness concern.

When you see a stack trace that shows factorial repeated 100 times, that's this diagram: each repetition is one stack frame, and the error occurred when the stack ran out of room.

## Key Takeaways.

Divide-and-conquer: Break the problem into smaller instances of the same problem.

Base case: The trivial input that can be answered directly, with no recursion.

Recursive case: Define the answer using the same function on smaller input.

Call stack: Each recursive call adds a frame; base case triggers the unwind.

Stack overflow: Too many frames, hit when input is too large or base case is missing.

Tail recursion: Recursive call is the last operation; enables stack-space optimization where the language provides it.

When to recurse: When the data structure or problem is self-similar (trees, nested structures).
