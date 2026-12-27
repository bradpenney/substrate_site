---
title: "x86, ARM, and RISC-V: Why Your CPU's Instruction Set Isn't a Detail"
---

Substrate. Computer Science, The Machine. x86, ARM, and RISC-V: Why Your CPU's Instruction Set Isn't a Detail.

[pause 1]

The download page for an editor or a database client usually offers several files: macOS (Apple Silicon), macOS (Intel), Windows, Linux (x86 64), Linux (ARM64). It's the same program each time, built separately for each kind of processor.

The differences come from decisions chip designers made decades apart, and they still affect production: which container images run in CI, which server instances you can choose, and what they cost. What Actually Happens When Your Code Runs established that every program eventually becomes opcodes for one specific instruction set architecture (ISA). This page compares the two design philosophies (complex instruction set computer, or CISC, and reduced instruction set computer, or RISC) and the three major ISAs that embody them, disassembles one function on all three, weighs how much the ISA really matters for power, and ends with what it means for multi-architecture container images.

## Where You Might Have Seen This.

The instruction set surfaces in more places than download menus:

That download menu itself: one program, five files, because there's no such thing as a single set of opcodes that runs on every architecture. exec format error running a container built for the wrong architecture. The kernel tried to execute opcodes its CPU doesn't have. docker buildx build dash dash platform linux slash amd64linux slash arm64: building the same source twice, into two genuinely different sets of machine instructions.

AWS Graviton, Google Axion, Azure Cobalt: cloud providers' own ARM-based server chips, sold specifically on a price-performance advantage. Phones and tablets: almost all run ARM chips, an architecture first designed in the mid-1980s, with low power as a design goal from the start.

## Two Philosophies for the Same Job.

x86-64 (what almost every laptop, desktop, and traditional cloud server runs) is a CISC design. Its instructions are variable-length (anywhere from 1 to 15 bytes) and individually powerful: a single x86 instruction can read from memory, perform arithmetic, and write the result back to memory, all in one opcode, with several different addressing modes for how it locates that memory.

ARM (and, differently, RISC-V) are RISC designs. Instructions are fixed-length (always 32 bits in 64-bit ARM; 32 bits in base RISC-V, with an optional 16-bit compressed form for common instructions) and deliberately simple: a load or store architecture, where only dedicated load or store instructions ever touch memory at all, and every arithmetic instruction operates purely on registers.

In the figure: The same job, a equals a plus b with both values in memory, on two architectures. x86-64, a CISC design, takes 2 instructions: mov rax, (b) loads b, then add (a), rax reads a, adds and writes a back, because arithmetic may read and write memory; even so it needs the load first, since no x86 instruction takes two memory operands. ARM64, a RISC design, takes 4: ldr x0, (a) and ldr x1, (b) load the values, add x0, x0, x1 works on registers only, and str x0, (a) stores the result; only load and store touch memory, and every instruction is a fixed 4 bytes. Addresses are written symbolically.

Same job, same result, genuinely different instructions underneath, not just different names for the same opcodes.

## Seeing It Happen.

The clearest demonstration is one trivial function, compiled for all three ISAs by each language that produces native code at build time (outputs below are from Go 1.27, Rust 1.92, and GCC 16):

There are three to cover here: Go, Rust, and C plus plus.

First: Go.

Unlike Python or JavaScript, Go compiles straight to native machine code, so this has to happen three times. (slash slash go noinline keeps the compiler from inlining add into main, which would leave nothing to disassemble; a main package won't build without main.)

Same go build, one environment variable, three genuinely different binaries: exactly what a multi-platform container build automates. (Addresses vary between Go versions.) All three converge on the same shape here, one register-to-register add and one ret, because Go passes arguments in registers on all three; the function is trivial enough that the architecture barely shows through until the C plus plus tab, where -O0 stops smoothing it over.

Next: Rust.

Without this, Rust mangles the symbol into something like ZN3add3add17h, E to support overloading and generics. no mangle keeps the symbol readable as plain add in the disassembly below; it changes nothing about the generated instructions.

Also compiled ahead of time, also needs a build per target. dash dash emit obj skips linking entirely, since disassembling one function doesn't need a runnable binary, and that sidesteps needing a cross-linker for each target (each target is added once with rustup target add):

The code is on the page.

Optimized Rust collapses to almost nothing on all three: one add-family instruction and a return. RISC-V and ARM64 land on nearly the same shape; x86-64's lea trick is the odd one out, folding the addition into an address calculation. RISC-V's version here is only 2 bytes per instruction, not 4, because real-world RV64GC toolchains default to the compressed extension, which packs common instructions into 16 bits. The next tab turns compression off deliberately, to compare RISC-V against ARM64's always-4-bytes rule on equal footing.

Last: C plus plus.

Compiled straight to native machine code, same as Go and Rust. The same three-target story:

-march equals rv64g deliberately excludes the compressed extension (the C in RV64GC), so every instruction below is a full 4 bytes: the fair comparison against ARM64's fixed-length rule. The Rust tab above showed what the same function looks like with compression on, which is the more common real-world default.

Twenty bytes across 9 instructions, of three different lengths: push is one byte, add edx eax two, the expression on the page three. The CISC-style mov freely reads and writes memory at dash 0x4 open paren percent rbp close paren directly; nothing here is dedicated purely to load or store.

Every instruction exactly 4 bytes: fixed-length, always. w0/w1 get explicitly str'd to the stack and ldr'd back before the add itself: the load or store discipline, spelled out as separate steps. (The symbol is the C plus plus-mangled Z3addii, add, taking two ints, rather than plain add: unlike the Rust tab, this one has no extern C telling the compiler to skip mangling. objdump dash D C would demangle it.)

RISC-V shares ARM64's discipline (explicit stack spills, explicit reloads, add or addw only ever touching registers, never memory directly), but its -O0 output here is noticeably longer: a real frame pointer (s0) saved and restored alongside the return address, and an extra sext dot w to sign-extend the 32-bit result before it's usable as a 64-bit value. Same RISC philosophy, a chattier compiler at this specific optimization level. x86-64 is still the one that looks fundamentally different, because it's the only CISC design of the three.

A tip: Where Are Python, JavaScript, and Java?

Not shown above on purpose. None of them normally produce architecture-specific machine code from source at build time: they compile to bytecode for their own virtual machine first (CPython's bytecode, V8's, the JVM's), and that bytecode is the same whether it ends up running on x86-64, ARM64, or RISC-V. The step that eventually gets them to real machine code (a JIT compiler, at runtime) is covered in Compilers versus Interpreters. The architecture still matters to them in two places: the interpreter or VM itself is a native binary built per ISA, and so are compiled extensions, which is why pip downloads separate wheels for x86 64 and aarch64 and why an image's Python dependencies must match its platform.

## Why Fixed-Length, Simple Instructions Win on Power.

A CPU has to decode every instruction before executing it: work the fetch-decode-execute cycle does billions of times a second. The two designs pay a very different price for that.

There are two to cover here.

First: x86-64 (Variable-Length Decode).

Variable-length x86 instructions mean the decoder doesn't know where the next instruction starts until it has worked out the length of the current one, so decoding several at once takes extra circuitry. Modern x86 chips spend real silicon on a stage that translates these instructions into simpler internal micro-ops, and add a micro-op cache so hot loops skip decoding altogether.

Second: ARM and RISC-V (Fixed-Length Decode).

Fixed-length instructions sidestep that: the decoder always knows exactly where the next instruction starts, so several instructions can be decoded in parallel with simpler circuitry. Simpler decode logic means fewer transistors switching per instruction, so less power drawn.

A tip: How Much Credit Does the ISA Actually Deserve?

Less than the reputation suggests. Measurements on AMD's Zen 2 found that the whole fetch-and-decode path used only about 4 to 10 percent of core power even with the micro-op cache disabled, and less in normal operation (Chips and Cheese); high-end ARM cores have adopted micro-op caches too. Most of a chip's efficiency comes from choices outside the ISA: what it was designed for (phone chips are built around low power from the start, and aggressively switch off idle parts), the manufacturing process node, and how much is integrated onto one system-on-chip (SoC) with memory close by, as in Apple Silicon. The ISA is a real but modest factor; the design target and implementation decide most of the outcome.

## RISC-V: The Open Standard Among RISC Designs.

RISC-V is an open standard: the specification is public, and anyone can design a chip that implements it without paying a license fee. ARM is something else: a separate, independently designed RISC instruction set, not a version of RISC-V and not built on it. The differences are mostly about governance:

Governed by: for ARM, Arm, a company; for RISC-V, RISC-V International, an open standards body.

License fee: for ARM, Yes: chip makers license designs or the architecture; for RISC-V, None.

Who can implement it: for ARM, Licensees only; for RISC-V, Anyone.

Extensibility: for ARM, Controlled by Arm (custom instructions only on some cores); for RISC-V, Modular: base ISA plus optional standardized extensions, and room for custom ones.

x86-64, ARM, and RISC-V are three separate, mutually incompatible instruction sets, as the disassembly tabs showed. What RISC-V changes is less the design than who's allowed to build one, and that combination (free and modular) is why it has spread first where a license fee or x86's legacy weighs most: microcontrollers (Espressif's ESP32-C3, for example, is a RISC-V chip), small control cores embedded inside larger chips, and custom accelerators. RISC-V servers and laptops exist but are still early.

## Why This Matters for Production Code.

The ISA shows up in production in four places:

Works on an Apple Silicon Mac, fails in x86 CI is an architecture bug, not a container bug. An image built for linux slash arm64 contains ARM64 opcodes; an x86-64 runner's CPU can't execute them, and exec format error is the honest, correct response, not a flaky pipeline. Multi-arch images are a build-time decision, not a runtime one. podman build dash dash platform linux slash amd64linux slash arm64 dash dash manifest myimage tag dot followed by podman manifest push myimage tag, or the expression on the page, builds the same source for both and publishes them under one manifest list (an OCI image index), which lets each machine's pull transparently fetch its own architecture's image.

ARM server instances like AWS Graviton often cost less for the same throughput, for reasons that are partly the ISA and mostly business and design: the provider designs the chip itself for its own data centers (no third-party chip margin), and the chips favor many cores at modest power. The catch is software: anything relying on x86-specific instructions (some SIMD-heavy numerical code, dependencies shipped only as x86 binaries) needs testing, not just a rebuild.

Cross-compiling generates a genuinely different program, not a translation. GOARCH equals arm64 go build doesn't convert an x86 binary: the compiler emits ARM64 opcodes from the source directly, the same as building for x86-64 does, just targeting the other ISA from the start.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

CISC (x86-64): Variable-length, powerful instructions; can touch memory and do arithmetic in one instruction.

RISC (ARM, RISC-V): Fixed-length, simple instructions; only dedicated load or store instructions touch memory.

Why RISC saves power: Simpler, parallel-friendly decode logic: no dedicated stage to untangle variable-length instructions.

RISC-V: RISC philosophy, but an open, royalty-free, modular standard: not owned by one company.

ISA versus implementation: Decode is a modest share of power; design target, process node, and SoC integration matter more.

Manifest list (OCI image index): One tag, multiple architecture-specific images underneath, resolved automatically on pull.

The instruction set a program compiles to is a real design decision, with consequences for cost, portability, and whether a container even runs where it's scheduled. Download menus and multi-arch manifests both trace back to choices that different chip designers made decades apart.
