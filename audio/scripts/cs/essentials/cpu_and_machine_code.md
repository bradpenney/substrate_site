---
title: "What Actually Happens When Your Code Runs"
---

Substrate. Computer Science, The Machine. What Actually Happens When Your Code Runs.

[pause 1]

Profiling a hot loop and watching a flame graph collapse into one function that eats most of the CPU time is routine work. Instructions per cycle shows up in a perf report, and top shows a process pinned at 100 percent CPU. Both describe something running, without saying what running means at the level of the hardware.

The fact underneath them: a CPU never executes a line of Python, Go, JavaScript, or Rust. It executes exactly one language, machine code, and this page shows what that language looks like, the loop the CPU runs it with, and how each of six languages gets from source code to it.

## Where You Might Have Seen This.

This layer shows up more often than it gets credit for:

perf and flame graphs: every sample is the CPU caught mid-instruction, and the self time you're optimizing is instructions, not code. objdump dash D or a debugger's disassembly view: the wall of mov, add, cmp, jmp you've scrolled past is the actual program the CPU runs. Segmentation fault (core dumped): the CPU tried to execute or access something the hardware refused, and this is the layer where that refusal happens.

Cross-compiling for ARM versus x86-64 (Apple Silicon Macs, AWS Graviton instances): you're not translating your code, you're generating an entirely different set of machine instructions for a different hardware dialect. JIT warmup: a just-in-time (JIT) compiler translates code to machine instructions while the program runs, rather than ahead of time. Compilers versus Interpreters covers it in depth, including the JVM or V8/PyPy examples.

## The Machine's Only Language.

A CPU is a piece of silicon wired to do one thing on a loop, forever: read a number from memory, treat that number as an instruction, and act on it. That's the whole job. The number is called an opcode, and the full vocabulary of opcodes a given CPU understands is its instruction set architecture (ISA): x86-64 on most servers and laptops, ARM64 on Apple Silicon and most phones, and RISC-V, an open ISA used mostly in embedded chips so far. x86, ARM, and RISC-V covers why those three vocabularies are genuinely different, not just different names for the same thing.

Every one of these opcodes does something almost insultingly small:

mov rax 5: Copy the value 5 into register rax.

add rax rbx: Add the value in rbx to rax.

cmp rax rcx: Compare rax and rcx, set flags.

jne 0x401020: Jump to that address if the last comparison wasn't equal.

call 0x401200: Push a return address, jump to a function.

ret: Pop a return address, jump back.

No loops. No functions, in the sense you mean them: call and ret are the entire mechanism, and every language's function-call convention is built out of them. No variables with names, just numbered registers, a handful of tiny, extremely fast storage slots built directly into the CPU (typically 16 general-purpose ones on x86-64), plus addresses into RAM for everything that doesn't fit. if, for, and while are all, underneath, comparisons and jumps.

Everything you've ever written (a Django view, a React component, a Kubernetes controller) eventually reduces to a long sequence of instructions built from this tiny vocabulary. That reduction is what a compiler or interpreter does; Compilers versus Interpreters covers exactly how. This article is about what happens after that reduction: what the CPU does with the result.

## The Fetch-Decode-Execute Cycle.

The CPU runs a loop with three steps, over and over, billions of times a second:

In the figure: The fetch-decode-execute loop. Memory holds instruction bytes; the program counter holds 0x401000. Fetch reads the bytes at the PC, 48 01 D8. Decode works out that opcode 01 means add, on registers rax and rbx: add rax, rbx. Execute has the arithmetic unit add, so rax gets the sum. Advance moves the PC forward by the instruction's 3 bytes, to 0x401003, unless a jump sets it instead. Every language feature compiles down to a long sequence of turns of this loop.

Fetch. The CPU reads the instruction sitting at the address held in the program counter (PC), a register that always points at what runs next. Decode. Circuitry figures out what that instruction actually means: which opcode, which registers or memory addresses it touches. Execute. The CPU does it: an arithmetic unit adds two numbers, a comparison sets a flag, a jump overwrites the program counter with a new address.

Then the program counter advances (or gets overwritten by a jump), and the cycle repeats. Every abstraction a language offers (objects, closures, async or await, list comprehensions) is a story told about a much longer sequence of this three-step loop.

Real CPUs keep the illusion of one instruction at a time while doing far more: a pipeline fetches the next instructions while earlier ones are still executing, a superscalar core issues several per clock cycle, and out-of-order execution runs independent instructions early. All of that is arranged so the results come out exactly as if the simple loop had run, which is why the simple loop remains the right model for reasoning about a program.

## Seeing It Happen.

Here's a function too small to hide anything, in each of six common languages. The goal is the same in every tab: get past the source code to what actually executes underneath it.

Python.

CPython doesn't produce CPU machine code from this at all. It compiles to its own bytecode, instructions for the CPython virtual machine, not the hardware. See it directly:

Python3 dash M dis add dot py.

dis on a file prints the module-level code first (the instructions that create the function), then each function; the add part is shown here. Exact opcodes change between versions: 3.13 fuses the two loads into one LOAD FAST LOAD FAST instruction, and 3.14 renames it again.

That's a real layer of indirection C never pays: CPython's own compiled C code is what actually executes on the CPU, and it interprets these bytecode instructions one at a time on the program's behalf.

JavaScript.

Node's V8 engine compiles this to its own bytecode for the Ignition interpreter first, not native machine code:

Ldar a1 loads argument b into V8's accumulator register, Add a0 adds argument eh to it, and FBV 0 names the feedback slot where V8 records which types it has seen, the information its JIT compiler uses later.

If add runs often enough, V8's JIT compiler (covered in depth here) compiles this bytecode to real machine code, skipping the interpreter entirely on later calls.

Go.

Go compiles directly to native machine code, ahead of time. There's no bytecode and no interpreter; Go's runtime (the garbage collector and goroutine scheduler) is compiled into the same binary as ordinary machine code. Add a the expression on the page so the program links, then:

Same destination as C, different toolchain: real x86-64 opcodes, generated by go build instead of gcc. Since Go 1.17, arguments arrive in registers (eh in AX, b in BX); dash capital N dash L turns off optimization and inlining, which is why the values are also copied to the stack.

Rust.

Also compiled ahead of time to native machine code, via LLVM. no mangle keeps the symbol named plain add, and building a shared library (cdylib) guarantees the function is emitted:

Rustc dash capital O dash dash crate type cdylib add dot rs. Objdump dash D libadd dot so.

Optimized Rust often compiles smaller than the unoptimized C plus plus in the last tab: lea computes the sum as a side effect of an address calculation, one instruction instead of several.

Java.

Java compiles to JVM bytecode, a different, longer-lived VM target than Python's, designed from the start to be JIT-compiled by HotSpot at runtime:

Javac Add dot java. Javap dash C Add.

iadd is a JVM instruction, not an x86-64 one. The JVM's own C plus plus implementation is what actually executes on the CPU, interpreting this bytecode until HotSpot's JIT decides add is hot enough to compile directly.

C plus plus.

Compile it with optimization off, so every step stays visible, then disassemble the result (dash capital C turns the compiler's mangled symbol name, Z3addii, back into add int int):

G -O0 dash C add dot cpp dash O add dot o. Objdump dash D C add dot o.

Nine instructions to add two numbers and return. a plus b in source code isn't one operation to the hardware. It's load eh into a register, load b into a register, add them, put the result somewhere the caller can find it. The hex bytes on the left (55, 48 89 e5, and so on,) are the literal opcodes: the numbers the fetch step reads directly out of memory. objdump translates them into names a human can read; the CPU never sees mov or add, only 48 89 e5.

Six languages, three tiers underneath them (native code, a bytecode VM with a JIT, and a bytecode interpreter): none of them skip the cycle from the previous section, and some pay for an extra layer of it. Compilers versus Interpreters covers exactly where that extra layer comes from and what it costs.

## Why This Matters for Production Code.

Four everyday production facts follow directly from the loop:

CPU-bound has a literal meaning. When a profiler says your service is CPU-bound, it means the fetch-decode-execute loop is the bottleneck, not I O wait. Optimizing means reducing the number of instructions on the hot path, or making each one cheaper (better cache locality, fewer branches the CPU predicts wrong).

Interpreter overhead is real overhead. A Python interpreter is a C program running its own fetch-decode-execute-shaped loop on top of the hardware's: for every bytecode instruction in your dot pyc, it fetches, decodes, and executes a chunk of C that then does the real work. That's an extra layer of indirection your compiled Go service doesn't pay for, and it's the actual mechanism behind Python is slower than Go, not a vague reputation.

Compiled for the wrong architecture is a same-day production incident. A binary built for x86-64 contains x86-64 opcodes, and an ARM64 CPU's decode stage can't run them at all (the kernel refuses with exec format error). This is why multi-architecture container images exist, and why works on an Intel laptop, fails on the ARM build server is a machine-code problem wearing a container costume.

Branch-heavy code has a real, measurable cost. Modern CPUs guess which way an if will go before they know, so they can keep the pipeline full: a wrong guess means throwing away work. This is why the fast path should be the common path is engineering advice with a mechanism behind it, not superstition.

## Key Takeaways.

Machine code: The only language a CPU executes: a sequence of numeric opcodes, nothing more.

Instruction set architecture (ISA): The specific vocabulary of opcodes a CPU family understands: x86-64, ARM64, and RISC-V are genuinely different, not just different names.

Register: A tiny, extremely fast storage slot built into the CPU itself: where active work happens.

Fetch-decode-execute: The three-step loop, repeated billions of times a second, that is the entire mechanism of running a program.

Program counter: The register that always points at the next instruction to fetch.

CPU-bound: The fetch-decode-execute loop itself is the bottleneck, not waiting on I O.

Everything you write eventually becomes this: a long list of opcodes and a CPU that has no idea, and no need to know, whether they came from Python, Rust, or a Makefile. The next layer up the stack, the operating system deciding when your instructions get to run at all, is where that indifference starts to matter operationally.
