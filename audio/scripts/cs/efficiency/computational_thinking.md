---
title: "Computational Thinking"
---

Substrate. Computer Science, Foundations. Computational Thinking.

[pause 1]

Breaking a large feature into tickets. Recognizing that a new problem is basically the same as the caching issue solved last quarter. Writing a function that hides SMTP configuration from the rest of a codebase. Sketching a step-by-step plan before writing a single line of code. Engineering work is full of all four, usually without a name for any of them.

That's computational thinking, practiced daily, minus the formal vocabulary for it.

This is the CS theory behind systematic problem-solving.

Computational thinking is a framework of four mental skills that underpin how computer scientists approach problems. Naming them sharpens the instincts and gives a vocabulary for why some solutions are better than others. This page defines each pillar with examples, applies all four to one feature, and then covers where each one goes wrong.

Learning Objectives.

By the end of this article, you'll be able to:

Name and define the four pillars: decomposition, pattern recognition, abstraction, and algorithm design. Apply decomposition to break any engineering problem into independently solvable pieces. Recognize patterns that allow you to reuse known solutions instead of starting from scratch.

Write an algorithm precise enough for a computer to execute without ambiguity. Explain why good abstraction makes code testable, maintainable, and composable.

## Where You Might Have Seen This.

The four pillars of computational thinking map directly to things you do in production engineering:

Decomposition: breaking a feature into tickets, a service into endpoints, a bug into a reproduction case. Pattern recognition: spotting that a new problem is basically just a queue or the same N plus 1 query we had last time. Abstraction: writing a function instead of copy-pasting logic, using a library instead of reimplementing it, defining an interface instead of exposing internals.

Algorithm design: writing pseudocode before implementation, designing a data pipeline, thinking through edge cases before they become production incidents.

Formal CS gives these instincts precise definitions and names.

## The Four Pillars.

Computational thinking rests on four core skills. They work as lenses rather than ordered steps, and are often applied at the same time.

Decomposition.

Breaking a complex problem into smaller, manageable parts.

A problem too big to hold in one head becomes workable once it's split into pieces that each can be solved on their own.

Example: Building a Website.

Build a website is paralyzing. But decompose it:

Design the layout. Create the navigation. Build the home page. Build the about page. Add a contact form. Style everything with CSS. Deploy to a server.

The vague goal is now a to-do list, and each item can be estimated, assigned, and finished.

Example: Making Breakfast.

Even make breakfast decomposes:

Decide what to eat. Gather ingredients. Prepare each item (eggs, toast, coffee). Plate and serve.

Each sub-task can be further decomposed. Make coffee becomes: fill kettle, boil water, grind beans, add to French press, pour water at 200°F, wait four minutes, plunge, pour. Each step is now small enough to do without further thought.

A tip: Decomposition in Practice.

When you're stuck on a programming problem, ask yourself:

What are the inputs to this problem? What are the outputs I need? What are the steps between input and output? Can any of those steps be broken down further?

Pattern Recognition.

Identifying similarities, trends, and regularities.

Once a problem is decomposed, several pieces often look alike. That similarity is a pattern, and a pattern is a chance to solve one problem instead of several.

Example: Form Validation.

Validating a registration form:

Check that email is valid. Check that password is long enough. Check that username isn't taken. Check that age is a number.

The pattern: each field needs a validation check that returns true or false. Instead of writing completely separate code for each, you can create a general validation framework.

Example: Sorting Algorithms.

Most general-purpose sorting algorithms are comparison sorts, built on one shared operation:

Compare two elements. Use the answer to decide their relative order. Repeat until the whole list is ordered.

The specific how varies: bubble sort swaps neighbors, quicksort partitions around a pivot, merge sort merges sorted halves. Recognizing the shared pattern is what lets one sort function accept any comparison, and it's also why every comparison sort shares the same O of n log n lower bound (Big-O Notation).

Why Patterns Matter:

Patterns let you reuse solutions. Recognizing a pattern means you might already know how to solve this. Patterns reveal structure you can exploit.

Abstraction.

Focusing on essential information while ignoring irrelevant details.

Abstraction is the art of knowing what to leave out. A subway map doesn't show every building, tree, and fire hydrant; it shows stations and lines, keeping what matters to a rider and discarding the rest.

Example: Driving a Car.

When you drive, you think in terms of:

Steering wheel. Gas pedal. Brake pedal. Turn signals.

You don't think about fuel injection timing, spark plug voltage, or transmission gear ratios. Those details are abstracted away behind simple interfaces.

Example: Finite State Machines.

A Finite State Machine is pure abstraction: it models systems (traffic lights, network protocols, the lexer at the front of a compiler) as just states and transitions, ignoring all implementation details. You don't need to know if it's running on hardware or software; the abstraction captures the essential behavior.

Example: Functions in Programming.

Without abstraction, sending an email means dealing with all this complexity:

Python, Without Abstraction.

Note one. Connect to Gmail's SMTP server on port 587.

Note two. Upgrade connection to secure TLS encryption.

Note three. Authenticate with username and password.

Note four. Construct email message with MIME formatting.

Note five. Send the constructed message through the server.

Note six. Close the connection properly.

JavaScript, Without Abstraction.

Note one. CommonJS module import for nodemailer (Node.js email library).

Note two. Create transport object with all SMTP configuration details.

Note three. secure: false means use STARTTLS to upgrade connection (TLS on port 587).

Note four. Authentication credentials passed as nested object.

Note five. Send mail using configured transport with message details as object literal.

Go, Without Abstraction.

Note one. Recipients as string slice (Go's dynamic array type), SendMail accepts multiple recipients.

Note two. Message as byte slice with RFC 5322 format (headers separated by r n r n from body).

Note three. PlainAuth creates authentication mechanism using username and password.

Note four. SendMail combines host:port, returns error for Go's explicit error handling pattern.

Rust, Without Abstraction.

Note one. Builder pattern, chain method calls to construct email object incrementally.

Note two. parse converts string to email address type, unwrap panics if invalid.

Note three. Final unwrap on builder, convert Result to Message (panic on error).

Note four. to string converts and str to owned String type (Credentials requires String).

Note five. relay creates SMTP transport for relaying through server (unwrap Result).

Note six. send borrows email reference, unwrap panics if send fails.

Java, Without Abstraction.

Note one. Properties object stores SMTP configuration as key-value pairs.

Note two. Anonymous inner class implements Authenticator interface inline.

Note three. Override getPasswordAuthentication to provide credentials when needed.

Note four. MimeMessage constructed with session (contains all SMTP settings).

Note five. Static Transport.send method sends message using session configuration.

C plus plus, Without Abstraction.

Note one. Initialize libcurl easy interface, returns handle (NULL on failure).

Note two. Check handle validity before using (C-style error handling).

Note three. curl easy setopt sets options using enum constants (variadic function).

Note four. curl slist is linked list structure for recipient list (manual memory management).

Note five. Construct RFC 5322 message format as string with proper r n line endings.

Note six. curl easy perform sends email, curl easy cleanup frees allocated memory.

With abstraction, all that complexity hides behind a simple interface:

The page has versions of this for Python, With Abstraction, JavaScript, With Abstraction, Go, With Abstraction, Rust, With Abstraction, Java, With Abstraction, and C plus plus, With Abstraction. This is the one for Python, With Abstraction.

All the complexity from the previous example is now hidden inside this function, caller only needs to provide recipient, subject, and message.

The caller doesn't need to know how email works, only that it can send one. The 50 lines of SMTP configuration, authentication, and error handling still exist, but they're someone else's problem now.

Levels of Abstraction:

Think of a computer:

User: Apps, buttons, windows (the interface).

Application: Functions, objects, APIs (the building blocks).

Operating System: Processes, files, memory (the system's tools).

Hardware: CPU, RAM, circuits (the physical components).

Physics: Electrons, voltage, silicon (the fundamental reality).

Each level abstracts the one below. You can write Python without understanding transistors. That's powerful.

A tip: Abstraction in Data Structures.

A prime example of abstraction in computing is the Abstract Data Type (ADT), a way of defining data structures by what they do rather than how they're implemented.

When you use a Stack, you call PUSH and POP without caring whether it's built with arrays or linked lists. That's abstraction hiding complexity behind a clean interface.

Algorithm Design.

Creating step-by-step instructions to solve a problem.

An algorithm is a recipe: a finite sequence of unambiguous steps that, when followed, produce a desired result. The key word is unambiguous: every step must be precise enough that anyone (or any computer) could follow it.

Example: Finding the Largest Number.

Given a non-empty list of numbers, find the largest:

Assume the first number is the largest (call it max).

For each remaining number:

If it's greater than max, update max.

Return max.

This works for any non-empty list, of any size, in one pass. Stating the precondition (non-empty) is part of the design: an empty list has no largest element, and the algorithm has to say what happens then (Python's max open paren open bracket close bracket close paren raises Value Error).

Example: Making a Sandwich (Precise Edition).

Make a peanut butter sandwich isn't precise enough for a computer. Try:

Get two slices of bread from the bag. Place both slices on a plate, flat side up. Open the peanut butter jar (twist lid counter-clockwise). Insert knife into jar. Scoop approximately 2 tablespoons of peanut butter. Spread peanut butter evenly across one slice of bread. Place the other slice on top, flat side down.

Close the peanut butter jar.

Tedious? Yes. Unambiguous? Also yes. That's algorithm design.

A tip: The Sandwich Exercise.

This is a classic CS education exercise. Try writing instructions for making a sandwich, then have someone follow them literally. You'll quickly discover your assumptions. Spread the peanut butter, with what? On which side? How much? Computers need this level of detail.

## Computational Thinking in Action.

Here are all four pillars applied to one problem, building a search feature for a website. They're shown as numbered steps for clarity; in real work they overlap and repeat.

In the figure: One problem, building a search feature, seen four ways. Decomposition: read the query, find matches, rank them, show them, handle none. Pattern recognition: finding is filtering a list, ranking is sorting. Abstraction: ranking and display can't see inside each other. Algorithm design: split into words, count words per item, sort by count, return the top 20.

## Step 1: Decomposition.

Break it down:

Get search query from user. Find matching items in database. Rank results by relevance. Display results to user. Handle no results found case.

## Step 2: Pattern Recognition.

This looks like other problems we've solved:

Find matching items is similar to filtering a list. Rank by relevance is similar to sorting. Display results follows our standard page template.

We can reuse patterns from those solutions.

## Step 3: Abstraction.

What details can we hide?

User doesn't need to know how the database query works. Search algorithm doesn't need to know how results are displayed. Display code doesn't need to know how ranking works.

Each component has a clean interface; internals are hidden.

## Step 4: Algorithm Design.

For the matching algorithm:

Split search query into individual words.

For each item in database:

Count how many query words appear in item's title or description. Store count as relevance score.

Sort items by relevance score (highest first).

Return top 20 items.

## Why This Matters for Production Code.

Each pillar has direct consequences for how production systems are written, reviewed, and debugged.

Decomposition is how you scope work. A bug report that says the checkout is broken isn't actionable. Decomposed: is the problem in the cart calculation, the payment API call, the order creation, or the confirmation email? Each piece can be isolated, reproduced, and fixed independently.

Pattern recognition is how you leverage experience. Recognizing this is an N plus 1 query or this is a cache invalidation problem or this is just a producer-consumer queue means you can apply known solutions instead of reinventing from scratch. Much of what makes an experienced engineer fast is a bigger library of patterns.

Abstraction is what makes code testable and maintainable. A function that does too much is hard to test because you can't isolate what's being verified. A module that exposes its internals is brittle because callers depend on implementation details. Good abstraction creates seams: clean boundaries that make code composable, replaceable, and easier to reason about.

Algorithm design is the prerequisite for performance analysis. You can't reason about Big-O complexity until you can articulate the steps your code takes. It scans every element, then for each match it scans again is the description of O of n squared, but only an explicitly designed algorithm makes that visible.

## Computational Thinking Beyond Code.

The same four skills apply well beyond programming:

Medicine: Decompose symptoms, then Pattern match to conditions, then Abstract to treatment categories.

Law: Decompose case, then Pattern match to precedents, then Abstract legal principles.

Cooking: Decompose recipe, then Pattern match techniques, then Abstract flavor profiles.

Music: Decompose song, then Pattern match chord progressions, then Abstract genre conventions.

Debugging: Decompose symptom, then Pattern match to past incidents, then Abstract the root cause.

The formal name is computational thinking, but really it's just structured problem-solving.

## Common Pitfalls.

Each pillar has a characteristic way of going wrong.

## Decomposing Too Much (or Too Little).

Decomposition can fail in both directions:

Too little: Chunks are still too big to tackle. Too much: You're lost in trivial details.

Find the level where each piece is solvable but not trivial.

## Seeing Patterns That Aren't There.

Not everything is a pattern. Sometimes two similar-looking things are genuinely different. Don't force-fit solutions from one domain into another.

## Abstracting Away the Wrong Things.

Good abstraction hides complexity while preserving essential behavior. Bad abstraction hides things you actually needed to know.

## Ambiguous Algorithms.

Sort the list is a wish. Algorithms must be precise enough to execute mechanically.

## Key Takeaways.

Decomposition: How can I break this into smaller pieces?

Pattern Recognition: Have I seen something like this before?

Abstraction: What details can I safely ignore?

Algorithm Design: What are the exact, unambiguous steps to solve this?
