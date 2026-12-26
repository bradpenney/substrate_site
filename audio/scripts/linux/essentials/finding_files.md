---
title: "Finding Files"
---

Substrate. Linux, The Command Line. Finding Files.

[pause 1]

An unfamiliar server often comes with an immediate task attached: find an application's config file, find what's eating critically low disk space, or track down where a rotated log file's compressed version ended up.

Each of those has a tool that answers it in seconds, and a wrong tool that answers it slowly or not at all. This article starts with choosing the tool, then spends most of its time on find, the one that can answer almost any question about files, and ends with acting on what it finds.

## Where You Might Have Seen This.

The Windows where command finds executables the way which does, and PowerShell's Get-Child Item -Recurse with -Filter does the job of find. The search box in File Explorer works from an index, like locate. Most Linux servers have no graphical interface, so these command-line tools are the only search there is, and because they're commands, the same search you type during an incident can go straight into a script.

A tip: One search worth memorizing.

After a change breaks something, sudo find slash etc dash type f -mtime -1 lists every configuration file modified in the last 24 hours. That's often the quickest route to what changed.

## Choosing the Right Tool.

The right search tool depends on what you already know about the file:

In the figure: A decision fan for finding a file, by what you already know. It is a command: which or type dash eh, which search your PATH. Its name, and you need speed: locate, a pre-built database that can be stale. Its name, and you need precision: find dash name, a live walk of the filesystem. Its size, age, owner or type: find with filters. Something it contains: grep dash R, which searches inside files.

## The Tools.

Each card covers one tool from that decision:

which or type -a, Finding Executables.

Why it matters: when you type python3, the shell runs the first matching file in the directories listed in your PATH variable, in order. which shows that first match. type dash eh, a Bash builtin, shows every match in order, plus any alias or shell function of the same name, which which can't see.

Type dash eh python3. Two copies: one installed by hand in slash usr slash local slash bin, and the distribution's in slash usr slash bin. slash usr slash local slash bin comes first in the default PATH, so the hand-installed copy is the one that runs, which is a common reason a script behaves differently on two servers.

Key insight: if which finds nothing, the command isn't in any PATH directory: it's either not installed or installed somewhere else, and find is the next step. On Debian, ordinary users' PATH leaves out slash usr slash sbin, so which nginx finds nothing there unless run with sudo.

locate, Fast Name Search.

Why it matters: locate searches a database of file names built in advance, instead of walking the filesystem, so a search over the whole disk returns almost instantly. Current Fedora, RHEL, Debian and Ubuntu releases use the plocate package, which may need installing first. It only shows files you'd have permission to see anyway.

Locate dash I readme. dash I makes it case-insensitive.

Key insight: the database is only as fresh as its last update: files created since then are missing, and deleted ones still appear. A systemd timer, plocate-updatedb dot timer, rebuilds it once a day; on a freshly installed server it may not have run yet. sudo updatedb rebuilds it now.

Sudo updatedb. Rebuild the database.

Locate myapp dot conf. Now it finds files created since the last update.

find, Flexible Filesystem Search.

Why it matters: find walks the directory tree as it is right now. It's slower than locate, but it's always current, and it can search by name, type, size, age, owner, permissions or any combination of them.

Regular files (not directories) whose names end in dot log, anywhere under slash var slash log.

dash xdev keeps find on the root filesystem, skipping other disks and the kernel's virtual directories such as slash proc. 2 slash dev slash null discards the Permission denied messages for directories you can't read: two greater than redirects the error stream, and slash dev slash null throws away whatever is written to it. Pipes and Redirection covers both.

Key insight: in scripts, use find. A script that depends on locate breaks whenever the database is out of date.

grep -r, Search by Content.

Why it matters: Sometimes you know what's inside a file but not the filename. grep dash R searches file contents recursively.

Sudo grep dash R L Failed password slash var slash log. dash R searches recursively. dash L prints only the names of files that contain a match, without the matching lines.

Key insight: grep dash R is for content; find is for file attributes. See the grep article for the full story on searching inside files.

## Mastering find.

find's syntax looks unusual, but every command has the same shape: the expression on the page. The tests filter the files, and the action says what to do with each match. With no action given, the action is -print, which prints the path. The sections below take the tests one kind at a time.

## Filtering by Name.

dash name matches the file name against a shell-style pattern. Quote the pattern, so the shell passes star.conf to find instead of expanding it against the current directory first:

files ending in dot conf.

files starting with nginx.

Find slash etc -iname Nginx dot conf. -iname is case-insensitive.

Every user's list of keys allowed to log in over SSH (run it with sudo to see them all).

## Filtering by Type.

dash type restricts the results to one kind of filesystem entry:

Find slash var slash log dash type f. files only (not directories).

Find slash etc dash type d. directories only.

Find slash usr slash bin dash type l. symbolic links only.

## Filtering by Size.

dash size compares a file's size to a number with a unit, where plus means more than and dash means less than:

Files larger than 100 megabytes on the root filesystem. Without dash xdev this would also match slash proc slash kcore, a virtual file that reports a size of many terabytes and occupies no disk at all.

Sudo find slash var dash type f dash size 10 M. Files under slash var larger than 10 megabytes.

Find tilde dash type f dash size -1024c. Files in your home directory smaller than 1,024 bytes.

The units are c (bytes), k (kibibytes, 1,024 bytes), M (mebibytes) and G (gibibytes). One rule catches nearly everyone: find rounds each file's size up to a whole number of the unit before comparing. A 500-byte file counts as 1 k, so dash size -1k (less than 1 k) matches only empty files, and dash size -1 M does the same. For an exact smaller than test, give the size in bytes, as the third example does.

## Filtering by Age.

The age tests compare the time a file was last modified with the present:

Modified less than 7 days ago.

Find slash tmp dash type f -mtime 30. Modified 31 or more days ago (see the rounding rule below).

Find slash etc -newer slash etc slash hosts. Modified more recently than slash etc slash hosts was.

Modified less than 60 minutes ago.

-mtime counts in whole days and dash mmin in minutes; dash capital N means less than N ago and N more than N ago. -mtime has a rounding rule of its own: it drops the fraction of a day before comparing, so a file modified 30.5 days ago counts as 30 and doesn't match -mtime 30. In practice, 30 means at least 31 days old.

## Filtering by Owner and Permissions.

Ownership and permission tests are the basis of most security audits:

Sudo find slash home dash user jsmith. Files owned by the user jsmith.

Sudo find slash var slash www -group webdev. Files whose group is webdev.

Files with the set-user-ID bit, which run with their owner's privileges whoever starts them (passwd and sudo are two). A short list of known system tools is normal; anything else deserves a look. File Permissions explains the bit.

Regular files that any user on the system can write to. dash type f matters here: symbolic links always show as writable by everyone, so without it they'd flood the results.

dash perm dash MODE matches files that have at least those permission bits set, whatever else they have.

## Combining Filters.

Tests written side by side must all be true (AND). dash O means OR, and exclamation mark means NOT:

Files in slash var slash log larger than 10 megabytes and modified in the last week.

Configuration or certificate files in slash and so on. The escaped parentheses group the OR. AND binds more tightly than OR, so without them the expression on the page means regular dot conf files, or anything named star.crt, including directories.

Find slash tmp dash type f exclamation mark dash user root. Files in slash tmp that aren't owned by root.

## Acting on Results: -exec and xargs.

Printing the matches is often only the first step; the next is to run a command on each of them. find can do that itself with dash exec, or hand the list to another command with xargs.

## -exec: Run a Command on Each Result.

dash exec runs a command for each match, with curly braces standing in for the file's path:

Search each dot conf file for listen lines; dash capital H prints the file name before each match. the expression on the page ends the command (the backslash stops the shell from treating semicolon as its own command separator).

Show the permissions and owner of each file.

Efficiency note: ending with the expression on the page starts the command once per file. Ending with plus instead passes as many paths as fit onto each command line, which is far faster on large result sets and handles any file name safely:

Runs grep dash capital H listen file1 file2 file3 dot dot dot as few times as possible.

## Deleting What You Found.

find has a built-in -delete action, and it's the most dangerous thing in this article. Always run the same command with -print first, read the list, and only then swap in -delete:

Safe (Read-Only): the list of what would be deleted.

The same tests, now deleting. Run it as the application's own user, or with sudo only if root owns the files.

Danger: -delete must come last.

find evaluates its expression left to right, so -delete acts on everything that passed the tests before it. find slash var slash log slash myapp -delete dash name star.log dot gz deletes slash var slash log slash myapp itself and everything in it, and only then checks the names. Keep the tests first and -delete at the end, and copy the exact command you previewed.

## xargs: Pipe Results to Another Command.

xargs reads a list from its standard input and runs a command with the items as arguments, which lets any command that produces a list feed find's results to another:

Every dot txt file under home slash reports that contains invoice. -print0 ends each path with a null byte, and xargs -0 splits on null bytes.

Always pair -print0 with xargs -0. A plain find pipe xargs splits its input on spaces, quotes and backslashes, so a file named Q3 report dot txt arrives as two arguments, Q3 and report dot txt, and the command acts on the wrong files. Null bytes are the one character no file name can contain.

For most jobs, dash exec open brace close brace plus does the same work with no pipe and no splitting problem. xargs earns its place when you need its extras, such as dash capital P to run several commands in parallel.

## Common Real-World Patterns.

Find a Config File.

You know a service is configured somewhere but don't know the exact path.

Pattern: Start with the service name. If that fails, look for the config in the unit file, it usually references the path directly.

Find Large Files Eating Disk.

The disk is full, and you need to know what's using the space.

The 20 largest files over 100 megabytes on the root filesystem, biggest first. du dash H prints each file's size in readable units, and sort dash H R understands those units.

Large files under slash var modified in the last day: the ones that are growing now.

Pattern: use the expression on the page (from Filesystem Hierarchy) to find which directory is growing, then drill in with find dash size.

Find Recently Changed Files.

Something broke recently, and you want to know what changed.

Sudo find slash etc dash type f -mtime -1. Files in slash etc changed in the last 24 hours.

Files changed in the last hour across the directories where configuration and state live.

Sudo find slash etc dash type f -newer slash etc slash hosts. Files changed more recently than a reference file, here slash etc slash hosts.

Pattern: before a planned change, create your own reference point with touch home slash before-change. Afterwards, the expression on the page lists everything modified since.

Find Files by Owner.

Auditing user files, or tracking down orphaned files after a user was removed.

All files owned by a specific user.

Files with no valid owner (user was deleted).

Files owned by root inside users' home directories, where they're usually left behind by someone running a command with sudo.

## Quick Recap.

which, the first match on your PATH; type dash eh shows every match, in the order they'd run. locate, fast name search against a database rebuilt daily; may be stale, sudo updatedb refreshes it. find, a live walk of the directory tree; the right tool for scripts and precise searches.

find tests: dash name, dash type, dash size (rounds up: use bytes for smaller than), -mtime (whole days), dash user, dash perm, -nouser; group ORs in backslash open paren backslash close paren. Acting on results: dash exec command curly braces plus for batches, -print0 pipe xargs -0 when you need xargs, and -print before -delete, every time.

dash xdev keeps a search off other filesystems and slash proc; 2 slash dev slash null hides permission errors.
