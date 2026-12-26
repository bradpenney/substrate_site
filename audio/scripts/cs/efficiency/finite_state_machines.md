---
title: "Finite State Machines (FSMs)"
---

Substrate. Computer Science, Languages and Parsing. Finite State Machines (FSMs).

[pause 1]

Authentication flows move users through states: unauthenticated to logging in, then authenticated, then session expired. TCP connections report their status in exactly the same shape, right in debugging output: LISTEN, SYN SENT, ESTABLISHED, CLOSE WAIT. Form validation that changes behavior based on whether input is empty, invalid, or valid is the same pattern again. All three are implementations of the same theoretical model.

This is that model.

A finite state machine (FSM) is a formal model of computation that describes any system which moves through a fixed set of states based on inputs. The formal version gives a precise vocabulary for designing state-dependent systems, and explains why regex engines, lexers, and network protocols work the way they do. This page builds the model from a light switch to its formal definition, then marks the boundary of what it can recognize, and ends with code.

Understanding FSMs requires computational thinking: decomposing systems into states, recognizing patterns in transitions, abstracting away implementation details, and designing algorithms to process inputs.

Learning Objectives.

By the end of this article, you'll be able to:

Define an FSM using the formal 5-tuple: states, alphabet, transition function, initial state, and accepting states. Design an FSM from a prose description of a system's behavior. Distinguish deterministic (DFA) from non-deterministic (NFA) finite automata and explain the tradeoffs.

Implement an FSM in code and explain why explicit state machines improve testability. Identify what FSMs cannot do, and why that boundary matters for regex and parsers.

## Where You Might Have Seen This.

FSMs appear throughout production software:

TCP: every connection moves through the states defined in the TCP specification. A server goes LISTEN, then SYN RECEIVED, then ESTABLISHED; the side that closes first goes ESTABLISHED, then FIN WAIT 1, then FIN WAIT 2, then TIME WAIT, then CLOSED, while the other side passes through CLOSE WAIT. ss dash T eh N shows each socket's current state.

Regex engines: a true regular expression is equivalent to an FSM. Automaton-based engines (Go's regexp, Rust's regex, RE2) simulate that machine and run in time linear in the input. Backtracking engines (Python re, JavaScript, Java, PHP, Ruby) explore alternatives one at a time, which supports extras like backreferences but can take exponential time on adversarial input. FSMs explain the difference.

Lexers: the first stage of most compilers and parsers breaks source text into tokens, and each token type (identifier, number, string literal) is recognized by a state machine. Authentication flows: unauthenticated, then authenticating, then authenticated, then expired, then locked is a classic FSM. Implementing it explicitly prevents bugs like how did a locked user end up in the authenticated state?

Game AI: enemies with patrol to alert, then attack, then retreat states; characters with idle to running, then jumping, then falling states. Other protocols: SMTP sessions, FTP, TLS handshakes, and WebSocket connections all define state machines for their lifecycle.

## What is a Finite State Machine?

A Finite State Machine is an abstract model of computation that:

Has a finite number of states (hence the name). Starts in an initial state. Transitions between states based on inputs. May have one or more accepting states (the input is valid if the machine ends in one).

There's no other memory and no arithmetic: only states and transitions.

In the figure: A light switch as a state machine: two states, Off and On. Pressing in Off moves to On; pressing in On moves back to Off. The machine starts in Off and remembers exactly one thing: which state it is in.

This is an FSM for a light switch: two states (On, Off), one input (press), deterministic behavior.

## Formal Definition.

For the mathematically inclined, an FSM is a 5-tuple (Q, Sigma, delta, q 0, F):

Q: Finite set of states.

Sigma: Finite alphabet (possible inputs).

delta: Transition function (state times input to state).

q 0: Initial state.

F: Set of accepting or final states.

The rest of this page works mostly with diagrams, which carry the same information.

## Example: Turnstile.

A classic FSM example is a subway turnstile:

In the figure: A turnstile with two states. In Locked, a coin moves to Unlocked and a push does nothing. In Unlocked, a push moves back to Locked and an extra coin is wasted. One run: starting Locked, the inputs coin, push, push, coin, coin, push visit Locked, Unlocked, Locked, Locked, Unlocked, Unlocked, Locked: the two pushes in a row behave differently because the state differs.

States: Locked, Unlocked.

Inputs: coin, push.

Behavior:

Start Locked. Insert coin to Unlocked. Push while Unlocked to Locked (you go through). Push while Locked to stays Locked (nothing happens). Insert coin while Unlocked, then stays Unlocked (no state change).

This is a complete specification of turnstile behavior. No ambiguity.

## Example: Validating Binary Numbers Divisible by 3.

A less obvious example: can a machine with a fixed number of states accept exactly the binary numbers divisible by 3, however long they are?

In the figure: A three-state machine that accepts binary numbers divisible by 3. Each state is the remainder of the bits read so far: S0 is remainder 0 and the accepting state, S1 remainder 1, S2 remainder 2. Reading bit b takes remainder r to (2r plus b) mod 3: S0 stays on 0 and goes to S1 on 1; S1 goes to S2 on 0 and back to S0 on 1; S2 goes to S1 on 0 and stays on 1. Reading 110, which is 6, visits S0, S1, S0, S0 and is accepted; reading 111, which is 7, ends in S1 and is rejected.

Formal Definition of this FSM:

Q equals S0, S1, S2. Sigma equals 0, 1. q 0 equals S0. F equals S0. delta is defined by the following table:

S0: Input '0', S0; Input '1', S1.

S1: Input '0', S2; Input '1', S0.

S2: Input '0', S1; Input '1', S2.

States represent remainders when dividing by 3:

S0 equals remainder 0 (divisible by 3!) S1 equals remainder 1. S2 equals remainder 2.

Trace through 110 (binary for 6):

Start at S0 (remainder 0). Read '1': move to S1 (1 mod 3 equals 1). Read '1': move to S0 (3 mod 3 equals 0). Read '0': stay at S0 (6 mod 3 equals 0). End at S0: accept, because 6 is divisible by 3.

A tip: Try It Yourself.

Trace 101 (binary for 5). Does it end in an accepting state?

What about 1001 (binary for 9)?

## Deterministic versus Non-Deterministic.

FSMs come in two flavors, which turn out to be equally powerful.

## Deterministic FSM (DFA).

Every state has exactly one transition for each input. Given a state and input, you always know where to go next.

## Non-Deterministic FSM (NFA).

A state might have:

Multiple transitions for the same input. Transitions on ε (epsilon), moving without consuming input. No transition for some inputs.

In the figure: An NFA with states S0, S1 and accepting S2. On a, S0 can stay in S0 or move to S1: two arrows with the same label. S1 moves to S2 on b. Reading aab, track the set of states it could be in: S0, then S0, S1, then S0, S1, then S2, which contains the accepting state, so aab is accepted. Each set is one state of an equivalent DFA: the subset construction.

From S0, reading 'a' could go to S0 or S1, which is what makes it non-deterministic.

NFAs and DFAs are equally powerful: the subset construction shown in the figure converts any NFA into an equivalent DFA, though an NFA with n states can need up to 2 to the n DFA states. NFAs are often easier to design and DFAs are faster to run, and the conversion lets a regex engine have both.

## FSMs and Regular Languages.

The exact set of problems FSMs can solve has a name, the regular languages, and it lines up with regular expressions.

## What's a Language in Computer Science?

A language is simply a set of valid strings. Examples:

All strings that start with 'a' and end with 'b'. All valid email addresses. All binary numbers divisible by 3. All strings with balanced parentheses.

## What Does Recognize Mean?

An FSM recognizes a language if it accepts exactly the strings in it (ending in an accepting state) and rejects every other string (ending in a non-accepting state). The FSM is a validator: give it a string, and it says whether the string belongs to the language.

## The Fundamental Equivalence.

FSMs recognize exactly the regular languages, the same languages described by regular expressions (Kleene's theorem, 1956). These three formalisms describe exactly the same class of languages:

FSM (DFA or NFA): State diagrams.

Regular Expression: Pattern syntax (a star b).

Regular Grammar: Production rules.

Practical meaning: If you can write a regex for something, you can build an FSM for it, and vice versa: they're two notations for the same thing. (This holds for regex in the formal sense; backreferences in Perl-style engines go beyond regular languages.)

## Examples: Regular versus Not Regular.

The boundary is easiest to see in examples:

Regular languages (FSM, Regex):

Strings with an even number of a's: regex the expression on the page. Strings ending with '.com': regex. star.com. Binary numbers divisible by 3: the FSM built earlier.

Not regular languages (FSM, Regex):

Same number of a's and b's: needs unbounded counting. Balanced parentheses: needs a stack to track nesting. a to the nb to the n (a run of a's followed by the same number of b's): needs unbounded counting.

## What FSMs Cannot Do.

FSMs have no memory beyond their current state. This means they can't:

Count without a bound (same number of a's and b's). Match nested structures (balanced parentheses). Remember arbitrary history.

Example: The Equal A's and B's Language.

The language L equals a to the nb to the n such that n is at least 0 is NOT regular. This notation means n a's followed by n b's, where n is any number 0 or greater:

When n equals 0: (empty string). When n equals 1: ab. When n equals 2: aabb. When n equals 3: aaabbb. When n equals 100: 100 a's followed by 100 b's.

Why FSMs Can't Handle This:

To validate these strings, you'd need to:

Count the a's: I saw 5 a's. Remember that count: I need to see exactly 5 b's. Count the b's and compare: 1, 2, 3, 4, 5, match!

FSMs can't do step 2. To remember any possible count, you'd need states like:

state 0 as, state 1 as, state 2 as, state 3 as, and so on, state 1000 as, and so on.

Here's what this impossible FSM would look like:

In the figure: A chain of states S0, S1, S2, S3, S4, each reached by reading one more a, labeled seen 0 a's through seen 4 a's, trailing off into dots. To match a to the n then b to the n, a machine would need one state per count, forever. A finite machine has a fixed number of states, so past that number it cannot tell counts apart.

But there are infinitely many possible counts, and FSMs must have a FINITE number of states. That's the fundamental limitation.

Contrast with divisible by 3: That FSM only needs 3 states (remainder 0, 1, or 2) because we track the remainder, not the actual count. The remainder is bounded (always 0, 1, or 2), while a count can grow without limit.

Languages that need this kind of counting or nesting (like balanced parentheses) need a more powerful model: an FSM with memory added, covered in Beyond FSMs below.

## Real-World FSMs.

Four FSMs from outside the classroom:

Traffic Light Controller.

A cycle with one input: the timer decides, nothing else.

Real traffic lights are more complex (handling multiple directions, pedestrian buttons, sensors), but the core is an FSM.

Video Game AI.

Enemy behavior in many games:

Each state is a behavior; each event is a reason to switch.

This creates believable behavior from simple rules, and every behavior can be traced to a state and an event.

TCP Connection.

Network protocols are often specified as FSMs:

TCP is specified as a state machine, and the kernel implements it as one.

(Simplified: the full diagram in RFC 9293 has eleven states.)

Lexical Analysis.

When a compiler reads source code, the first step is tokenizing: breaking the code into meaningful chunks called tokens.

Example: The code x equals 42 plus y gets broken into tokens:

x (identifier or variable name). equals (operator). 42 (number). plus (operator). y (identifier or variable name).

Compilers use FSMs to recognize different token types. Here are two, one for numbers and one for identifiers (variable and function names):

A tip: State Names.

The state names like InNumber and InIdentifier are descriptive labels that tell us what the FSM is currently doing:

InNumber equals currently in the middle of reading a number. InIdentifier equals currently in the middle of reading an identifier.

Just like Locked or Unlocked for a turnstile, these names help us understand what's happening in each state.

Recognizing Numbers:

A number is a run of digits; the token ends at the first character that is not one.

Recognizing Identifiers:

An identifier starts with a letter, then takes letters or digits until something else appears.

How it works:

See a digit (0-9) first to InNumber state, keep reading digits until hitting something else (space, operator, and so on) to emit a number token. See a letter (a-z, A-Z) first to InIdentifier state, keep reading letters or digits until hitting something else, then emit an identifier token.

Example trace for x42:

Start state. See 'x' (letter) to InIdentifier. See '4' (digit, allowed in identifiers), then stay InIdentifier. See '2' (digit) to stay InIdentifier. See space to done, emit identifier token x42.

This is how compilers turn source text into structured tokens for the parser.

## Why This Matters for Production Code.

FSMs are a practical design tool as well as a theoretical model.

Explicit state machines prevent impossible states. If you model an order's lifecycle as an FSM (pending to paid to shipped, then delivered, then refunded), you can enforce that a cancelled order can never become pending again. Without an explicit model, these invalid transitions sneak in as bugs.

FSMs are directly testable. A state machine has a finite, enumerable set of (state, input) pairs. You can write a test for every valid transition and every invalid one. Compare this to implicit state scattered across boolean flags (is Logged In, is Loading, has Error): n flags make 2 to the n combinations, most of them meaningless, and nothing stops the code from reaching one.

ReDoS attacks exploit backtracking. A regex is an NFA; a backtracking engine runs it by trying one path at a time, and some patterns give crafted input exponentially many paths to try. A backtracking regex caused Cloudflare's global outage in July 2019. The NFA view explains why caret open paren eh plus close paren plus dollar sign against aaaa, ab can hang a server: every way of splitting the a's among the groups is a separate path, and all of them fail. An engine that tracks the set of states instead (as in the NFA figure) never backtracks.

Lexers are FSMs. The first stage of most compilers, tokenization, uses FSMs to scan source code, which is why lexing takes a single pass in time linear in the length of the file.

## Beyond FSMs: Adding Memory.

FSMs hit a fundamental limitation: they can't count without bound or handle nested structures. More powerful models extend FSMs by adding memory. A pushdown automaton (PDA) adds a stack and recognizes the context-free languages, which include balanced parentheses and most programming-language syntax; a Turing machine adds an unbounded tape and can compute anything computable.

Memory: FSM, Current state only; Extended Models (PDA, Turing machine), State plus stack or tape.

Power: FSM, Regular languages; Extended Models (PDA, Turing machine), Context-free and beyond.

Recursion: FSM, No; Extended Models (PDA, Turing machine), Yes.

Nesting: FSM, Can't handle; Extended Models (PDA, Turing machine), Handles naturally.

Simplicity: FSM, Simpler; Extended Models (PDA, Turing machine), More powerful.

A parser is, in effect, a pushdown automaton: the stack is what lets it match each closing bracket to its opening one (How Parsers Work).

## Implementing an FSM.

FSMs translate directly into code. Here's the turnstile again:

The page has versions of this for Python, Class-Based, JavaScript, Class-Based, Go, Class-Based, Rust, Class-Based, Java, Class-Based, and C plus plus, Class-Based. This is the one for Python, Class-Based.

Note one. Initial state, turnstile starts locked.

Note two. Process an input event and transition to next state.

Note three. Check current state to determine which transitions are valid.

Note four. Transition from locked to unlocked when coin inserted.

Note five. Transition from unlocked to locked when pushed.

For FSMs with many states, a transition table (a dictionary or map keyed on state input) scales better than nested conditionals, because the logic stays data rather than code.

## Key Takeaways.

State: A configuration the machine can be in.

Transition: Rule for moving between states.

Initial State: Where computation begins.

Accepting State: Ending here means the input is accepted.

DFA: Deterministic: exactly one transition per state and input.

NFA: Non-deterministic: several transitions, or none, possible.

Pushdown automaton: An FSM plus a stack: recognizes nesting, which an FSM can't.

Regular Language: What FSMs can recognize.
