---
title: "Swap and the OOM Killer"
---

Substrate. Linux, Processes and Isolation. Swap and the OOM Killer.

[pause 1]

A service that disappears with no stack trace, no exception and no core dump, its log ending mid-line, has usually been killed by the kernel for lack of memory. The kernel logs every such kill, so checking takes one command:

The command is on the page.

dmesg reads the kernel's log buffer, which most distributions restrict to root (the kernel dot dmesg restrict setting), hence sudo. The line records a deliberate decision: the system ran out of memory, and the kernel chose this process to kill so that the allocations of everything else could succeed. The process gets SIGKILL, so it has no chance to log anything first.

In the figure: When a process needs more RAM, the kernel escalates, cheapest first. 1, drop clean page cache, which can be re-read from disk later, nearly free. If that is not enough, 2, swap out anonymous pages, slower, with the eagerness set by vm dot swappiness. If that is still not enough, 3, the OOM killer kills the process with the highest oom score. The kill is a decision, not a crash.

## Where You Might Have Seen This.

Windows' pagefile: the same idea as Linux swap, disk space that holds memory pages when RAM runs short, with the same trade of capacity for speed. A server that slows down well before free dash H shows nothing available: the kernel starts reclaiming memory and swapping before RAM is full.

A container that restarts with no application error in its logs: kubectl describe pod showing OOM Killed is this mechanism, applied to the container's cgroup. A Java service started with dash X M X set well below the host's RAM: a cap on the heap, chosen so the process stays clear of the limits this article describes.

## Swap: RAM's Overflow, Not Its Replacement.

A process's memory is virtual: the kernel maps its addresses to physical RAM through page tables, as The Stack, the Heap, and Virtual Memory explains. Swap lets some of those pages live somewhere other than RAM: a swap partition or swap file on disk, or, on Fedora by default, zram, a compressed area of RAM itself. When a process touches a page that's been swapped out, the kernel pauses it, reads the page back (evicting something else if needed), and resumes it. The process doesn't notice, except that it ran slower.

That slowdown is the trade. Disk, even fast NVMe (Non-Volatile Memory Express) storage, is orders of magnitude slower than RAM for random access. Swap gives the system more room than its RAM, at a latency cost whenever swapped pages are needed again.

Free dash H.

Two columns carry most of the information. available is the kernel's estimate of how much memory a new program could get without swapping, counting cache it could drop; free counts only RAM holding nothing at all. buff slash cache is mostly the page cache: file contents the kernel keeps in RAM because they may be read again, and drops when a process needs the memory. A server with 1.1Gi free and 5.3Gi in buff slash cache isn't short of memory; the available column, 5.9Gi, says so.

## vm dot swappiness: How Eager the Kernel Is.

When the kernel needs to free RAM, it can drop page cache or swap out anonymous memory, the memory a process allocates for its own data, which has no file behind it. vm dot swappiness sets the balance between the two: 0 to 200 on kernels since 5.8 (0 to 100 before), default 60. Lower values favor dropping cache and keeping process memory in RAM; higher values swap process memory out sooner to keep the cache.

Cat slash proc slash sys slash vm slash swappiness. Current value: 60 by default on most distributions.

Changes it until the next reboot. To keep it, put vm dot swappiness equals 10 in a file under slash etc slash sysctl dot d, such as slash etc slash sysctl dot d slash 90-swappiness dot conf.

Latency-sensitive services often run with swappiness near 1, accepting a smaller page cache so their own memory is almost never swapped out in the middle of a request.

## The OOM Killer: When There's Nowhere Left to Put It.

Swap runs out too. When RAM and swap are both exhausted, or there's no swap, the kernel has an allocation it can't satisfy. Its answer is the OOM (out-of-memory) killer: choose a process, kill it, and take back its memory, rather than let the whole system stall. The same happens inside a cgroup that reaches its memory dot max, with the choice limited to that cgroup's processes.

The choice isn't random. Each process has an oom score, computed when it's read, mostly from how much memory the process uses (its resident memory, swap and page tables) as a share of the total. A process using 4 gigabytes is a far likelier target than one using 40 megabytes. The score can be read directly:

The command is on the page.

It can also be shifted, without changing how much memory the process uses, through oom score adj, from -1000 to 1000. choom (from util-linux) reads and sets it:

-1000 exempts the process: the OOM killer never chooses it. Lowering the value needs privilege, hence sudo.

1000 makes the process the first choice. Raising your own processes' value needs no privilege.

For a service, set it in the unit instead (OOM Score Adjust equals -500 in a drop-in, via sudo systemctl edit NAME), so it applies every time the service starts. Kubernetes uses the same value to order kills by a Pod's QoS (Quality of Service) class: Best Effort Pods get 1000, Guaranteed Pods -997, and Burstable Pods something in between.

## systemd-oomd: Acting Before the Kernel.

Fedora, and Ubuntu's desktop edition since 22.04, also run systemd-oomd, which acts earlier than the kernel. It watches memory pressure, how much time processes spend waiting for memory, and when a cgroup stays under pressure too long it kills the whole cgroup, such as a desktop application's scope or a service. Its kills don't appear in dmesg: they're in the journal, under journalctl dash U systemd-oomd. oomctl shows what it's watching and its limits.

## Why This Matters for Platform Work.

The mechanics above lead to four working rules:

A process that vanished with no application error is an OOM kill until shown otherwise. Check the kernel log and systemd-oomd's journal first; the application's own logs won't mention it. Alert on available memory, not free memory. free shrinks as the page cache grows, which is healthy. Mem Available in slash proc slash meminfo, the source of the available column, is the number that falls when memory is actually short.

Running without swap removes a buffer, not only a slowdown. Without swap, a spike goes straight from fine to an OOM kill. Kubernetes nodes have traditionally run that way, for predictable latency; it's a trade worth making knowingly. oom score adj decides the order of kills. On a Kubernetes node short of memory, Best Effort Pods die first and Guaranteed Pods last because of the values above. Resource Requests and Limits covers how a Pod lands in each class.

## Common Scenarios.

Three situations come up often enough to have a standard response:

There are three to cover here.

First: Diagnosing a Mystery Restart.

A process keeps restarting with no application error. Check for an OOM kill before assuming an application bug:

The kernel's log since this boot.

The kernel's messages from the previous boot, kept by the journal when it's persistent (when slash var slash log slash journal exists). Use this when the machine has rebooted since. Reading the system journal needs membership of wheel or adm, or sudo.

Journalctl dash U systemd-oomd dash dash since today. Kills by systemd-oomd, which never appear in the kernel log.

Next: Protecting a Critical Process.

A monitoring agent should be among the last things killed, so you can still see what's happening. Set it in the service's unit, so it holds across restarts:

Sudo systemctl edit node exporter. Opens an editor for a drop-in file; add the two lines shown. The Prometheus node exporter is used here; its unit is node exporter on Fedora and prometheus-node-exporter on Debian and Ubuntu. -900 makes the agent a very unlikely victim without exempting it completely, so a runaway agent can still be stopped. sshd already protects itself: its listening process sets its own value to -1000.

Last: Sizing Swap on a New Server.

Red Hat's guidance for RHEL is a reasonable starting point: twice the RAM below 2 gigabytes, equal to the RAM from 2 to 8 gigabytes, and at least 4 gigabytes beyond that (more if the machine hibernates). That's enough to absorb a brief spike without hiding a memory leak for hours. Fedora instead creates a zram device by default, sized to the RAM up to 8 gigabytes, so swapon dash dash show there lists slash dev slash zram0 rather than a disk. Latency-critical hosts often go smaller, or to none, choosing predictable performance over the buffer.

## Quick Recap.

Swap extends virtual memory onto disk, at a real latency cost. It's a shock absorber, not a substitute for RAM. The available column of free dash H, not free, measures how much memory a program could still get. vm dot swappiness balances dropping page cache against swapping process memory; 0 doesn't disable swap.

The OOM killer acts when RAM and swap are both exhausted, or a cgroup reaches its limit, choosing the process with the highest oom score, which mostly reflects memory use. oom score adj (or OOM Score Adjust equals in a unit) protects or sacrifices processes ahead of time; Kubernetes sets it by QoS class.

systemd-oomd kills whole cgroups earlier, on sustained memory pressure, and logs to the journal, not the kernel log. A process that vanished with no error: check sudo dmesg dash capital T and the systemd-oomd journal before anything else.
