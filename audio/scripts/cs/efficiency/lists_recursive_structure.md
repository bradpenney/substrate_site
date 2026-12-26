---
title: "Lists as Recursive Data Structures"
---

Substrate. Computer Science, Recursion and Data Structures. Lists as Recursive Data Structures.

[pause 1]

dot map, dot filter, and dot reduce run on arrays in nearly every codebase, alongside sliced Python lists, spread JavaScript arrays, and ranged-over Go slices. Underneath them sits a question that storage details (arrays versus linked lists) don't answer: what is a list, formally?

The answer is a recursive structure, and that structure is why recursion is the natural way to process lists: a function that follows the definition handles every list. This page gives the definition, its three primitives and their names across languages, the recursive template for list operations, the fold pattern that generalizes them, and lists nested inside lists.

Learning Objectives.

By the end of this article, you'll be able to:

Define a list recursively using the cons or null formulation from CS theory. Explain head, tail, and cons as the three fundamental list primitives. Implement length, max, reverse, and flatten using the recursive list template. Recognize map, filter, and reduce as instances of the fold pattern.

Connect Scheme or Lisp list theory to Python list, JavaScript arrays, and Go slices.

## Where You Might Have Seen This.

The recursive structure of lists appears everywhere in production code:

Functional array methods: dot map, dot filter, dot reduce in JavaScript, and map, filter, functools dot reduce in Python, are the fold patterns this page derives from the recursive definition. Clojure, Haskell, Erlang: provide immutable linked lists as a core sequence type; Clojure's first and rest are car and cdr under friendlier names.

React state updates: immutable patterns like new Item, existing List are the spread-syntax equivalent of cons (with a copy, as the next section explains). Recursive JSON processing: nested arrays processed with recursive functions follow the same base-case or recursive-case structure.

Lisp-family code: in Scheme and Clojure, the program itself is written as nested lists, so the parser's output is a recursive list structure.

## Why This Matters for Production Code.

The recursive definition pays off in four practical places:

Why List Operations Have the Costs They Do.

Once the recursive structure is clear, the performance characteristics of list operations follow from it instead of needing to be memorized.

A linked list operation that touches every element (length without a stored count, sum, find) is O of n because it must traverse the recursive structure from head to tail, one step per recursive call. There's no shortcut.

An operation that only touches the front (prepend, head) is O of 1 because it only needs to create or inspect one cons cell.

Reasoning at the structural level works for unfamiliar list operations too, without looking up their complexity. Ask: does this operation need to visit every element? Then it's O of n. Does it only touch the head? Then it's O of 1.

Immutable List Patterns.

Immutable data structures in functional languages (Clojure, Haskell, Erlang) use cons-style prepending with true structural sharing: prepending creates a new head node that points to the existing list, so the new list and the old list share the same tail in memory. This makes prepend O of 1 in both time and space.

Python list and JavaScript Array are dynamic arrays, not linked cons lists. new item plus existing list in Python copies all elements into a new array, which is O of n, and so does JavaScript's spread syntax new Item, existing List. Functional-style code that builds lists by prepending and reversing follows the pattern from cons-list theory, but in Python and JavaScript, the reversal at the end is the cheaper part; it's the intermediate prepends that can add up.

Recursive Data Processing.

When data is recursively structured (nested JSON, file trees, ASTs, DOM nodes), recursive functions are the natural fit. The structure of the code mirrors the structure of the data: the base case handles the leaf values, the recursive case processes each nested level.

List recursion generalizes to trees and other recursive structures: the pattern (the expression on the page) is the same, with one recursive call per child instead of one per tail.

The fold or reduce Family.

The list-accumulate pattern from CS theory is the general form of every reduce, fold, aggregate, and inject in modern languages. SQL's SUM, COUNT, MAX are all specializations of fold. Understanding the recursive structure makes the family of operations clear:

fold-left: accumulate from left to right. fold-right: accumulate from right to left (the natural recursive form). map: a fold that produces a new list. filter: a fold that selectively includes elements. reduce: a fold that produces a single value.

They're all the same recursive pattern with different accumulator functions.

## The Recursive Definition of a List.

Here is the formal CS definition of a list:

A List is either:

null (the empty list), or. A pair consisting of a value followed by a List.

A list is defined in terms of itself: a recursive definition. Reading it symbolically:

This mirrors the grammar rules in How Parsers Work, written in Backus, Naur Form: a recursive rule, plus a base case that stops the recursion.

From this definition, every list is built the same way:

## The Three List Primitives.

Every list-based language provides three fundamental operations, named after their Lisp origins:

cons: Type, Value times List to List; What it does, Creates a new list by prepending a value to an existing list.

car (head or first): Type, List to Value; What it does, Returns the first element of a non-empty list.

cdr (tail or rest): Type, List to List; What it does, Returns the list with its first element removed.

The names car and cdr are artifacts of the IBM 704, the machine the first Lisp ran on in the late 1950s: contents of the address part of register and contents of the decrement part of register, two fields of a 36-bit memory word. Modern languages use friendlier names: head or tail in Haskell and Erlang, first or rest in Clojure, and 0/open bracket 1 colon close bracket in Python slicing.

In the figure: The list (1, 2, 3) as three linked pairs. Each pair holds a value on the left and a pointer to the rest of the list on the right: cons(1, and so on,) points to cons(2, and so on,), which points to cons(3, and so on,), whose rest is null. The first value is called car, head or first; the rest is called cdr, tail or rest, and it is itself a list. So (1, 2, 3) equals cons(1, cons(2, cons(3, null))).

The highlighted node is the head (car). The rest is the tail (cdr). car of the whole list is 1. cdr of the whole list is 2 3. car of cdr list is 2. And so on.

## Modern Language Equivalents.

Each language spells the three primitives differently, but every one of them has head, tail, and prepend:

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. lst 0 is the car (head) of the list.

Note two. lst open bracket 1 colon close bracket is the cdr (tail): a new list without the first element, built by copying, so it costs O of n.

Note three. open bracket 0 close bracket plus lst is the cons operation: prepend a value to create a new list (also a copy).

Note four. The null check: is this the empty list?

## Recursive List Operations.

With the recursive definition in hand, recursive procedures are the natural fit. The template is always the same:

The template follows from the definition: if a list is either null or (cons head tail), a function on lists has to handle exactly those two cases, and a function that handles both, recursing on the tail, works for every list.

## Length.

The simplest case counts the elements:

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Empty list is the base case; length is 0.

Note two. Length of non-empty list equals 1 (for the head) plus length of tail.

These versions show the shape of list recursion, not production code. Where the tail is a copy (lst open bracket 1 colon close bracket in Python, slice 1 in JavaScript, a new std vector in C plus plus), each call copies the rest of the list, so the whole function is O of n squared: in Python, doubling the list from 2,000 to 4,000 elements roughly tripled the time. Go slices, Rust slices, and Java's sub List are views, so those versions stay O of n. And every version uses one stack frame per element, so a long list overflows the stack (Recursion covers why); on a real linked list, a loop over the cells does the same job in constant space.

## The General Accumulator Pattern.

Most recursive list operations share the same structure: apply a combining function to the head and the result of processing the tail. This pattern is called fold (or reduce):

From this single pattern, all the standard list operations are just specializations:

sum lst: Combining function f, the expression on the page; Base value, 0.

product lst: Combining function f, the expression on the page; Base value, 1.

length lst: Combining function f, the expression on the page; Base value, 0.

max lst: Combining function f, the expression on the page.

any predicate lst: Combining function f, the expression on the page; Base value, false.

all predicate lst: Combining function f, the expression on the page; Base value, true.

map and filter are folds that produce a new list instead of a single value: all of them derive from the same recursive structure.

## Lists of Lists.

Since the elements of a list can be any value, they can be other lists, and that is where recursive processing earns its keep.

A nested list like the expression on the page has:

Outer list: a list of 3 elements. Each element: itself a list of 3 numbers.

Processing it requires two levels of recursion: one for the outer structure, one for each inner list.

In the figure: The list ((1, 2, 3), (4, 5, 6), (7, 8, 9)) as pairs. The outer list is a spine of three pairs ending in null; each pair's first value points down to a whole inner list of three pairs: 1, 2, 3; then 4, 5, 6; then 7, 8, 9. Processing it takes two levels of recursion: the outer recursion makes one call per inner list, and the inner recursion makes one call per number.

## Flattening.

A common operation takes a nested list, to any depth, and produces a single flat list.

Python.

Note one. Base case: empty outer list to empty result.

Note two. Recursively flatten the tail of the outer list.

Note three. If the head is itself a list, recursively flatten it.

Note four. If the head is a scalar value, include it directly.

JavaScript.

Note one. Empty array: nothing to flatten.

Note two. Flatten the tail first.

Note three. If head is an array, recursively flatten it.

Note four. If head is a scalar, include it directly.

Go.

Note one. Empty slice: base case.

Note two. Recurse on the tail.

Note three. Type switch: if head is a slice, flatten it.

Note four. If head is an int, prepend it to the result.

Rust.

Note one. Rust requires explicit recursive enum for nested lists.

Note two. Empty slice: base case.

Note three. Recurse on the tail.

Note four. If head is a nested list, flatten it recursively.

Note five. If head is a value, prepend it to the result.

Java.

Note one. Empty list: base case.

Note two. Flatten the tail.

Note three. If head is a List, recursively flatten it.

Note four. If head is a scalar, prepend it.

C plus plus.

Note one. A recursive type: each element is an int or a vector of further elements (a vector of an incomplete type is allowed since C plus plus17).

Note two. Index past the end: base case.

Note three. Recurse on the tail by index, with no copying.

Note four. If the head is a nested list, flatten it recursively.

Note five. If the head is a value, include it, then append the flattened tail.

## Key Takeaways.

Recursive definition: A list is null OR (cons value list): two cases, nothing else.

car or head: The first element of a non-empty list.

cdr or tail: The rest of the list after the first element.

cons or prepend: Create a new list by adding an element to the front.

Recursive operations: Base case equals empty list; recursive case equals process head, recurse on tail.

Fold or reduce: The universal pattern; map and filter are specializations of it.

Lists of lists: One level of recursion per level of nesting; flatten, deep-sum, deep-map follow the same template.

Linked-list costs: Prepend is O of 1, append is O of n: the structure makes this inevitable.

Python and JavaScript lists: Dynamic arrays: len is O of 1, but slicing and spreading copy, O of n.
