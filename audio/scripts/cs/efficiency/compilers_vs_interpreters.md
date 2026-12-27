---
title: "Compilers vs. Interpreters: How Your Code Becomes Execution"
---

Substrate. Computer Science, Languages and Parsing. Compilers versus Interpreters: How Your Code Becomes Execution.

[pause 1]

Python is interpreted, Go is compiled is one of those lines repeated so often it's stopped meaning anything specific. Running go build produces a binary; running python app dot py does something else entirely. But what, exactly?

The question matters more than trivia. It explains why Go programs start instantly and Python programs spin up a virtual machine. It explains why TypeScript errors appear in your editor before you run anything. It explains why a Java stack trace points to a source line even though the JVM is running bytecode, and what happens to a 500-line Python file before a single line of it executes. This page walks the compiler's pipeline, then the interpreter's, compares when each catches errors, and ends with the hybrids (bytecode VMs and JIT compilers) that most languages actually use.

Learning Objectives.

By the end of this article, you'll be able to:

Describe the compilation pipeline: source code, then tokens, then abstract syntax tree (AST), then intermediate representation (IR), then machine code. Distinguish compilers, interpreters, bytecode VMs, and JIT compilers. And give real examples of each. Explain why compiled and interpreted languages report errors at different times.

Connect build times, deployment artifacts, and stack trace formats to the compile or interpret choice. Reason about the performance trade-offs between ahead-of-time compilation and JIT compilation.

## Where You Might Have Seen This.

The compile or interpret distinction shapes everyday development work:

Build times: cargo build takes minutes on a large Rust project; python script dot py starts instantly. That asymmetry is compilation work happening at different times. Error timing: a Go or Rust type error appears during build, before any code runs; a Python Type Error appears at runtime, only when that code path executes.

Deployment artifacts: shipping a Go service means shipping a single binary; shipping a Python service means shipping source files plus a Python runtime. Container image size: a Go program built with CGO ENABLED equals 0 compiles to a single static binary that can run in a FROM scratch image (plus CA certificates if it makes TLS calls); Python requires the interpreter, standard library, and all dependencies.

IDE autocomplete: TypeScript's language server can autocomplete and flag errors because it compiles your code in the background as you type. pyc files: the dot pyc files Python creates in pycache are bytecode, an intermediate form between source and machine code, which makes CPython more than purely interpreted.

## Why This Matters for Production Code.

The translation strategy shows up in four places: speed, error timing, deployment, and debugging.

There are four to cover here: Performance Characteristics, Error Detection Timing, Deployment and Portability, and Debugging Experience.

First: Performance Characteristics.

Compiled languages (C, C plus plus, Rust, Go) translate source code into native machine instructions before the program runs. At runtime, the CPU executes those instructions directly, with no translation overhead.

Interpreted execution (a shell script, CPython's bytecode loop, early JavaScript engines) decides what each operation means while the program runs: looking up names, checking types, dispatching to the right handler. A compiler already resolved that work at build time.

For CPU-bound code the difference is commonly one to two orders of magnitude; the Computer Language Benchmarks Game shows its fastest CPython n-body program taking about 370 seconds against about 6 for Go and between 2 and 7 for C plus plus, a gap of roughly 50 to 170 times. This is why game engines, database internals, and operating system kernels are written in C, C plus plus, or Rust, while web frameworks and scripting are comfortable in Python or Ruby, where the time usually goes to I O.

JIT compilers (the JVM's HotSpot, V8 for JavaScript, PyPy for Python) narrow this gap by compiling hot code paths to native machine code at runtime, trading startup time for sustained performance.

Next: Error Detection Timing.

When compilation happens affects when you discover bugs:

Type mismatch: for Compiled (before run), Caught (in statically typed languages); for Interpreted (at runtime), Only if that code path runs.

Missing variable: for Compiled (before run), Always caught; for Interpreted (at runtime), Only when that line executes.

Syntax error: for Compiled (before run), Always caught; for Interpreted (at runtime), At startup, when the file is compiled to bytecode.

Logic error: for Compiled (before run), Never caught by either; for Interpreted (at runtime), Only when triggered.

This is why interpreted and dynamically typed tend to go together: without a compilation step, type checking has to happen at runtime anyway. And it's why adding TypeScript to JavaScript (a compiled type-checking layer over a dynamically typed language) catches so many real bugs: it moves type errors from runtime to compile time. (Compiled doesn't guarantee strict, though: C's implicit conversions let many mismatches through, and pre-C99 C even accepted calls to undeclared functions.)

Next: Deployment and Portability.

Compiled binaries are platform-specific: code compiled for Linux or amd64 won't run on macOS or arm64 without recompilation. This is why Go and Rust projects use cross-compilation targets (GOOS equals linux GOARCH equals amd64 go build).

Interpreted languages trade this for portability: Python code runs on any platform with a Python interpreter. Bytecode formats add another layer: a dot class file runs on any compatible JVM, the Write Once, Run Anywhere promise Sun made for Java in 1995. (Python's dot pyc files are tied to one Python version and are a cache, not a distribution format.)

Last: Debugging Experience.

Interpreters can provide extremely precise error location: line 47 of utils dot py because the interpreter knows exactly which source line it's currently executing. Source maps in transpiled JavaScript provide the same experience.

A compiled binary without debug information knows only addresses. Debug builds (dash G flags) embed source locations so debuggers can show source lines, and release builds often strip them for size. Go is a middle case: every binary keeps a compact line table, so a panic still reports file and line even when debug information is stripped.

## What a Compiler Actually Does.

A compiler is a program that translates source code in one language into equivalent code in another language. Usually the target is machine code (native instructions for a specific CPU), but it could also be bytecode or even another high-level language.

The compilation pipeline has distinct phases:

In the figure: Three execution models on one map, split into before the program runs and while it runs, with the ahead-of-time compiler route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches.pyc files.

Lexing (tokenizing): the source text is split into tokens: keywords (func, if), identifiers (user Name), operators (plus, equals), literals (42, hello). Parsing: tokens are arranged into an AST that represents the grammatical structure of the program (see How Parsers Work). Semantic analysis: type checking, name resolution, scope analysis; this is where undefined variable and type mismatch errors come from.

Code generation: the verified AST is translated into machine instructions or an intermediate representation.

All of this happens before the program runs. When it fails, you get a compile error. When it succeeds, you get a binary.

## What an Interpreter Actually Does.

An interpreter does the same kinds of analysis, but at runtime: it parses the program when it starts, and resolves names and checks types as each operation executes.

The simplest model: the interpreter reads one statement, executes it, reads the next, executes it, and so on, like a live translator.

In the figure: Three execution models on one map, split into before the program runs and while it runs, with the tree-walking interpreter route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches.pyc files.

The consequence: every time the program runs, the interpreter does this work again. Even python dash C print open paren hi close paren takes about 10 milliseconds on a modern machine, mostly starting the runtime and importing its startup modules, before print is parsed and run. For a large application, importing (and compiling, if no cached dot pyc exists) hundreds of modules adds far more.

## Why You Can Hot-Reload a Flask App, But Not a Go Binary.

Save a change to a Python or JavaScript file and, in most dev setups, the running app just updates. Save a change to a dot go or dot rs file and nothing happens until it's rebuilt and restarted. That difference follows from everything above.

An interpreter is a running program that keeps treating the source (or its bytecode) as data it reads on every call, and data can be swapped out mid-flight. A compiler performs a one-way translation into opcodes the CPU executes directly; once that's done, the running process has no source left to consult, and nothing obvious to swap.

That said, hot-reload covers a few genuinely different things, worth telling apart:

A full, fast, automated restart. What Flask's or Django's dev-server reloader actually does. It watches the files and kills and respawns the whole process the moment one changes. It feels live because it's instant and automatic, but it's a restart: any in-memory state that wasn't persisted is gone.

That's easy to prove. A trivial Flask app returns its own process ID (PID) and an in-memory counter that increments per request:

The page shows it.

New PID, counter back to 1: a different process, and Werkzeug's own log calls it restarting.

REPL-style redefinition. A Python, Ruby, or Node read-eval-print loop (REPL), or a Jupyter kernel, lets you redefine a function directly, and the next call uses the new version, in the same process, with all its state intact. This is closer to true live editing.

Real hot code swapping. Erlang and Elixir's BEAM VM can replace a running module's code with zero downtime and no state loss, a capability the language was explicitly designed around (it's how telecom systems patch live call-handling code without dropping calls). Smalltalk and Lisp environments work the same way, treating the running program as a live image you edit in place rather than a fixed artifact you rebuild.

Natively compiled languages can only get close to the last two with heavy machinery, because the running process is machine code in memory with no source to point back to. Tools that do it (Visual Studio's Edit and Continue and Live plus plus for C plus plus, plugin systems that reload a shared library with dlopen) work by compiling new machine code and patching it into the live process, with strict limits on what may change. The everyday Go tools, air and Compile Daemon, just automate the rebuild-and-restart cycle: the same restart Flask's reloader does.

## Error Timing in Practice.

The most concrete difference between compiled and interpreted languages is when a type error gets caught. The same logical mistake (passing a number where a string is expected) is caught at completely different points:

The page has this in Python, JavaScript, Go, Rust, Java, and C plus plus. Here is the Python version.

When caught: runtime, only if the code path executes.

## The Hybrid Reality: Bytecode and Virtual Machines.

Modern interpreted languages rarely operate purely as described above. Python, Ruby, Lua, and the JVM languages all use a hybrid approach:

Compile to bytecode: the source is compiled to a compact intermediate representation (Python's dot pyc files, Java's dot class files). This step catches syntax errors and does some optimization. Execute bytecode in a virtual machine: a specialized interpreter reads bytecode instructions (which are simpler and more uniform than source code) and executes them.

In the figure: Three execution models on one map, split into before the program runs and while it runs, with the bytecode and virtual machine route highlighted. Ahead-of-time compiler (Go, Rust, C): source, lexer, parser, semantic analysis and code generation all happen before it runs, producing machine code that the CPU runs; the compiler is gone by then. Tree-walking interpreter: the source is parsed to an AST and walked, executing, every time it runs. Bytecode and virtual machine (Python, Java): a bytecode compiler produces bytecode, which a virtual machine executes; javac runs at build time, while CPython compiles on import and caches.pyc files.

Java's bytecode portability is the design intention: compile once to dot class files, run on any JVM on any platform. Python's dot pyc files are a performance optimization: they skip re-compiling a module whose source hasn't changed.

## JIT Compilation: The Best of Both.

Just-in-time (JIT) compilation takes the hybrid approach further: the virtual machine monitors which code runs frequently (hot paths) and compiles those specific pieces to native machine code at runtime.

The result: a JIT-compiled program starts at interpreter speed, then approaches native speed as the JIT finds and compiles its hot paths.

V8 (Node.js, Chrome) JIT-compiles JavaScript, which is why Node.js is fast enough for production servers. HotSpot, the standard JVM, JIT-compiles Java bytecode; after warmup, long-running Java services can come close to C plus plus on many workloads. PyPy is a JIT-compiled Python implementation, often several times faster than CPython on long-running pure-Python code (speed.pypy.org tracks it benchmark by benchmark).

CPython itself gained an experimental JIT in Python 3.13 (PEP 744), off by default and still early.

The trade-off is warmup: the first requests run slowly while the JIT gathers profiles and compiles. That's one ingredient of a serverless cold start, added on top of provisioning the environment, starting the runtime, and loading and initializing the code.

## Summary Table.

The four approaches side by side:

The page has a table here of five approaches. For each one, it gives when translation happens, some examples, and the trade-offs.

In practice the table collapses into three tiers. C plus plus, Go, and Rust hand the CPU real opcodes, produced at compile time: nothing stands between the program and the hardware at runtime. CPython hands its own bytecode to its own interpreter, a compiled C program running a fetch-decode-execute loop of its own on every operation. Java and JavaScript (in Node) start the same way, through the JVM and V8, but with a JIT built in to remove that extra layer for code that runs often enough. No program skips the CPU's fetch-decode-execute cycle; some pay for an extra layer on top of it, until a JIT decides that layer is worth removing.

## Key Takeaways.

Here are seven concepts and, for each one, what to remember.

Compiler: Translates entire program to machine code before runtime; errors at build time.

Interpreter: Translates and executes line by line at runtime; errors at execution time.

Bytecode: Intermediate form between source and machine code; portable across platforms.

Virtual Machine: The interpreter that runs bytecode (CPython, JVM, CLR).

JIT: Compiles hot code paths to native instructions at runtime; near-native speed after warmup.

Static typing plus compiled: Type errors caught before runtime; why Go or Rust or TypeScript catch bugs early.

Cold start: Cost of JIT warmup or interpreter startup; matters for serverless and short-lived containers.
