---
title: "How Parsers Work"
---

Substrate. Computer Science, Languages and Parsing. How Parsers Work.

[pause 1]

Every time you call json dot loads, yaml dot safe load, or JSON dot parse, a parser runs. Every time Python reports Indentation Error unexpected indent or Go says syntax error unexpected open brace, a parser has analyzed your code and found the exact point where it stopped making sense. Every SQL query you write is parsed before it touches a database.

Parsers are everywhere in a production stack, and every tool built on one is easier to use once the parser is understood.

Parsing is the process of analyzing text according to a formal grammar. It's how Python knows that print open paren hello close paren is valid but print hello isn't, how browsers turn HTML into a Document Object Model (DOM) tree, and how config files become data structures. This page follows text through the two stages, lexing and parsing, builds a working recursive descent parser, and then looks at ambiguity, parsing strategies, and the parsers in everyday tools.

Learning Objectives.

By the end of this article, you'll be able to:

Explain the two-phase pipeline: lexing (tokenizing raw text) then parsing (building a tree). Read a grammar rule and trace how a recursive descent parser uses it to process input. Distinguish a concrete syntax tree from an abstract syntax tree (AST). Implement a simple recursive descent parser for arithmetic expressions.

Explain how operator precedence is encoded in grammar structure rather than special-case logic.

## Where You Might Have Seen This.

Parsers run behind the scenes in everyday engineering work:

Language runtimes: Python, Go, Node.js, and the Java compiler all parse source code before anything runs. JSON and YAML: json dot loads, yaml dot safe load, JSON dot parse are all parser calls. SQL: every query goes through a parser before the query planner optimizes it. HTML and the DOM: browsers parse HTML into a tree structure; Beautiful Soup wraps a parser.

Template engines: Jinja2, Handlebars, and Go's text slash template all parse template syntax. Config formats: Docker Compose files, Kubernetes manifests, Terraform's HCL (HashiCorp Configuration Language), dot toml files. GraphQL: every incoming query is parsed, then validated against the schema.

Editors and IDEs: syntax highlighting, autocomplete, and linting all use parsers in real time.

## Why This Matters for Production Code.

Four parts of a production stack sit directly on a parser:

There are four to cover here: Language Runtimes, Config File Formats, Query Languages, and Security Boundaries.

First: Language Runtimes.

Every unexpected indent or unexpected token message comes from a parser. The line and column numbers pinpoint where the parser was in the input stream when it failed. Run python dash M ast your file dot py (Python 3.9 or more) to print the abstract syntax tree for any Python file, the structure CPython compiles to bytecode.

Knowing what the parser was doing is what makes those error messages readable.

Next: Config File Formats.

YAML, JSON, TOML, HCL, XML: every configuration format in an infrastructure stack is parsed on every deployment. Docker Compose files, Kubernetes manifests, and Terraform configurations all go through parsers before they do anything. When kubectl rejects a manifest with a YAML parsing error, the file has broken the grammar, and the error's line and column say where.

Next: Query Languages.

Every SQL query is parsed before it touches a database. The query planner that decides whether to use an index or a full table scan operates on the parsed AST. GraphQL servers parse every incoming query, then validate it against the schema. ORMs generate SQL strings that get parsed again on the database side.

The parse step also explains why parameterized queries are safer than string interpolation, covered in the next tab.

Last: Security Boundaries.

SQL injection, cross-site scripting (XSS), and template injection attacks all exploit the gap between what a developer thinks a parser will do with input and what it actually does. The parse boundary, where input turns from data into structure, is where these vulnerabilities live.

Parameterized queries work because they keep user input outside the parse boundary: the query is parsed first, and the values are bound afterward, as data. The OWASP SQL Injection Prevention Cheat Sheet makes this its first defense.

## Why Is Parsing Necessary?

To a computer, source code is just a string of characters, even something as simple as x equals 2 plus 3. Parsing is what gives it structure.

The Problem: Text is ambiguous and unstructured.

When you write 2 plus 3 star 4, you know multiplication happens first. But to a computer, it's just a string: 2 plus 3 star 4. How does it know:

What's an operator versus a number? Which operation happens first? Whether the syntax is valid? How to represent nested structures like F open paren G open paren X close paren close paren?

What Happens Without Parsing?

Imagine trying to execute code directly from text:

x equals 2 plus 3 star 4, Which plus or star do you do first? the expression on the page, Where does the condition end and the body begin? func open paren eh comma B close paren, How do you know func is a function call and a b are arguments?

Without a general method, every possible code pattern would need custom logic.

The Solution: Structured Representation.

Parsing transforms unstructured text into a tree structure that:

Validates syntax (Is this valid code?) Captures meaning (What operations are being done?) Shows relationships (Which operations happen first?) Enables execution (Now I can evaluate or compile this!)

Without parsing, you can't compile, execute, or even validate code. It's the bridge between human-readable text and computer-executable instructions.

## The Big Picture.

A compiler or interpreter processes source code in three stages:

In the figure: One line of code, x equals 2 plus 3 4, through all three stages. The lexer turns the characters into a flat list of tokens: IDENTIFIER x, EQUALS, NUMBER 2, PLUS, NUMBER 3, STAR, NUMBER 4. The parser turns the tokens into a tree: equals at the root with x and plus; plus with 2 and; with 3 and 4. Because sits deeper than plus, it is evaluated first, and the interpreter produces x equals 14.

The page has a table here of three stages. For each one, it gives the input, the output, and what it does.

An abstract syntax tree (AST) is a simplified tree of the code's structure, without punctuation and other syntax details; Parse Trees versus Abstract Syntax Trees below compares it with the full parse tree. This page covers the first two stages, lexing and parsing; Compilers versus Interpreters covers the third.

## Stage 1: Lexical Analysis (Lexing).

The lexer (or tokenizer) breaks raw text into meaningful chunks called tokens, turning a stream of characters into a stream of words.

## What Tokens Look Like.

For the expression total equals price star 2 plus tax:

IDENTIFIER: total.

EQUALS.

IDENTIFIER: price.

STAR.

NUMBER: 2.

PLUS: plus.

IDENTIFIER: tax.

The lexer doesn't understand grammar; it only recognizes patterns. Is this a number? A keyword? An operator? is all it asks.

## Lexer Implementation.

Lexers are typically implemented as finite state machines, with regular expressions defining the token patterns:

In the figure: The lexer as a state machine. From Start, a digit moves to In Number, which loops on digits and returns to Start on whitespace, emitting NUMBER. A letter moves to In Ident, which loops on letters and digits and returns to Start on whitespace, emitting IDENTIFIER. In Start, the operators plus, and equals emit PLUS, STAR and EQUALS, and whitespace is skipped.

In Python, a working lexer is a few lines around one regular expression:

Note one. One regular expression per token type; order matters when two patterns could match the same text.

Note two. Combine them into one alternation of named groups, so a single match finds the next token of any type.

Note three. Match at the current position only; the regex engine is the state machine from the figure.

Note four. lastgroup names the token type that matched; whitespace is recognized, then dropped.

This produces a list of tokens, where each token is a tuple of TOKEN TYPE VALUE: the pieces the parser works with.

## Stage 2: Parsing.

The parser takes tokens and builds a structured representation, usually a tree, according to the grammar rules.

## Why Trees?

A flat list of tokens doesn't capture the structure and relationships in code. Consider 2 plus 3 star 4:

As tokens: the expression on the page, just a flat sequence. As a tree: 3 star 4 sits deeper, so it happens first, and then 2 plus the result.

Trees naturally represent:

Operator precedence: Deeper operations execute first (star before plus). Hierarchical structure: Nested expressions, function calls, code blocks. Grammar rules: Each tree node represents a grammar rule being applied. Evaluation order: Walk the tree to know what to compute when.

Without a tree, which operation happens first? would need complex logic. The tree makes it plain: start at the leaves and work up to the root.

A tip: Connection to BNF.

BNF (Backus, Naur Form) is the standard notation for writing a grammar: a set of rules that formally describe valid syntax. The parser uses those rules to build the tree:

Each rule applied becomes a tree node: when the parser applies the expression on the page, it creates an expression node with two term children. Recursion in the grammar becomes recursion in the tree: nested expressions in code become nested nodes.

The grammar is the blueprint, the tree is the structure built from it, and the parser is what follows the plans. Extended BNF (EBNF) adds shorthand like star for repetition, used in the grammar below.

## A Recursive Descent Parser.

Recursive descent turns each grammar rule into one function. Here is the grammar for arithmetic, in the notation the rest of this page uses:

The page shows it.

Precedence lives in the nesting: expression is built from terms, and terms from factors, so star binds tighter than plus without any special-case logic. The parser mirrors the grammar line for line:

Note one. Every token is checked against what the grammar expects at this point; a mismatch is a syntax error.

Note two. the expression on the page: the loop handles a chain like 1 plus 2 dash 3, building the tree left to right.

Note three. term has the same shape one level down, which is what gives star and slash higher precedence.

Note four. factor is the base case: a number, or a parenthesized sub-expression.

Note five. The recursion: parentheses send the parser back to the top rule, which is how nesting of any depth works with a fixed set of functions.

The while loops are why the grammar is written with open paren dot dot dot close paren star instead of the left-recursive expression, then expression term: a recursive descent function for a left-recursive rule would call itself before consuming any token, and recurse forever.

## Parse Trees versus Abstract Syntax Trees.

Parse Tree (Concrete Syntax Tree): Shows every grammar rule applied.

Abstract Syntax Tree (AST): A simplified tree focused on meaning rather than syntax.

For 2 plus 3 star 4, using the grammar above:

The page shows it.

The AST is what most compilers actually work with. At the far end of the spectrum, Lisp-family languages such as Scheme write code as nested lists in prefix notation, the expression on the page, so the written code already is the tree: the parentheses mark every node, and no precedence rules are needed.

A tip: Why ASTs Drop Punctuation.

The AST above has no parentheses, commas, or semicolons, by design. Once the tree is built, punctuation has served its purpose: it told the parser how to group things.

What gets dropped:

Parentheses parentheses, the tree structure already shows grouping. Commas comma, already represented as multiple children. Semicolons semicolon, just statement separators, not meaningful after parsing. Keywords like then, do, the tree node type already captures the meaning.

What gets kept:

Operators plus, dash, star, needed to know which operation to perform. Literals 42, hello, the actual values. Identifiers x, foo, variable and function names.

The AST keeps only what's needed for execution or compilation. This makes it smaller and easier to work with than the full parse tree.

A tip: SQL Execution Plans: A Related Concept.

SQL execution plans are trees too. They're related to ASTs but different:

Parse Tree or AST (what parsers build):

Represents the syntactic structure of the code. Shows what the query means grammatically. Created during parsing (before execution).

Execution Plan (what query optimizers build):

Represents the execution strategy for running the query. Shows how to efficiently execute the query (which indexes, join order, and so on). Created after parsing, during query optimization.

The full pipeline is: the expression on the page.

Tuning a query by examining its execution plan means looking at a tree that comes after parsing: the optimized plan for executing the already-parsed query. Both are trees showing hierarchical operations, but the AST captures syntax while the execution plan captures runtime strategy.

## Grammar Ambiguity.

Some grammars are ambiguous: they allow more than one valid parse tree for the same input. This is a problem because the program's meaning becomes unclear.

## The Classic Example: Dangling Else.

Consider this grammar for if-statements:

The code is on the page.

Two valid parse trees exist:

Interpretation 1: The else belongs to the inner if:

The page shows it.

Interpretation 2: The else belongs to the outer if:

The page shows it.

Both are valid according to the grammar. This is the dangling else problem.

## How Languages Solve It.

Languages resolve it in one of three ways:

Convention: the else matches the nearest unmatched if (Interpretation 1). C, Java, and JavaScript do this, and braces open brace close brace let a programmer force the other reading. Make blocks unambiguous by layout: Python's indentation shows which if each else belongs to. Require closing keywords: Ada (end if), Ruby (end), and the shell (fi) close every if, so the question never arises.

## Why Ambiguity Matters for Parsing.

An ambiguous grammar is more than a theoretical flaw:

Parsers must make choices: When faced with ambiguity, the parser picks one interpretation (usually via precedence rules). Different parsers might choose differently: Without explicit rules, two implementations could parse the same code differently. Grammar design is crucial: Good language design avoids ambiguity through careful grammar construction.

Ambiguity is a property of the grammar, not the parser. A well-designed grammar eliminates ambiguity before parsing begins.

## Parsing Strategies.

Not all grammars are equally easy to parse, and different approaches have different trade-offs.

## Choosing Your Approach.

The choice turns on the grammar, the error messages needed, and who writes the parser.

Why Different Strategies?

Different parsing strategies exist because:

Grammar constraints: Some grammars are ambiguous or have features (like left-recursion) that break certain parsing approaches. Implementation complexity: Hand-written parsers need simplicity; generated parsers can be more complex. Error handling: Some strategies give better error messages than others.

Performance: Different strategies have different speed and memory characteristics. Parsing power: Some strategies can handle more complex grammars than others.

Which Strategy Should You Use?

Here are five situations and, for each one, the recommended strategy and why.

Writing by hand: recommended strategy, Top-down (Recursive Descent); why, Easy to understand, maps directly to grammar, good error messages.

Using a parser generator: recommended strategy, Bottom-up (LR or LALR) or PEG; why, Handles more grammars; the tool does the hard work.

Simple expressions: recommended strategy, Top-down; why, Quick to implement, sufficient for most expression grammars.

Production compilers: recommended strategy, Hand-written recursive descent; why, GCC, Clang, javac, Go, and Rust all use one, for control over error messages and recovery.

Learning: recommended strategy, Top-down; why, Easier to understand and trace.

For most projects: start with recursive descent (top-down) because it's intuitive. Only reach for more powerful strategies when you hit limitations.

Top-down (LL) parsers start with the goal (such as program) and work down to terminals. Recursive descent is the most common variant, with each grammar rule becoming a function, as in the parser above. It's intuitive, easy to debug, and produces clear error messages, which is why GCC moved its C and C plus plus front ends from a Bison-generated parser to hand-written recursive descent in the mid-2000s. CPython is the notable exception that uses a generator: since Python 3.9 its parser is generated from a PEG (parsing expression grammar), PEP 617.

Bottom-up (LR) parsers start with terminals and work up, deferring decisions until more context is available. They handle a larger class of grammars (including left-recursive rules) but are impractical to write by hand. Parser generators like YACC and GNU Bison build the tables automatically; PostgreSQL's SQL parser is a Bison grammar.

## Working with Parse Trees.

Once a parse tree or AST exists, something has to use it: evaluate it, compile it, or analyze it.

## Evaluating the AST.

Walking the AST computes the result, with the same recursion the parser used to build it:

Python.

Note one. Recursively evaluate an AST node and return its computed value.

Note two. Base case: if it's a number node, return its value.

Note three. If it's a binary operation, evaluate both operands and apply the operator.

Note four. Unpack the operator and operands from the tuple.

Note five. Recursively evaluate left and right subtrees first.

Note six. Apply the operator to the evaluated operands.

This tree-walking interpreter is the simplest approach. Real interpreters might:

Compile the AST to bytecode. Optimize the tree before execution. Generate machine code.

## Error Handling.

Good parsers give helpful error messages, which means consume should say where it failed. With line and column numbers recorded during lexing (Challenge 3 below), it can:

Note one. Check if we've run out of tokens unexpectedly.

Note two. Validate that the token type matches what we expected.

Note three. Provide location information (line and column) for better error messages.

More sophisticated parsers can:

Recover from errors and continue parsing. Suggest corrections (Did you mean,?) Highlight the exact location of the problem.

## Parser Generators.

For a new format or a domain-specific language (DSL), a parser generator often saves writing the parser by hand:

ANTLR: language, Java, Python, and so on; grammar style, EBNF-like.

PLY: language, Python; grammar style, YACC-like (archived in 2025; no longer maintained).

Lark: language, Python; grammar style, EBNF.

Peggy (formerly PEG.js): language, JavaScript; grammar style, PEG.

GNU Bison: language, C or C plus plus; grammar style, YACC.

You write the grammar, the tool generates the parser code. Parser generators make this pattern practical for complex grammars.

Example with Lark (Python):

Note one. Define grammar using EBNF-like syntax as a multi-line raw string (R), so Python leaves the backslash in d alone.

Note two. Entry point of the grammar: the input must be one expression.

Note three. Expression handles lowest precedence: addition and subtraction. The exclamation mark keeps the operators in the tree; without it, Lark drops unnamed tokens, and 2 plus 3 and 2 dash 3 give the same tree.

Note four. Term handles higher precedence: multiplication and division.

Note five. Factor handles highest precedence: numbers and parenthesized expressions.

Note six. Define what a NUMBER token looks like using regex.

Note seven. Ignore whitespace in the input.

Note eight. Create parser from grammar, Lark generates all parsing code automatically.

## Real-World Parsing.

Three parsers in everyday use, from easiest to hardest:

There are three to cover here: JSON Parser, HTML Parser, and Programming Language Parsers.

First: JSON Parser.

JSON is simple enough to parse by hand. Its grammar, abridged:

The page shows it.

Most languages have built-in JSON parsers because it's so common. The grammar is small, needs only one token of lookahead, and is recursive (value contains object, which contains value), so a hand-written recursive descent parser fits it exactly. That recursion is also why JSON isn't a regular language: no regex can validate arbitrarily nested JSON.

Next: HTML Parser.

HTML is messy, and browsers are required to handle malformed HTML. Real HTML parsers use elaborate error recovery:

The code is on the page.

Invalid, but every browser renders it the same way, because the HTML standard specifies exactly how to recover from misnested tags (the adoption agency algorithm).

Why HTML parsing is hard:

Browsers must handle broken HTML (unclosed tags, misnested elements). Contextual parsing rules (what's valid inside script differs from div). Historical quirks mode for backward compatibility.

Last: Programming Language Parsers.

Modern language parsers go well beyond accept-or-reject:

Error recovery: syntax highlighting and autocomplete keep working on incomplete or invalid code. Incremental parsing: re-parsing on each edit updates only the changed parts of the tree (Tree-sitter, used by many editors, is built around this). Fault-tolerant modes: half-typed code still produces a usable tree for real-time feedback.

## Key Takeaways.

Here are six concepts and, for each one, what it does.

Lexer: Breaks text into tokens.

Parser: Builds tree from tokens.

Token: Meaningful chunk (keyword, number, operator).

AST: Tree representing program structure.

Recursive Descent: Each grammar rule equals one function.

Precedence: Handled by grammar structure (nesting depth).
