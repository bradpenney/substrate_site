---
title: "Terminal Diagnostics: The SRE's Vital Signs"
---

Substrate. Dev Tools, Living in the Terminal. Terminal Diagnostics: The SRE's Vital Signs.

[pause 1]

When users report timeouts and even the shell prompt feels sluggish, the first minute on the server decides whether the investigation is guided or guesswork. The question is which resource is exhausted: CPU, memory, disk, or network.

A handful of standard Linux commands answer that, each in a second or two. This page gives them as an ordered checklist with a pass or fail signal for each, then covers the gotchas in the three most misread checks (load average, memory, disk), common incident scenarios, and the modern replacements worth knowing. The idea of a fixed first-minute checklist follows Brendan Gregg's Linux performance work.

## Installation.

uptime, top, free, df, dmesg, and ss ship with mainstream Linux distributions. Two tools in the checklist don't:

The page covers this for Debian or Ubuntu and RHEL or CentOS or Fedora.

For Debian or Ubuntu, the commands are on the page.

Now, for RHEL or CentOS or Fedora.

Sudo dnf install htop sysstat.

sysstat is what provides iostat. Without it, skip straight to ss and dmesg in the checklist below.

## Quick Start: The First 60 Seconds Checklist.

Run these in order on arrival. A command without a pass or fail signal is little use mid-incident, so each row says what to look for:

The page has a table here. It gives the checks, in order, and what to look for.

Steps 5 and 6 need sudo: without root, ss dash P shows the owning process only for your own sockets, and most distributions restrict dmesg to root (kernel dot dmesg restrict equals 1; journalctl dash K is the alternative for users in the systemd-journal or adm group).

The order rules out one category at a time:

In the figure: The first 60 seconds when a system feels slow, as a cascade. Is the load average above the CPU core count? Yes: CPU-bound, use htop sorted by CPU. No: is available memory actually low? Yes: memory-bound, use free dash H. No: is the disk near 100 percent full? Yes: disk-bound, use df dash H and du dash S H. No: check the network with ss -tulpn.

## Essential Diagnostic Tools.

Three of the six steps deserve a closer look, because each has a common misreading:

Load Average.

It's the fastest whole-system signal, with no interactive tool to launch.

The three numbers are 1-, 5- and 15-minute averages; compare the first to the core count from nproc. 8 point 42 on a 4-core box means work is queuing; on a 16-core box it's unremarkable. Linux counts tasks waiting on disk or NFS (uninterruptible sleep, state D) as well as runnable ones, so a high load with an idle CPU in top points at I O, not CPU (Brendan Gregg explains why). htop or top then shows which process is responsible.

free -h.

It shows total, used, and available memory in human-readable units.

A free of only 100Mi is normal; available (11Gi) is the column that matters. Linux uses otherwise idle RAM as disk cache and reclaims it when a process needs memory.

df -h and du -sh.

df shows filesystem usage; du finds which directory is using the space.

A full disk often causes silent failures in databases and logging agents. du sorted by size finds the culprit directory in one line (dash X stays on one filesystem; sudo reads directories your user can't). df dash I checks inodes too: millions of small files can exhaust them while space remains.

## Why Diagnostics Matter for Platform Work.

Incident response starts with measurement: before changing anything, establish which resource is exhausted. In a distributed system, ruling out this server is full or this process is being OOM-killed in a minute narrows the search to the network or a dependency.

## Common Scenarios.

Three situations come up often enough to have a known first move:

There are three to cover here: High CPU Usage, Port Conflicts, and Ghost Files.

First: High CPU Usage.

Identify the process hogging the CPU:

Run htop. Press P to sort by CPU usage. For a Java or Python app, suspect a tight loop or heavy garbage collection (GC). sudo perf top dash P pid samples which functions are using the CPU, with little overhead. sudo strace dash F P pid shows the system calls the process is making in real time, but strace stops the process at every call and can slow it many times over: use it briefly, and with care on a production service.

Next: Port Conflicts.

A new web server container won't start because address already in use:

sudo ss dash tlpn sport equals port 80. This shows which process, with its process ID (PID), is already listening on port 80 (the filter avoids matching colon 8 0 8 0). ss replaces the older netstat.

Last: Ghost Files.

df says the disk is full, but du can't find the files?

A process might be holding a deleted file open. sudo lsof L1 lists deleted files still consuming space because a process holds them open. Restarting (or signalling the process to reopen its logs) releases the space.

## Key Diagnostic Commands.

Most of these commands have a faster or friendlier modern replacement worth knowing:

uptime: purpose, One-line load average check.

top: purpose, Interactive, live process monitor; modern alternative, htop, btop.

netstat: purpose, Network connections; modern alternative, ss.

ifconfig: purpose, Interface config; modern alternative, ip addr.

find: purpose, Finding files; modern alternative, fd.

du: purpose, Disk usage per dir; modern alternative, dust.

tail dash F: purpose, Follow logs; modern alternative, journalctl dash F U unit for systemd services.
