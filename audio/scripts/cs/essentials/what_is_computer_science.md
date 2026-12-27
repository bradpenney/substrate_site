---
title: "What is Computer Science?"
---

Substrate. Computer Science, Foundations. What is Computer Science?

[pause 1]

Shipping production code, profiling slow database queries, arguing about architecture in code review, reading stack traces during an incident: that is a normal week of engineering. Ask what computer science actually is, not a language, framework, or deployment tool, and the answer usually goes vague fast.

This is the theory you were missing.

Computer science is about something deeper than computers, the same way astronomy is about more than telescopes, or biology about more than microscopes: computation, the systematic study of what can be computed, how efficiently, and what it means to solve problems algorithmically.

Learning Objectives.

By the end of this article, you'll be able to:

Explain what computer science studies, as distinct from programming languages and frameworks. Identify the major subfields of CS and where they intersect your daily work. Connect your existing engineering experience (debugging, code review, system design) to formal CS theory. Articulate why understanding the theory underneath your tools makes you a more effective engineer.

## Where You've Already Encountered CS Theory.

Computer science (CS) shows up in everyday engineering long before anyone names it:

A Python dict or a JavaScript curly braces: a hash table, a fundamental data structure from algorithms research. An SQL query that times out at scale: computational complexity in action; some queries are inherently harder to execute than others. A regex (regular expression) for input validation: formal language theory; the core of regular expressions describes exactly what a finite automaton can recognize (features like backreferences go beyond it, which is why some patterns can run catastrophically slowly).

A linter that can't catch every possible bug: a mathematical limit, not a tool limitation; Rice's theorem, a consequence of the Halting Problem, proves that no algorithm can decide every interesting property of every program. Reaching for a binary search instead of a linear scan: algorithmic thinking, applied without the formal definition.

The theory is already in the codebase. This site supplies the vocabulary to name it. This page maps the field: its classic definitions, the questions it asks, its subfields, and how it differs from programming and IT.

## The Classic Definitions.

Ask ten computer scientists what CS is, and you'll get twelve answers. Three of the classics:

Computer science is no more about computers than astronomy is about telescopes. Michael Fellows and Ian Parberry, 1993 (usually attributed to Edsger Dijkstra, though no source for that has been found).

Computer science is not really about computers, and it's not about computers in the same sense that physics is not really about particle accelerators. Hal Abelson, introducing the Structure and Interpretation of Computer Programs lectures, 1986.

The discipline of computing is the systematic study of algorithmic processes that describe and transform information. Peter Denning and colleagues, Computing as a Discipline, the 1989 report of the ACM or IEEE task force on the core of computing.

The common thread is algorithms and information. Computers just happen to be very good at executing algorithms on information.

## The Core Questions.

Computer science asks fundamental questions that would matter even if silicon chips had never been invented:

In the figure: Four questions asked of any problem: can it be computed, how efficiently, how do we write it down, and how do we keep it working, each with a short example.

What can be computed?

Not everything. Some problems are undecidable: no algorithm can ever solve them. Alan Turing proved in 1936 that no general algorithm can determine whether an arbitrary program will halt or run forever.

This sets hard limits on what we can automate. Some tasks require human judgment not because we haven't found the algorithm yet, but because no such algorithm can exist. Math said so.

How efficiently can it be computed?

Even solvable problems vary wildly in difficulty. Sorting a million numbers takes a fraction of a second. Checking every possible route through 100 cities to find the shortest would take vastly longer than the age of the universe. (Pack a lunch.) Clever exact solvers can still crack many large route problems, but no known algorithm does it in polynomial time for every input.

This is computational complexity: why an O of n squared query times out at scale when an O of n log n alternative flies. See Big-O Notation for the full story.

How do we express computation?

Beneath programming language syntax lies a deeper question: what are the fundamental ways to describe processes? Finite State Machines, recursive transition networks, Backus-Naur Form (BNF) grammars, lambda calculus, and Turing machines are all answers to how do we precisely write down what we want a computer to do?

How do we build reliable systems?

A modern operating system has tens of millions of lines of code. How do we build systems that work, don't crash, resist attacks, and scale to billions of users?

This encompasses software engineering, security, and distributed systems: the engineering discipline built on top of the theory.

## Why This Matters for Production Code.

CS theory pays off in three concrete ways:

Writing Code That Scales.

Complexity theory explains why your code works fine in testing but times out in production. When you understand that hash table lookups are O of 1 while nested loops are O of n squared, you stop writing code that accidentally scales quadratically.

That difference decides whether a system that handles 10,000 users can handle 10 million.

Debugging Smarter.

Understanding the theory behind your tools helps you debug them. When a regex engine is backtracking catastrophically, knowing that some patterns cause exponential behavior tells you exactly what to fix. When a recursive function blows the call stack, knowing how stacks work tells you why.

Making Better Design Decisions.

Knowing what's computationally hard versus easy changes how you design systems. Some problems have no known efficient general solution; knowing this upfront means you can design around them (approximate, cap the input size, or precompute) rather than discovering it when the system is down.

## The Major Subfields.

Computer science is vast. The map below groups it into six areas:

Theory.

The mathematical foundations:

Algorithms and Complexity: What's the best way to solve this problem? How hard is it inherently?

Computability: Can this problem be solved at all?

Formal Languages: How do we describe and recognize patterns? See also Regular Expressions and How Parsers Work.

Cryptography: How do we secure information mathematically?

Systems.

Building the infrastructure:

Operating Systems: How do we manage hardware resources?

Networks: How do computers communicate?

Databases: How do we store and retrieve information efficiently?

Compilers and Interpreters: How do we translate high-level code to machine code?

Distributed Systems: How do we coordinate many computers?

Specialized Domains.

Pushing the boundaries of what computers can do:

Artificial Intelligence: Can machines think? Learn? Reason?

Computer Graphics: How do we generate images and animations?

Computer Vision: How do we understand images and video?

Natural Language Processing: How do we understand human language?

Robotics: How do we build machines that act in the world?

Software Engineering.

The art and science of building robust software:

Software Design: Patterns, abstractions, and principles for maintainable code at scale.

Testing and Verification: How do we know code is correct? Unit tests, integration tests, formal verification.

Software Architecture: Structuring large systems: monoliths, microservices, event-driven designs.

Development Practices: Version control, code review, continuous integration and delivery (CI CD), and the processes that make teams ship reliably.

Human-Computer Interaction.

Designing for people:

Human-Computer Interaction (HCI): How do we design usable interfaces?

Ethics and Society.

Considering the impact:

Ethics: What should we build? What shouldn't we?

Privacy: How do we protect personal information?

Fairness: Are our algorithms biased?

## A Brief History.

The field's ideas are older than its machines, as the timeline shows:

Before Computers (–1940s).

Computer science ideas predate computers:

9th century: Al-Khwarizmi develops algebra and systematic problem-solving (his name gives us algorithm). 1843: Ada Lovelace publishes a procedure for Babbage's Analytical Engine, often called the first algorithm written for a machine. 1936: Alan Turing defines computation mathematically; Alonzo Church develops lambda calculus.

Pioneer Era (1940s–1960s).

First electronic computers (ENIAC, UNIVAC). First programming languages (FORTRAN, LISP, COBOL). Dijkstra, Knuth, McCarthy lay theoretical foundations. The word software first appears in print in its modern sense (John Tukey, 1958).

Structured Era (1970s–1980s).

Unix and C language. Relational databases. Personal computers arrive. Object-oriented programming emerges. The internet (ARPANET) grows.

Networked Era (1990s–2000s).

World Wide Web. Java, Python, JavaScript. Open source movement. Google, Amazon, Facebook scale to billions.

Modern Era (2010s, Present).

Cloud computing becomes dominant. Machine learning renaissance (deep learning). Mobile-first world. Growing concerns about ethics, privacy, AI safety.

## CS versus Programming versus IT.

These terms are often confused; the table separates them by focus:

Computer Science: Focus, Theory and foundations; Typical Questions, Is this problem solvable? How efficiently?

Software Engineering: Focus, Building systems; Typical Questions, How do we build this reliably at scale?

Programming: Focus, Writing code; Typical Questions, How do I implement this feature?

Information Technology: Focus, Managing infrastructure; Typical Questions, How do we deploy and maintain this?

A computer scientist might study whether a problem is solvable in polynomial time. A programmer implements a solution. An IT professional deploys it. These overlap, but they're distinct skill sets.

You can be an excellent programmer without knowing complexity theory. You can understand theory without being able to ship production code. The most powerful combination is both.

## The Philosophical Angle.

Computer science also touches deep philosophical questions:

What is intelligence?

AI research forces us to define what we mean by understanding, learning, and reasoning. Turns out it's harder than you'd think.

What is information?

Claude Shannon's information theory quantifies the abstract concept of information mathematically. (Yes, you can measure surprise.)

What is proof?

Automated theorem provers and proof assistants are changing how we think about mathematical certainty. Computers now help mathematicians prove theorems humans can't verify by hand.

What is a process?

Algorithms formalize the notion of a procedure to do something, an idea that seemed obvious until people tried to make it precise in the 1930s.

Computer science is philosophy made executable.

An example: How These Subfields Connect: A Google Search.

A single web search touches four of the six areas above:

Theory: Search algorithms decide which pages match the query; ranking algorithms determine the order using graph theory (PageRank) and complexity analysis. Systems: The query hits distributed databases across thousands of servers, coordinated by networking protocols and operating systems.

Specialized Domains: Natural language processing interprets what the user meant, not just what they typed; machine learning personalizes results. Human-Computer Interaction: The minimal interface hides all this complexity behind a single text box.

One search, four subfields.

## Key Takeaways.

Computation: The systematic transformation of information.

Algorithm: A precise procedure for solving a problem.

Complexity: How difficulty scales with problem size.

Abstraction: Hiding details to manage complexity.

Decidability: Whether a problem can be solved algorithmically.
