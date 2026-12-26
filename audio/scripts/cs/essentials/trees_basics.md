---
title: "Trees: The Data Structure Behind Your File System, JSON, and Database Indexes"
---

Substrate. Computer Science, Recursion and Data Structures. Trees: The Data Structure Behind Your File System, JSON, and Database Indexes.

[pause 1]

Your file system navigates to a deeply nested directory in milliseconds. Your database index finds a single row among millions in a handful of comparisons. Your syntax highlighter understands arbitrarily nested function calls. Behind all three is the same data structure: a tree.

This is the CS theory behind tools most engineers use daily.

Trees are one of the most fundamental data structures in computer science, and the formal theory explains why so many tools in a typical stack are designed the way they are. This page defines a tree, narrows it to binary trees and binary search trees (where the O of log n comes from), connects them to production systems, and ends with the three ways to walk one.

Learning Objectives.

By the end of this article, you'll be able to:

Define a tree formally using nodes, edges, parent-child relationships, and the root. Explain why binary search trees deliver O of log n search and what breaks that guarantee. Identify where trees appear in your daily work: file systems, JSON, DOM, database indexes, Git. Reason about tree height and its relationship to time complexity.

Explain pre-order, in-order, and post-order traversal and identify which produces sorted output on a BST.

## Where You Might Have Seen This.

Trees show up everywhere in production systems:

File systems: every directory is a node, every subdirectory a child. The path slash home slash user slash documents slash report dot pdf is a walk from the root to a leaf (hard links and symlinks can bend the shape, but the directory hierarchy is a tree). JSON and XML: hierarchical data is a tree. Every nested object is a subtree; every scalar value (string, number, boolean) is a leaf.

The DOM (Document Object Model): when a browser parses HTML, it builds a tree. query Selector All is a tree traversal. Database indexes: B-trees, multi-way balanced search trees, are the default index type in PostgreSQL (CREATE INDEX builds one unless told otherwise), MySQL's InnoDB, and SQLite. This is why indexed queries are fast and full table scans are slow.

Compilers and interpreters: when Python or Go parses source code, it builds an abstract syntax tree (AST). Every function call, condition, and expression is a node.

One near-miss is worth knowing: Git history is not a tree. A merge commit has two parents, which breaks the one-parent rule below, so history is a directed acyclic graph (DAG). The files inside a single commit, though, are stored as a tree.

## What is a Tree?

A tree is a hierarchical data structure where each node has:

A value (data it stores). Zero or more children (nodes directly below it). Exactly one parent (except the root, which has none).

In the figure: A tree with a root at depth 0, two children at depth 1, and four leaves at depth 2. Every node has exactly one parent except the root, and the leaves have no children. One child and everything below it is outlined as a subtree.

Key terminology:

Root: The topmost node (no parent).

Leaf: A node with no children.

Parent: A node with children.

Child: A node with a parent.

Sibling: Nodes sharing the same parent.

Depth: Number of edges from root to a node.

Height: Maximum depth in the tree.

## Binary Trees.

A binary tree is a tree where each node has at most two children, called left and right.

That constraint turns out to be surprisingly powerful, because at each level of a binary tree the maximum number of nodes doubles:

0 (root): Max Nodes, 1; Cumulative Total, 1.

1: Max Nodes, 2; Cumulative Total, 3.

2: Max Nodes, 4; Cumulative Total, 7.

3: Max Nodes, 8; Cumulative Total, 15.

n: Max Nodes, 2 to the n; Cumulative Total, 2 to the n plus 1 minus 1.

A binary tree of depth 20 can hold over one million nodes. A binary tree of depth 30 can hold over one billion. This exponential growth is what makes binary trees so powerful for representing choices, decisions, and searchable data.

## Formal Definition.

A binary tree is either:

Empty (no nodes), or. A root node with a left subtree and right subtree, each of which is itself a binary tree.

This recursive definition mirrors how binary tree algorithms work: operations on trees almost always operate recursively on subtrees (see Recursion).

## Implementing a Tree Node.

The formal definition maps directly to code. A node holds a value and optional references to its left and right children:

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Optional Tree Node uses a forward reference (string) because the class refers to itself.

Notice the pattern across all six languages: a node holds a value and two nullable references to other nodes of the same type. That self-referential structure directly encodes the recursive definition above.

## Binary Search Trees.

A binary search tree (BST) adds one ordering rule to a binary tree, at every node:

The left subtree contains only values less than the node. The right subtree contains only values greater than the node.

In the figure: A binary search tree with root 50, children 30 and 70, and leaves 20, 40, 60 and 80. At every node, smaller values are on the left and larger on the right. Searching for 40: 40 is less than 50, go left; 40 is greater than 30, go right; found 40 in 3 comparisons. The whole right subtree, 70, 60 and 80, is never looked at.

This structure enables logarithmic search time. To find 40:

Start at 50 to 40 50, go left. At 30 to 40 30, go right. Found 40.

Only 3 comparisons to find a value in a 7-node tree. For a balanced BST with 1,000,000 nodes, you need at most 20 comparisons, because log base 2 of (1,000,000) is about 20. Double the data to 2 million? You need 21 comparisons. This is O of log n in action.

This is exactly what Big-O Notation is describing when it talks about O of log n algorithms. The guarantee depends on balance: insert already-sorted values into a plain BST and every node goes to the right, producing a chain with O of n search. Self-balancing variants (red-black trees, AVL trees) and B-trees exist to prevent exactly that.

## Why This Matters for Production Code.

Four production systems lean on trees directly:

Database Indexes.

When you add an index to a database column, the database engine builds a tree structure over that column's values. Queries that filter on that column traverse the tree instead of scanning every row.

That's why SELECT star FROM users WHERE id equals 42 on an indexed column is nearly instant even with 10 million rows: it's an O of log n tree traversal, not an O of n sequential scan. A B-tree node holds hundreds of keys rather than two, so a 10-million-row index is only three or four levels deep, and each level is one page read. EXPLAIN shows whether a query uses an index (tree) or does a full scan (linear).

Parsing Hierarchical Data.

Every time you call json dot loads or JSON dot parse, the parser builds a tree in memory. The nested structure of JSON maps directly to tree nodes, objects and arrays are interior nodes, strings and numbers are leaves.

When you write the expression on the page, you're traversing that tree. Deep nesting is a traversal-depth concern as well as a style concern: Python's json module, for example, raises Recursion Error on input nested deeper than the recursion limit.

File System Operations.

Recursive directory operations (find, os dot walk, glob) are tree traversals. Understanding tree depth and branching factor helps you predict performance. A deeply nested directory structure with thousands of files isn't just untidy; it has measurable traversal costs.

Compilers and Syntax.

A language runtime parses source code into an AST before executing it. Every if statement, function call, and expression becomes a tree node. Syntax errors can name a line and column because the parser tracks each token's position, and knows which token it was trying to fit into the tree when construction failed.

See How Parsers Work for the full story.

## Real-World Applications.

The same shape turns up well beyond databases:

File Systems.

Directory hierarchies are trees:

Each directory is a node. cd is a tree traversal. find is a depth-first search. ls dash capital R is a full tree traversal.

Expression Trees.

Compilers represent code as trees. The expression 2 plus 3 star 4 becomes:

The shape of the tree is the order of evaluation.

Post-order traversal evaluates children before parents, which naturally enforces operator precedence: 3 star 4 evaluates first because it's deeper in the tree.

Decision Trees.

Machine learning models use binary trees where each node tests a feature and each leaf gives a classification. A depth-20 decision tree can model over a million distinct paths through data, all from a series of yes or no questions.

Compression.

Huffman coding builds a binary tree where frequent symbols get shorter paths (fewer bits) and rare symbols get longer ones. It's one stage of the DEFLATE compression in ZIP and gzip, and the entropy-coding stage of baseline JPEG: common symbols travel fewer tree edges.

A tip: The 20 Questions Insight.

The classic 20 Questions game is a binary tree of depth 20. With 20 yes or no questions, you can distinguish among 2 to the 20 equals 1,048,576 possible answers. This exponential relationship between depth and distinguishable values is the fundamental insight behind binary search, Huffman encoding, and decision trees.

## Tree Traversals.

Trees don't have a natural next element order like arrays do, so you choose a traversal strategy. The three classic depth-first traversal orders differ only in when you visit the current node relative to its subtrees.

Given this tree:

In the figure: A binary search tree with root 4, children 2 and 6, and leaves 1, 3, 5 and 7, walked three ways. Pre-order, root then left then right: 4, 2, 1, 3, 6, 5, 7. In-order, left then root then right: 1, 2, 3, 4, 5, 6, 7. Post-order, left then right then root: 1, 3, 2, 5, 7, 6, 4. In-order on a BST comes out sorted.

The page has a table here, comparing order, rule, output, and use case.

In-order is the one to burn into memory: on a BST it always produces sorted output, the direct consequence of the left-less-than-right invariant.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. Root, then Left, then Right: parent before children.

Note two. Left, then Root, then Right: in-order on a BST yields sorted output.

Note three. Left, then Right, then Root: children before parent.

## Key Takeaways.

Tree: Hierarchical structure: JSON, DOM, file systems, ASTs.

Binary tree: Each node has at most 2 children; depth n holds 2 to the n leaf values.

Binary search tree: Left parent right; enables O of log n search.

O of log n: Doubling the data adds only one more step.

Database index: A B-tree over a column: why indexed queries don't scan every row.

AST: How your compiler understands code structure.

In-order traversal: Visits left to root, then right; always yields sorted output on a BST.

Pre or Post-order: Pre-order: parents before children (serialization). Post-order: children before parent (evaluation).
