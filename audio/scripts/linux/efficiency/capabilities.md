---
title: "Linux Capabilities"
---

Substrate. Linux, Processes and Isolation. Linux Capabilities.

[pause 1]

A web server needs one privileged thing: to listen on port 80 or 443, below the 1024 boundary where Linux has traditionally required root. It doesn't need to read other users' files, load kernel modules or change the clock. The traditional answer was still to start it as root, bind the port, and have it switch to an unprivileged user afterward, which works only if the server gets that switch right.

Capabilities make the smaller grant possible. Root was never one switch: it's UID 0 passing dozens of separate permission checks in the kernel. Linux capabilities split those checks into independent privileges, 41 on current kernels, each covering one class of operation. Instead of is this process root? the kernel asks does this process hold the capability this operation requires?

The whole article turns on that shift, from one question to a better one:

The old question: are you UID 0? If yes, everything is permitted. The new question: do you hold CAP NET BIND SERVICE? Then you may bind a low port, and nothing else follows from it.

The rest of the article builds on that: which capabilities exist, the sets a process holds them in, attaching them to files, and giving a service the one capability it needs while denying it the other forty.

## Where You Might Have Seen This.

Windows has the same idea under the name privileges: Se Backup Privilege, Se Shutdown Privilege and the rest, granted through User Rights Assignment and listed by whoami slash priv. Linux capabilities are the equivalent, and container tools expose them directly: podman run dash dash cap drop and dash dash cap add (the same flags in Docker) remove or add them. The s in the permissions of slash usr slash bin slash passwd is the older setuid mechanism that capabilities were designed to replace.

## What Root Actually Is.

When a process running as UID 0 does something privileged (binds a low port, changes a file's owner, loads a kernel module), the kernel doesn't consult a single is root flag. Each of those actions has its own check, and each check has a corresponding capability. Full root is a process that holds all of them at once.

A few are recognizable from their effects:

CAP NET BIND SERVICE: Bind to ports below 1024.

CAP NET RAW: Use raw sockets, what ping needs.

CAP CHOWN: Change the ownership of files.

CAP DAC OVERRIDE: Bypass file read write or execute permission checks.

CAP SETUID or CAP SETGID: Change process user and group IDs.

CAP KILL: Send signals to processes you don't own.

CAP SYS TIME: Set the system clock.

CAP SYS ADMIN: A grab-bag of powerful operations, mount, and much more.

The last one needs a warning. CAP SYS ADMIN has collected so many unrelated operations over the years that it's often called the new root: granting it narrows almost nothing. When reducing privilege, treat a need for CAP SYS ADMIN as a reason to look harder, not as the answer.

Any process's capabilities can be read from slash proc:

Grep Cap slash proc slash slash status. double dollar is your shell's PID, so this reads the shell's capabilities. (slash proc slash self slash status would show grep's own, which usually match, but not always.) The five hexadecimal bitmasks are the five capability sets described below; each bit is one capability. An ordinary user's shell holds none: everything is 0 except the bounding set, which still allows all 41.

capsh, from the libcap package, turns a mask into names:

This particular mask is the set Docker gives a container by default: 14 capabilities rather than 41, which is why a container's root is weaker than the host's. Podman's default is smaller still.

## The Capability Sets.

A process holds capabilities in five sets, which interact. The exact rules are in man 7 capabilities; what matters day to day is each set's role, because tools and documentation refer to them by name:

Permitted, the capabilities a process is allowed to use. The upper bound on its power. Effective, the capabilities currently active and actually checked by the kernel. A process can hold a permitted capability but keep it inactive until needed. Inheritable, capabilities that can pass across an execve into a new program, in the older inheritance scheme.

Ambient, the modern, saner way to preserve capabilities across exec for non-root processes, which inheritable alone couldn't do cleanly. Bounding, a ceiling on what any program the process starts can gain. Dropping a capability from the bounding set is permanent for that process and all its descendants.

Three of these five constrain each other, each one a ceiling on the next:

In the figure: Three nested capability sets. Bounding, the fixed ceiling for the process and everything it starts, contains Permitted, what the process is allowed to use, which contains Effective, what is active right now and what the kernel checks. Example capabilities sit at each level: CAP NET BIND SERVICE in Effective; CAP KILL and CAP SETUID in Permitted; CAP SYS TIME and CAP NET RAW only in Bounding. Inheritable and Ambient, which carry capabilities across exec, sit outside the nesting. A capability missing from an outer box can never appear in an inner one.

Effective can never exceed Permitted. Bounding acts at a specific moment: when a program is started with execve, the new program's permitted set is limited to the bounding set. Dropping a capability from the bounding set doesn't remove it from a process that already holds it; it stops the process, and everything it later starts, from gaining it again. That's why systemd and container runtimes set the bounding set before starting the program. Inheritable and Ambient sit outside this nesting: they answer a different question, whether capabilities survive when the process starts a new program.

The bounding set is the one to remember for hardening, because it's a one-way door. A service started with CAP SYS MODULE dropped from its bounding set can never load a kernel module, and neither can anything it starts, whatever else goes wrong.

## File Capabilities: Retiring setuid-root.

The classic way to let an unprivileged user run a privileged program is the setuid bit: the program runs as its owner, usually root, whoever starts it (File Permissions covers it). It works, but a setuid-root program with a bug hands an attacker all of root, not the one power the program needed.

File capabilities are the targeted replacement. You attach specific capabilities to a binary, and the kernel grants only those when it runs: no UID change, no full root.

Getcap slash usr slash bin slash ping. Depending on the distribution, either slash usr slash bin slash ping cap net raw equals ep or no output at all. Both are correct, for the reason below.

ping shows privilege reduction in three steps. For decades it was setuid-root: all of root, to send one ICMP packet. Then distributions replaced that with a file capability, exactly CAP NET RAW and nothing else. The latest step removes even that: on Fedora, for one, ping carries no privilege at all, because the kernel can let ordinary users open ICMP echo sockets. The net dot ipv4 dot ping group range setting controls which groups may, and systemd's defaults open it to everyone (0 2147483647). If getcap printed nothing, that's why. Each step granted strictly less than the one before.

Granting a capability to a binary is one command:

Now mywebserver can bind port 80 or 443 when run by an ordinary user. ep adds the capability to the file's permitted set and marks it effective, so it's active from the moment the program starts. Remove it with sudo setcap dash R slash usr slash local slash bin slash mywebserver.

The web server from the opening now runs as an unprivileged account with one capability, and a compromise of it gives an attacker the ability to bind low ports, rather than the whole machine.

File capabilities attach to a compiled program, not a script: the kernel ignores them on a script, because the program it actually runs is the interpreter. Don't work around that by putting a capability on python3 or bash, which would give it to every script any user runs with them.

## Dropping Capabilities in Practice.

Granting one capability is half the job. The other half is taking the rest away from processes that would otherwise start with too many. For services, systemd does this, because it sets a service's capability sets before the program starts.

A few directives in a unit file do most of the work:

Note one. Run as an unprivileged account, not root.

Note two. Give the process this one capability even though it isn't root. The ambient set is what carries a capability into a non-root program.

Note three. The ceiling: this service, and everything it starts, can never hold any other capability.

Note four. Nothing the service starts can gain privileges, even through a setuid program or one with file capabilities.

Together these describe a service that runs as an ordinary account, can bind a privileged port, and can't do anything else privileged even if its code is exploited: the same function as running it as root, with a small fraction of the exposure. systemd-analyze security webapp dot service scores a unit's hardening and lists what's still open.

capsh lets you experiment: it can drop capabilities and then run a command. Taking away exactly the one capability from the opening problem shows the per-operation check at work:

dash dash drop removes the capability from the bounding set, and capsh then starts bash, which starts Python. Python runs as root, with every other capability, yet the bind fails with Permission Error Errno 13 Permission denied, because the one capability that operation checks for is gone. Without dash dash drop, it binds and serves. Without sudo, the same experiment works inside namespaces: the expression on the page fails the same way, and serves without the dash dash drop.

## Why This Matters Beyond One Service.

Capabilities are the privilege part of process isolation, and much of container security rests on them. A container that runs as root is less alarming than it sounds when that root holds a small capability set, as the Docker default above shows, and it can be cut further with dash dash cap drop all and only the needed capabilities added back. A rootless container goes further: combined with the user namespace from Namespaces and cgroups, its processes are root over their own isolated resources and hold no capabilities on the host at all.

The question is the same for a systemd service, a web server or a container: what's the smallest set of capabilities this workload needs, and is everything else denied?

## Common Pitfalls.

A warning: Where capabilities trip people up.

CAP SYS ADMIN is not a small privilege. It bundles so many operations that granting it is close to granting root. If a fix calls for it, look harder for a narrower capability first. Nothing can grant past the bounding set. A capability dropped from it can't come back for that process or anything it starts, by design. Dropping it doesn't strip a capability the process already holds, though; set the bounding set before the program starts, as systemd does.

File capabilities need a filesystem that keeps and honors them. They're stored in extended attributes, and the kernel ignores them on a filesystem mounted nosuid. slash tmp is often mounted that way (it is on Fedora): getcap still shows the capability, but the program runs without it.

Permitted and effective are different states. A process can hold a capability in its permitted set but keep it out of effective until the moment it needs it, so holding a capability doesn't mean it's in use.
