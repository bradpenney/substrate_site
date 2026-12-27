---
title: "Type Systems: The Contract Behind Every Variable"
---

Substrate. Computer Science, Foundations. Type Systems: The Contract Behind Every Variable.

[pause 1]

the expression on the page shows up in Python constantly. TypeScript refuses to compile because a string showed up where a number was expected. Go code won't build because the wrong type got passed to a function. Type hints get added to a Python codebase, and a teammate asks why bother?

The why bother answer is CS theory. Types are formal contracts that define what values exist and what operations are valid on those values, which makes them far more than documentation or editor niceties. Every type error is the language enforcing one of these contracts. This page defines what a type is, reads the notation computer scientists use for function types, builds composite types from simple ones, and then separates the two axes languages are judged on: when types are checked, and how strictly.

Learning Objectives.

By the end of this article, you'll be able to:

Explain what a type system is and what formal guarantees it provides. Read standard type notation: product types, sum types, and function types. Distinguish static versus dynamic and strong versus weak type systems, and why both axes matter. Connect Type Error, mypy errors, and TypeScript complaints to formal type theory.

Explain why type systems exist beyond documentation and editor autocompletion.

## Where You Might Have Seen This.

Type systems permeate every production codebase:

Python type hints: the expression on the page is a formal type contract; mypy and pyright enforce it statically. TypeScript: a type system layered on top of JavaScript, built so that type errors in large JavaScript codebases surface before the code runs. Go: compiled, strictly typed, no implicit conversions between variables of different types; the compiler rejects type mismatches before any code runs.

Rust: ownership and borrow rules are built into the type system, so most memory-safety rules are checked at compile time (array bounds are still checked at runtime). Java generics: List User and Map String Integer parameterize types to prevent mixing incompatible values. Database schemas: every column has a type, enforced on every insert and update.

Function signatures: every API documents its types, implicitly or explicitly, and callers form contracts around those signatures.

## Why This Matters for Production Code.

Types pay off in four places: catching errors earlier, making contracts machine-readable, refactoring safely, and designing data models.

Catching Errors Earlier.

The earlier in the development cycle you catch a type error, the cheaper it is to fix. A typo that passes a user id int to a function expecting a username str can silently produce wrong results in production, or crash loudly on specific inputs.

Static type checking (TypeScript, Go, Rust, Java, mypy for Python) catches these errors at compile time or in your editor, before a single line of code runs. Runtime type checking (Python without type hints, JavaScript) catches them only when the bad code path executes.

This is why teams add TypeScript to large JavaScript codebases despite the overhead: as a codebase grows, runtime type errors compound faster than manual testing can catch them.

API Contracts and Interfaces.

Every function signature is a type contract. When you write:

You're declaring: give me a whole number and a string; I'll return true or false. Any caller that violates this contract (passing a string for user id, or expecting a dict back) has a bug.

Type systems make these contracts machine-readable. Tools can verify them, IDEs can enforce them, and future engineers can understand them without reading the implementation.

Refactoring Safely.

Strong type systems are what make large-scale refactoring possible. When you rename a field, change a return type, or extract a new parameter, a type-aware toolchain can find every call site that needs to change.

In dynamically typed languages without annotations, that same refactor requires manual search-and-review of the entire codebase, and some breaks still surface only when tests run.

That safety net for changes is a large part of why big teams adopt Go, Rust, and TypeScript, and why Python codebases add type hints as they grow.

Composite Types and Design.

Type theory shows that complex types are built from simple ones. A User struct is a product type: it combines a name, an email, and an ID together. The result of an HTTP call modeled as success with a body, or failure with an error is a sum type: one or the other, never both. A function that runs a query is a function type: it maps a query (input) to a result set (output).

Once you see types as structures (products, sums, functions), you can design cleaner data models. Rust's enum (sum types), TypeScript's discriminated unions, and Haskell's algebraic data types all express this directly.

## What a Type Actually Is.

In CS theory, a datatype is precisely defined: it is a set of possible values together with the operations that can be applied to those values.

That's the whole definition. A type is a set of values. The Boolean type is the set true false. The Integer type is the set the expression on the page. A String is the set of all finite sequences of characters.

Why sets matter: If a type is a set, then a value belongs to a type, and the type system can check whether operations that require a certain type of value are receiving one. The type of a value determines what can be done with it.

## Primitive Types.

Most languages share the same small set of primitive (atomic) types:

Boolean: Values, true, false; Example Operations, and, or, not, conditionals.

Integer: Values, the expression on the page; Example Operations, plus, dash, star, slash, percent, comparisons.

Float: Values, real number approximations; Example Operations, same as Integer, but imprecise.

String: Values, sequences of characters; Example Operations, concatenation, slicing, search.

Null or None: Values, a single no value value; Example Operations, usually just comparison.

Even Null is a type in many languages: the type with exactly one value (Python calls it None Type). Understanding this prevents a class of bugs: None has a type, and treating it as an Integer (because you expected a number from a function) is a type error.

## Function Types and Type Notation.

CS theory has a compact notation for function types that most programming books skip but that's easy to read once seen. A function (or procedure) has a type that describes its inputs and output:

the formula on the page.

The times symbol separates input types. The to arrow separates inputs from output.

Five examples, from simple to higher-order:

abs n: Type Notation, Integer to Integer; Plain English, Takes one integer, returns one integer.

max open paren eh comma B close paren: Type Notation, Integer times Integer to Integer; Plain English, Takes two integers, returns one integer.

is even n: Type Notation, Integer to Boolean; Plain English, Takes an integer, returns a boolean.

greet name: Type Notation, String to String; Plain English, Takes a string, returns a string.

filter f lst: Type Notation, the expression on the page; Plain English, Takes a predicate and a list, returns a filtered list.

You write informal versions of this every time you write a function signature. CS theory formalizes it with precise notation.

A tip: Why the times symbol?

The times between input types comes from set theory. If a function takes two Boolean inputs, its input space is the Cartesian product Boolean times Boolean, which has 2 times 2 equals 4 possible input combinations. The notation makes the size of the input space explicit. For Integer times Integer, that's an infinite number of input pairs, but the type still constrains which values are acceptable.

In the figure: Boolean drawn as a set of two values and Integer as a set with no end. Not true is allowed, while not of the text abc isn't, because abc isn't in the set. Below, Boolean times Boolean has four values, and Boolean or Null has three.

## Composite Types: Building Complex from Simple.

Starting from primitive types, languages build composite types:

Product types combine multiple values that must all be present. A struct, tuple, or record is a product type:

A Point is always a pair of two integers. You can't have a Point with only one coordinate, or with a string coordinate.

Sum types (also called union types or variant types) represent a value that can be one of several alternatives. A classic example: an HTTP response is either a success with data, or an error with a message, never both at once. Rust's enum, TypeScript's discriminated unions, and Haskell's Either are all sum types. The number of values adds, which is where the name comes from: Boolean pipe Null has 2 plus 1 equals 3 possible values, where the product Boolean times Boolean has 2 times 2 equals 4.

Function types describe functions themselves as values, which is what makes higher-order functions possible. The type of filter is the expression on the page: a function-taking-a-function.

## Reading Type Signatures.

Once you recognize the notation, type signatures become compact documentation you can read at a glance. The same four functions in six languages, each annotated with its type:

## Static versus Dynamic Typing.

A key axis in type system design is when types are checked:

Static typing: types are checked at compile time, before any code runs. The compiler rejects programs with type errors. Go, Rust, Java, C plus plus, TypeScript, and Haskell are statically typed.

Dynamic typing: types are checked at runtime, when an operation is actually attempted. Python, JavaScript (without TypeScript), and Ruby are dynamically typed. Type errors only appear when the bad code path executes.

Neither is strictly better; they involve trade-offs:

Error detection: Static Typing, At compile time; Dynamic Typing, At runtime.

Refactoring safety: Static Typing, High (compiler finds breaks); Dynamic Typing, Low (tests must cover it).

Prototype speed: Static Typing, Slower (types must be declared); Dynamic Typing, Faster (just write code).

Runtime overhead: Static Typing, Lower (most checks done before running); Dynamic Typing, Higher (type checks on every operation).

Codebase scale: Static Typing, Compiler checks every call site; Dynamic Typing, Needs more tests and discipline as it grows.

Python threads the needle with optional static typing: the language is dynamically typed, but type hints plus mypy let you add static checking incrementally.

The second axis is how strictly a language converts between types. A strongly typed language refuses implicit coercions that change meaning: in Python, 1 plus 1 raises Type Error. A weakly typed language performs them silently: in JavaScript, 1 plus 1 is the string 11. The two axes are independent. Python is dynamic and strong, JavaScript is dynamic and weak, Java is static and strong, and C is static but weak in places (it converts freely between integer types and lets pointers be cast to anything). Strong and weak are informal labels rather than formal definitions, so in interviews it's worth naming the specific coercion you mean.

## Key Takeaways.

A type is a set: Types define the set of possible values and valid operations.

Type notation: A times B to C means takes A and B, returns C.

Primitive types: Boolean, Integer, Float, String, Null: the building blocks.

Product types: Structs or tuples: all fields must be present (A times B).

Sum types: Enums or unions: exactly one variant present (A B).

Function types: Functions are values too; higher-order functions have function-type parameters.

Static versus dynamic: When errors are caught: compile time versus runtime.

Strong versus weak: Whether the language silently converts between types.
