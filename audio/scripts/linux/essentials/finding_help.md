---
title: "Finding Help"
---

Substrate. Linux, The Command Line. Finding Help.

[pause 1]

Runbooks and incident notes are full of commands that someone used once, and flags nobody remembers. The fastest answer is usually already on the server: nearly every installed command carries its own documentation, readable over SSH, with no browser and no internet connection, and written for the exact version installed.

Fast lookups come from a habit, not a memory: start with the smallest source that can answer the question, and move to a bigger one only when it can't. This article goes through those sources from smallest to largest, then covers searching when you don't know the command's name, and where to go when the built-in help runs out.

## Where You Might Have Seen This.

command slash in Windows cmd dot exe is the counterpart of dash dash help, and PowerShell's Get-Help is the counterpart of man: a full reference page for one command, with Get-Help -Examples playing the part of tldr. Get-Help with a keyword in place of a command name, which searches the help topics, works like man dash K.

One difference to expect: many server images, including container images and Ubuntu's minimized cloud images, leave out the man pages to save space. On those, man has nothing to show even for installed commands (Ubuntu's minimized images say so and name the unminimize command that restores them), and dash dash help or the online copies at man7.org fill the gap.

## Choosing Your Source.

Each help source answers a different size of question, so the choice comes down to how much you need:

In the figure: A decision fan for getting help, by how much you need. A one-line summary: whatis. The flags, quickly: dash dash help. Worked examples: tldr. Everything: man, the complete reference. You don't know the command's name: man dash K with a keyword, the same as apropos.

## The Tools.

The four cards run from the quickest lookup to the most complete:

--help, Fastest Flag Reference.

Why it matters: when you know the command but not the flag, dash dash help is the fastest lookup. It prints a summary of the options straight to the terminal, with no pager to navigate.

Key insight: dash dash help output is meant to be scanned for the flag you need, not read top to bottom. Some tools accept only dash H, but don't try dash H blindly: for many commands it's an ordinary option (df dash H and ls dash H mean human-readable sizes, grep dash H hides file names), so it runs the command instead of describing it. Bash's own builtins, such as cd and read, are documented by help cd.

Filter for the flag you need. dash E tells grep that the next argument is the pattern, even though it starts with a dash.

Page through it.

whatis, One-Line Summaries.

Why it matters: whatis prints the one-line description of a command from its man page: enough to know what an unfamiliar command does before you run it.

Key insight: when whatis shows several results, as for passwd, the text in parentheses is the man page section: 1 is user commands, 5 is file formats, and a suffix such as ossl marks a page from a particular package, here OpenSSL. Man Page Sections below shows how to open the one you want.

man, Complete Documentation.

Why it matters: a man page (short for manual page) is the full reference for a command: every option, the edge cases, and the files it uses. It's installed with the command, so it describes the version you actually have.

Man 5 passwd. Section 5: the slash etc slash passwd file format.

Man hier. The filesystem layout, covered in Filesystem Hierarchy.

Key insight: a man page is long because it's complete, and reading one from the top is the slow way to use it. Reading Man Pages Effectively covers the fast way.

tldr, Practical Examples First.

Why it matters: tldr (from too long; didn't read) shows a handful of worked examples for a command, written and reviewed by the community project tldr-pages. For a command you use occasionally, an example is often quicker to adapt than a list of options.

tldr usually isn't installed by default. It's packaged for both families:

Sudo dnf install tldr. Fedora; on RHEL and its rebuilds it comes from EPEL (Extra Packages for Enterprise Linux), a repository that has to be enabled first.

Sudo apt install tldr. Debian and Ubuntu.

Tldr dash dash update. Download the example pages.

Key insight: the examples are a starting point, not the whole story. They show common uses and skip the options and caveats a man page covers, so check the man page before relying on an example in a script.

## Reading Man Pages Effectively.

A man page is a reference document: look things up in it, the way you'd use a dictionary, instead of reading it from the top. That takes three skills: knowing its layout, reading its usage summary, and searching inside it.

## The Structure of a Man Page.

Man pages share a common set of headings, in roughly the same order. Open one to follow along:

Man tar.

Not every page has every heading; EXAMPLES in particular is missing from many.

NAME: What It Contains, Command name and one-line description; When to Read It, Confirm you have the right page.

SYNOPSIS: What It Contains, All usage patterns in compact notation; When to Read It, Find the pattern matching your use case.

DESCRIPTION: What It Contains, What the command does, detailed; When to Read It, When you need to understand behavior.

OPTIONS: What It Contains, Every flag explained; When to Read It, When you know the flag name.

EXAMPLES: What It Contains, Real usage examples; When to Read It, The fastest path to an answer, when the page has them.

FILES: What It Contains, Configuration files and paths; When to Read It, When you need to find related files.

SEE ALSO: What It Contains, Related commands; When to Read It, When this isn't quite what you needed.

## Reading the SYNOPSIS.

The SYNOPSIS packs every way of calling the command into a few lines, using a compact notation:

-H, square brackets mark something optional. dot dot dot, the item before it can be repeated. starting-point, a word in plain or italic type is a placeholder for a value you supply; outside square brackets, it's required. pipe, choose one of the items it separates (when present).

In this example everything is in brackets: find with no arguments at all is valid, and searches the current directory. Scan the SYNOPSIS for the overall shape (what's required, what's optional, what order things go in) before reading the options.

## Navigating Inside man.

man displays pages in a pager, usually less, and these are its keys:

The fastest workflow: open the page, press slash and type the flag or topic, press n to step through the matches, and press q when done.

The search is a regular expression. slash -exec also stops at every passing mention of dash exec in other options' descriptions; caret star -exec matches only where a line starts with it, after the indentation, which is where the option itself is described.

## Man Page Sections.

The manual is divided into numbered sections, and the same name can appear in more than one with different meanings:

1: User commands (ls, grep, find).

2: System calls (read, write, fork).

3: Library functions (C standard library).

4: Device files (slash dev slash null, slash dev slash sda).

5: File formats (slash etc slash passwd, slash etc slash fstab).

6: Games.

7: Miscellaneous (regex, signal, man conventions).

8: System administration (mount, iptables, useradd).

Man passwd. With no section, man opens the first match in its search order, which puts the commands in sections 1 and 8 first: here, the passwd command.

Man 5 passwd. Section 5: the slash etc slash passwd file format.

Man 8 useradd. Section 8: the useradd administration command. man useradd finds it without the number, because only one section has a page by that name.

A reference like passwd 5 in documentation means the passwd page in section 5. man dash eh passwd opens every page with that name, one after another.

## Searching When You Don't Know the Command.

Often you know what you want to do but not which command does it. man dash K searches the one-line descriptions of every installed man page; apropos is the same search under another name:

Apropos dash S 8 routing. dash S 8 limits the search to section 8, the administration commands; without it, programming interfaces from sections 2 and 3 crowd the results.

The search matches only the words in those one-line descriptions, so the trick is to guess the words the page's author used. man dash K disk usage misses both df and du, because their descriptions say space usage. When a search finds nothing useful, try a synonym, a shorter phrase, or a section filter.

Man dash capital K TCP NODELAY. Capital dash capital K searches the full text of every man page, not just the descriptions.

It reads every page on the system, so it's slow, and by default it stops at each match to ask whether to open it. It's the tool for a specific term, such as an option name or an error string, when you want to know which pages mention it.

## info Pages.

GNU tools (such as bash, gawk, grep and the core utilities like ls and cp) also ship info manuals: longer, organized into chapters, and written to be read in order:

Info bash. the full Bash reference manual.

Info grep. grep's info documentation.

Info coreutils. documentation for ls, cp, mv, and other coreutils.

Info has its own navigation: n for the next node (section), p for the previous one, u to go up a level, and q to quit.

A tip: When to Use info versus man.

man is quicker for looking up one option. info repays the time for tools you use every day and want to understand properly, bash above all; its info manual is the same text as the GNU Bash Manual online. The info manuals may need their own package (info on both families) on a minimal install.

## When Built-in Help Isn't Enough.

Sometimes the man page has no example for your situation, or the tool's own documentation is thin. These online sources are reliable, grouped by the kind of question they answer:

Distro-Specific Documentation.

For questions about your specific distribution:

RHEL family: docs.redhat.com for RHEL, and docs.fedoraproject.org for Fedora. Debian or Ubuntu: ubuntu.com or server or docs and The Debian Administrator's Handbook. Arch Linux Wiki: wiki.archlinux.org, written for Arch, but useful on any distribution.

A tip: Using the Arch Wiki on other distributions.

The Arch Wiki explains how components such as systemd, SSH and the boot process work, and that holds on every distribution. What changes are the package names, file paths and default settings, so check those against your own distribution's documentation before copying a command.

Universal References.

For command syntax, system calls, and file formats:

man7.org, the Linux man pages online, cross-referenced and searchable. explainshell.com, paste a command line and see each part matched to its man page entry. GNU Coreutils Manual, the full reference for ls, cp, mv and the other core utilities (find has its own findutils manual).

Community Resources.

When you have a specific error or unusual situation:

Unix and Linux Stack Exchange, searching the exact error message often finds a direct answer; check the date and the distribution before applying it. Project issue trackers, for open source tools, issues often document edge cases the man page doesn't. Vendor documentation, for products such as nginx, Podman or PostgreSQL, the project's own documentation is usually far more detailed than its man page.

Read any command found online before running it, especially one that ends up running as root: the Day One safety guide covers why.

## Quick Recap.

dash dash help, fastest way to see flags; pipe to grep or less when it's too long; help for Bash builtins; dash H is often a real option, not help. whatis, one-line description; shows available man page sections. tldr, community examples; install it if it's not there. man, complete reference; navigate with slash keyword not by reading top to bottom.

man dash K or apropos, search the one-line descriptions when you don't know the command name; try the author's words, and dash S to filter sections. Man sections, man 5 passwd accesses file formats; man 8 useradd accesses admin commands. Online: your distribution's documentation first; the Arch Wiki for how components work, checked against your distribution's paths and defaults.
