---
title: "Namespaces and cgroups"
---

Substrate. Linux, Processes and Isolation. Namespaces and cgroups.

[pause 1]

Put two processes on the same machine. The first runs ps aux and sees every other process on the box, every mounted filesystem, every network interface. The second runs the same command and sees four processes, one filesystem, and a network interface it doesn't recognize. Same kernel, same hardware, no virtual machine anywhere.

The difference is two kernel features that most container users rely on without naming them: namespaces and cgroups, usually met secondhand through Podman, Docker or systemd. Meeting them only through those tools is where the idea that a container is a lightweight VM comes from, and it's wrong for a specific reason: there's no second kernel, only these two features applied to ordinary processes.

Isolation on Linux is two independent questions, answered by two different mechanisms:

What can this process see? Namespaces. How much can this process consume? cgroups.

A process can sit in its own namespace with no resource limits, or be capped by a cgroup while sharing the host's full view of the system; the two are independent. Each gets its own walkthrough below, followed by what happens when you combine them.

## Where You Might Have Seen This.

A memory limit on a container (podman run dash dash memory 512m, Docker's dash M 512m, or a Kubernetes Pod's resources dot limits dot memory) is a cgroup setting, and a container's private hostname and process list are namespaces. Windows has close relatives: Job Objects cap a group of processes' memory and CPU much as cgroups do, and Windows Server containers isolate processes in the same spirit. This article is the Linux machinery underneath those tools, without the wrapper.

## Namespaces: Controlling What a Process Can See.

A namespace wraps one global system resource, such as the process list or the network stack, so that the processes inside it see their own private copy. They still run on the same kernel; they're shown a narrower view of it.

Linux has eight namespace types, each covering one category of what you can see:

mount (mnt): What it isolates, The set of mounted filesystems; The illusion it creates, Its own root filesystem and mount table.

PID: What it isolates, Process IDs; The illusion it creates, Its own PID 1 and process tree.

network (net): What it isolates, Interfaces, routes, firewall rules, ports; The illusion it creates, Its own network stack.

UTS: What it isolates, Hostname and domain name; The illusion it creates, Its own hostname.

IPC: What it isolates, Shared memory, semaphores, message queues; The illusion it creates, Its own IPC objects.

user: What it isolates, User and group ID mappings; The illusion it creates, Root inside, unprivileged outside.

cgroup: What it isolates, The cgroup hierarchy root; The illusion it creates, Its own view of the resource tree.

time: What it isolates, The boot and monotonic clocks; The illusion it creates, Its own uptime offset.

Every process is in a namespace of each type. On a normal system they're all in the same namespaces, the host's, which is why everything can see everything. Create a new namespace and move a process into it, and that process's view narrows to whatever that namespace contains.

## Seeing the namespaces a process is in.

Each process exposes its namespace membership under slash proc:

Ls dash L slash proc slash self slash ns. Output: one symbolic link per namespace type, each pointing at an identifier like net 4026531840 (an inode number). Two processes with the same number share that namespace; different numbers mean they're isolated from each other on that axis. self is whichever process reads the path, here ls, which shares the namespaces of the shell that started it.

The lsns command reads the same information for the whole system and groups it:

Lsns dash dash type net. Lists each network namespace, its identifier, how many processes are in it, and the command that created it. Without sudo, lsns shows only namespaces your own processes are in. On a plain server there's one; on a host running containers, usually one per container (a Kubernetes Pod's containers share one).

## Creating one yourself.

No container tooling is needed to make a namespace; unshare does it directly. This creates a new PID and mount namespace, then starts a shell inside them:

dash dash pid creates a new PID namespace, dash dash fork runs the shell as a child inside it (the new namespace's first process becomes its PID 1), and dash dash mount proc mounts a fresh slash proc in a new mount namespace, so ps reads the new view rather than the host's.

Without sudo, add a user namespace: unshare dash dash user dash dash map root user dash dash pid dash dash fork dash dash mount proc bash does the same as an ordinary user, who appears as root inside. Ubuntu 24.04 and later restrict unprivileged user namespaces through AppArmor, so there the sudo form may be the one that works.

Inside that shell, run ps aux:

Ps aux. You'll see two processes: bash as PID 1 and the ps command itself. The hundreds of processes running on the host are still there; this shell can't see them, because a PID namespace shows only the processes created inside it.

The kernel is scheduling the same processes on the same CPUs; it's showing this shell a filtered process table. Exit the shell and the namespace is torn down, because the last process in it is gone.

## The user namespace earns a special mention.

Most namespaces hide things. The user namespace remaps identity instead: a process can be UID 0, root, inside its user namespace while mapping to an ordinary unprivileged UID on the host. Running id after unshare dash dash user dash dash map root user prints uid equals 0 open paren root close paren; the files that root creates are owned on the host by the user who ran unshare.

That remapping is the foundation of rootless containers, which is how Podman runs when started by an ordinary user. A process that is root inside its namespace can act as root over its own isolated resources, but holds no privilege on the host, so a compromise of it gets an attacker much less. What acting as root is made of is the subject of Linux capabilities, the next article.

## cgroups: Controlling What a Process Can Consume.

Namespaces control what a process can see, and say nothing about how much it can take. A process alone in every namespace can still use all the CPU and memory on the machine, starving everything else. Limiting that is the job of the second mechanism.

Control groups, or cgroups, organize processes into a hierarchy and enforce resource limits on each group. Where a namespace hides resources, a cgroup meters them.

Modern systems use cgroup v2, a single unified hierarchy mounted at slash sys slash fs slash cgroup. It's a real filesystem: directories are groups, and the files inside them are the knobs and gauges.

Cat slash sys slash fs slash cgroup slash cgroup dot controllers. Output: the available controllers, typically cpu io memory pids and a few more. Each controller governs one class of resource.

The controllers you'll reach for most:

memory, cap the group's memory with memory dot max. When the group reaches it, the kernel reclaims memory from the group, including by swapping it out, and if that isn't enough, the OOM (out-of-memory) killer kills a process inside the group. Swap has its own limit, memory dot swap dot max.

cpu, set a ceiling with cpu dot max (a quota-per-period pair) or a relative share with cpu dot weight. pids, cap the number of processes with pids dot max, which stops a fork bomb from taking down the host. io, throttle disk bandwidth and operations per group with io dot max, or share it by weight with io dot weight.

## systemd is already doing this.

On current distributions, systemd manages the cgroup hierarchy, so slash sys slash fs slash cgroup is rarely edited by hand. Every service systemd starts gets its own cgroup, and so does every user session, which is why setting a service's limits and setting its cgroup's limits are the same job.

Systemctl status sshd. Look for the C Group line; it names the cgroup this service's processes live in. The SSH service is sshd on the RHEL family and ssh on Debian and Ubuntu.

Systemd-cgls. Prints the full cgroup tree as a hierarchy, so you can see how systemd has grouped every service and user session.

Systemd-cgtop. Live resource usage per cgroup, like top but grouped by service rather than by process.

Setting a limit on a service takes one command, and systemd writes the cgroup file for you:

Caps nginx and everything it starts at 512 megabytes: systemd writes 536870912 into the service's memory dot max. dash dash runtime makes the change last until the next reboot; without it, set-property also saves it permanently as a drop-in file under slash etc slash systemd slash system dot control. For a lasting limit, putting Memory Max equals in the unit's own drop-in (systemctl edit nginx) keeps it with the rest of the service's configuration.

## Watching a limit bite.

The limit can be tested without special tooling. systemd-run dash dash scope runs a command in a new, temporary cgroup with whatever limits you give it, here around a shell that grows an array forever:

dash dash user runs it in your own part of the hierarchy, so no sudo is needed. On a test machine with swap, the shell was killed by the OOM killer after 0.3 seconds, and nothing outside its cgroup was touched. Without Memory Swap Max equals 0, the same command ran until it was stopped, 25 seconds later, having pushed 2.3 gigabytes into swap: Memory Max limits RAM, not swap. Container runtimes usually set both limits together for this reason.

journalctl dash dash user dash N 5 shows the result: the expression on the page.

## Putting Them Together.

Now the two questions have two answers, and they compose cleanly:

In the figure: Three separate controls on one process. Namespaces decide what it can see: its own PID tree, filesystem, network and hostname. cgroups decide how much it can use: capped CPU, memory, process count and I slash O. Capabilities decide what it may do: least privilege instead of all-or-nothing root. Containers are these three, configured together.

Take an ordinary process. Give it its own namespaces, so it sees a private filesystem, process tree and network. Put it in a cgroup, so it can't starve its neighbors. Strip it down to only the privileges it needs. That, feature by feature, is a container. The kernel has no container object; the word is shorthand for processes set up with this combination. Real runtimes add two more layers, a seccomp filter that limits which system calls the process may make and an SELinux or AppArmor policy, but the core is what you just did by hand. Podman and Docker automate it in one command. What Is a Container, Really? on Exploring Containers picks up from here, from the tooling side.

Seen this way, a few common beliefs fall away. A container isn't a lightweight VM: there's no second kernel and no emulated hardware, only a filtered view and a resource limit. A program that works on the host but not in its container is usually seeing something different through a namespace: other files, another network. And a container that ate all the RAM had no cgroup memory limit.

## Common Pitfalls.

A warning: Where isolation surprises people.

A PID namespace needs a PID 1. If the process you run as PID 1 doesn't reap its children, zombie processes pile up inside the namespace. This is why container images often need a lightweight init. cgroup v1 and v2 are different. Older material describes v1's several separate hierarchies; current distributions (RHEL 9, Debian 11 and Ubuntu 21.10 onward) use v2's single unified hierarchy. Check with stat dash F C T slash sys slash fs slash cgroup: cgroup2fs means v2.

Namespaces don't imply limits. A process can be fully namespace-isolated and still use the whole machine. Visibility and consumption are separate; limits need cgroups. A memory limit without a swap limit leaks into swap. As the test above showed, Memory Max alone lets a group swap instead of being stopped; set Memory Swap Max too when the limit must hold.

Editing slash sys slash fs slash cgroup by hand fights systemd. systemd owns the hierarchy. Use systemctl set-property or a unit drop-in, so the change is recorded and isn't reverted. A stopped container still exists on disk. podman stop (or docker stop) ends its processes, and with them its namespaces, which exist only while something uses them. The container's writable layer and settings remain, so start resumes it; rm deletes them. Data in a volume survives even that.
