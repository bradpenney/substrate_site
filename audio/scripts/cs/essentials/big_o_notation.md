---
title: "Big-O Notation: Why Your Code Is Slow"
---

Substrate. Computer Science, Foundations. Big-O Notation: Why Your Code Is Slow.

[pause 1]

In code review, this is O of n squared is one of the most common objections a pull request (PR) gets. The fix that follows is usually a set or a dictionary, and the new version is faster, but the why, and the ability to predict where the next slowdown will come from, often stays fuzzy.

This is the theory you were missing.

Big-O notation is the language engineers use to discuss performance, predict scaling issues, and make informed decisions about trade-offs. Once it clicks, it shows up everywhere: in code reviews, in architecture discussions, and in every dot sort call. This page builds it from the ground up: what it measures, the simplification rules, the six complexity classes you'll meet in real code, and where it matters in production.

Learning Objectives.

By the end of this article, you'll be able to:

Read and write Big-O notation to express the time and space cost of code. Identify O of 1, O of n, O of n squared, O of n log n, and O of 2 to the n by inspecting code structure. Apply the two simplification rules (drop constants, drop lower-order terms) to derive Big-O. Predict how an algorithm's performance will change as data grows to production scale.

Make informed trade-offs between time complexity and space complexity.

## Where You Might Have Seen This.

Big-O thinking is already part of everyday engineering, even without the vocabulary:

Database queries: That query that's fine with 1,000 rows but times out with 1 million? That's an O of n full table scan where n grew to a painful size. Adding an index changed it to O of log n, which is why database administrators (DBAs) keep asking about missing indexes. Code review feedback: When a reviewer says this nested loop will be slow at scale, they're telling you you've written O of n squared code. They've seen where this ends up in production.

Production incidents: Response times spiked when we hit 100k users means an algorithm that was acceptable at n equals 1,000 became intolerable at n equals 100,000. The code didn't change; the input size did. Interview questions: What's the time complexity of your solution? is the interviewer asking you to think in Big-O. O of n or O of n log n is the vocabulary they're looking for.

Every time someone talks about code not scaling, they're describing a Big-O problem.

## What Big-O Actually Measures.

Big-O notation describes how an algorithm's resource usage grows as input size grows. That word, grows, is doing all the work here.

Big-O doesn't tell you how fast your code is in absolute terms. It tells you how performance changes as your data gets bigger. The key question to ask is: If I double my input, what happens to the time?

O of 1: Double the input to same time. O of n: Double the input to double the time. O of n squared: Double the input to four times the time. O of log n: Double the input to one extra step.

That framing cuts through a lot of confusion. A function that takes 10 milliseconds with 1,000 items and 1,000 milliseconds with 10,000 items is obviously not O of n. The input grew 10 times, but the time grew 100 times. That's O of n squared behavior, and the chart below will show you why.

## The Simplification Rules.

When you analyze real code, you'll end up with expressions like O of 2 n plus 5 or O of n squared plus n. Big-O simplifies these with two rules:

Drop constants. O of 2 n becomes O of n. O of 500 is still O of 1. Why? Because constants don't change the shape of growth. Whether your algorithm does 2 operations per element or 200, doubling the input still doubles the time. The constant shifts the curve up; it doesn't change how it grows. At production scale, the shape is what kills you.

Drop lower-order terms. O of n squared plus n becomes O of n squared. At large n, the n squared term so completely dominates the n term that n is noise. When n equals 1,000: n squared equals 1,000,000 and n equals 1,000. The n term is 0.1 percent of the total, which is noise.

This is why Big-O feels intentionally imprecise at first. It captures growth behavior, not exact performance. And growth rate is what determines whether your code survives production.

## The Numbers That Matter.

In the figure: A chart of operations against input size from 1 to 100. The constant and logarithmic curves lie along the bottom, the linear curve reaches 100, n log n reaches 664, and the quadratic and exponential curves leave the top of the chart at about 32 and 10 items.

Approximate operation counts make the gap between classes concrete:

The page has a table here, comparing big-O, n equals 10, n equals 100, n equals 1,000, and n equals 1,000,000.

That O of n squared algorithm that runs in 1 second with 1,000 items? With 1 million items, it takes 11.5 days. The code didn't change. The data did.

## Analyzing Your Code.

The six classes below cover almost everything you'll meet in real code. Each tab gives the intuition, the tell in the code, and the same examples in six languages.

O of 1, Constant Time.

An O of 1 operation takes the same amount of time regardless of input size. Ten items or ten million: same cost.

The mental model: the size of the collection is irrelevant. When you do users open bracket alice close bracket, Python doesn't scan through all the users looking for Alice. It runs Alice's key through a hash function that produces a number, uses that number to jump directly to the right memory location, and returns the value. One operation, regardless of how many users exist.

Array indexing works the same way. items 42 is arithmetic, not a search. The runtime calculates base address plus 42 times element size and jumps straight there. Whether the array has 100 elements or 100 million, the calculation is identical.

This is why hash tables (Python dict, JavaScript Map, Go map) are such a foundational tool. They give you O of 1 lookups on average at any size; the worst case, when many keys collide in one bucket, degrades toward O of n, which is why language runtimes randomize their hash functions.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Array index access is O of 1: the address is calculated directly.

Note two. Dictionary lookup is O of 1 on average.

Note three. Same cost whether config has 5 keys or 500.

Where you see O of 1: Hash table lookups (dicts, maps, sets), array indexing by position, stack push or pop, queue enqueue or dequeue, checking len on most collections. If you're not iterating, you're likely O of 1.

O of n, Linear Time.

An O of n operation touches each element once. Double the input, double the time.

O of n is often the best you can do. To find the maximum value in an unsorted list, you must look at every element; no shortcut exists. An O of n solution to that problem is optimal, not slow.

The tell in your code is a single loop that runs from start to end of your input. One pass equals O of n. The contents of the loop don't change this, as long as those contents are themselves O of 1. Comparisons, arithmetic, hash lookups, and assignments inside the loop are all O of 1. The loop is the O of n part.

Every time you call dot map, dot filter, dot for Each, reduce, or write a for loop over a list, you're doing O of n work. That's completely normal and expected.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. One pass through all items; there's no way around it for unsorted data (and an empty list raises Index Error on items 0).

Note two. Worst case: the target is last or not present, so every element is checked.

Note three. Every element contributes to the sum, so none can be skipped.

Where you see O of n: Linear search, iterating through arrays or lists, map, filter, reduce, counting occurrences, finding min or max in unsorted data. Essentially anything with a single for loop over your input.

O of n², Quadratic Time.

O of n squared typically means a loop inside a loop, and both loops iterate over your input. The intuition to burn into your memory: for every item in your collection, you look at every other item. With 1,000 items, that's roughly 1,000,000 operations. With 10,000 items, it's 100,000,000.

This is almost always what code reviewers are flagging. O of n squared functions are deceptively fine in development: test data has 50 items and runs in milliseconds. Promote that code to production against 500,000 records and you're looking at a timeout, a page full of alerts, and a very unpleasant post-mortem.

The tell: a for loop inside a for loop, where both loops depend on the same input size. The critical question to ask yourself: does the work inside the inner loop grow with the size of my data? If yes, you're at O of n squared or worse.

The fix is almost always the same move: trade memory for time. Replace the inner loop with an O of 1 hash table lookup. You spend O of n extra memory to build the lookup structure, and you eliminate the quadratic behavior entirely.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Outer loop: n iterations.

Note two. Inner loop: up to n iterations for each outer iteration equals n times n equals n².

Note three. Single pass through items: one loop, not two.

Note four. Set lookup is O of 1 on average, so the inner loop is gone entirely.

One subtlety: the two versions report repeats differently. Three copies of a value produce three matching pairs in the slow version and two hits in the fast one, so collect into a set if each duplicate should appear once.

The pattern to recognize: Nested loops both iterating over your input is your signal. Ask can I use a hash table to eliminate the inner loop? The answer is usually yes, and the fix is almost always the same: build a set or map in one pass, then use O of 1 lookups instead of re-scanning.

O of log n, Logarithmic Time.

Logarithmic time is remarkable, and the intuition is simpler than the notation suggests.

Imagine you're playing the guess the number game. Someone is thinking of a number between 1 and 1,000. Instead of guessing randomly, you ask: Higher or lower than 500? They say higher. You ask: Higher or lower than 750? And so on. Every question cuts the remaining possibilities in half.

How many questions do you need to find any number between 1 and 1,000? About 10. Between 1 and 1,000,000? About 20. Between 1 and 1,000,000,000? About 30. You added three zeros to the input size, and you only needed 10 more questions.

That's O of log n. Every step cuts the problem in half, which means the number of steps grows incredibly slowly as the input grows. Doubling your input adds exactly one step. Adding a zero to your input adds about three steps.

This is how binary search works, and it's why database indexes are fast. A B-tree index on your users dot email column lets the database play that same halving game. Instead of checking every row (O of n), it finds any email in about 20 to 30 comparisons even with millions of rows (O of log n).

The catch: you need sorted data or a tree structure. You can't discard half the remaining elements if you don't know which half contains your target. Binary search only works on sorted arrays. B-tree indexes work because the database maintains the tree structure itself, sorted, on your behalf.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Check the middle element: is this the target?

Note two. Target is larger: discard the entire left half.

Note three. Target is smaller: discard the entire right half.

Where you see O of log n: Binary search, balanced tree operations (insert, lookup, delete), database B-tree index lookups. Any algorithm that repeatedly halves its remaining work.

O of n log n, Linearithmic Time.

O of n log n sits between linear and quadratic: slightly worse than linear, and dramatically better than O of n squared. In practice, this is the complexity class of efficient sorting algorithms, and it comes up every time you call dot sort.

Why does sorting land here? Merge sort splits the data in half repeatedly, which takes log n levels, and at every level each of the n elements is copied once as the halves are merged back in order. n work per level times log n levels is O of n log n.

O of n log n is also the theoretical lower bound for comparison-based sorting: any algorithm that learns the order only by comparing pairs of elements needs at least log base 2 of (n factorial) comparisons in the worst case, and log base 2 of (n factorial) grows as n log n. (Sorts that don't compare, like radix sort on fixed-width integers, can beat it.) The built-in sorts all sit at this bound: Python's list dot sort is Timsort (refined with the Powersort merge policy since Python 3.11), V8's Array dot prototype dot sort is Timsort too, and Java's Arrays dot sort uses Timsort for objects and a dual-pivot quicksort for primitives, falling back to heapsort when partitioning goes badly so the worst case stays O of n log n.

The practical implication: if your algorithm sorts data as a step and then does one linear pass, your total complexity is O of n log n plus O of n. Since O of n log n dominates, you're O of n log n overall. The sort controls your ceiling.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Base case: a list of 0 or 1 items is already sorted.

Note two. Split in half: this is where the log n comes from (log n levels of splitting).

Note three. Merge two sorted halves: O of n work at each level, log n levels, O of n log n total.

Where you see O of n log n: Every call to dot sort, merge sort, quicksort (average case), heapsort. Any algorithm where you sort first and query later.

O of 2 n, Exponential Time.

O of 2 to the n is the complexity class you want to avoid entirely. The table showed the numbers: at n equals 100, that's about 1.27 times 10 to the 30 operations. At a billion operations per second, that's roughly 40 trillion years, about 3,000 times the age of the universe, and faster hardware barely dents it.

The intuition: every new input doubles the work. A recursive function that calls itself twice per input, without caching results, is the archetype. fibonacci 5 calls fibonacci 4 and fibonacci 3. fibonacci 4 then calls fibonacci 3 again, and fibonacci 2. The same subproblems are solved over and over, and the call tree doubles in size at each level.

The fix is almost always memoization: cache results you've already computed. What was O of 2 to the n becomes O of n: one computation per unique subproblem. This is the foundational insight of dynamic programming.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Both recursive calls re-solve overlapping subproblems. fibonacci slow 40 makes over 300 million calls.

Note two. lru cache memoizes automatically: repeat calls return the cached result instead of recursing. (Python's default recursion limit of 1,000 still applies, so very large n needs an iterative version.)

Where you see O of 2 to the n: Naive recursive solutions without memoization, brute-force combinatorics (generating all subsets of a set), some backtracking algorithms. Any function with return f n-1 plus f n-2 and no cache is a red flag. The fix is almost always memoization or dynamic programming.

## Why This Matters for Production Code.

Two situations account for most Big-O problems in production: queries without the right index, and loops hidden inside other loops.

Database Queries.

When the users table has 100 rows, both queries are fast. At 10 million rows, the unindexed version reads every row, potentially thousands of disk I O operations. The indexed version traverses a B-tree in about 24 comparisons and returns.

That's the entire reason indexes exist: the database maintains a sorted, tree-structured copy of that column, so it can search by halving instead of scanning. You need an index on that column means this query is O of n, and it should be O of log n.

Works in Dev, Dies in Production.

A common shape: an API endpoint loads users and checks each one's roles against a list of allowed roles.

With 100 users, 5 roles each, checked against 10 allowed roles: 100 times 5 times 10 equals 5,000 operations. Instant in dev.

With 50,000 users, 20 roles each, against 500 allowed roles: 50,000 times 20 times 500 equals 500 million operations. In Python, that's tens of seconds per request, long past any gateway timeout.

The fix is one line: convert allowed roles to a set for O of 1 lookups.

Total complexity drops from O of n times r times a to O of n times r. With 50,000 users: 50,000 times 20 equals 1,000,000 operations. Completely manageable.

Time and space complexity are linked: eliminating O of n squared loops usually means spending O of n extra memory on a hash table or set. Most of the time this is the right trade. In memory-constrained environments (embedded systems, serverless with tight limits), you may need the slower algorithm instead. Big-O gives you the vocabulary to make that call deliberately, rather than discover it during an incident.

## Key Takeaways.

The page has a table here, comparing concept and what to Remember.
