---
title: "Processes"
---

Substrate. Linux, Processes and Isolation. Processes.

[pause 1]

A large share of day-to-day Linux troubleshooting is about processes: something is using all the CPU, an application has stopped responding, a long job needs to be stopped or kept alive after you log out. Each case starts the same way, with what's running, what it's using, and how to control it.

This article follows that order: what a process is, how to see processes with ps and top, how to find a specific one, how to control it with signals, and how to manage the jobs you start from your own shell. Services that start at boot belong to systemd, a subject of its own; the signals and tools here are what it uses underneath.

## Where You Might Have Seen This.

Windows administration maps onto most of this directly: Task Manager, tasklist and taskkill. The difference is in how you stop something. taskkill either asks a program to close or, with slash F, ends it outright. Linux has the same two options, but as two of several signals, standard messages that can also pause a process, resume it, or tell a service to reload its configuration.

Here are some things you may know from Windows, and the Linux equivalent of each.

Task Manager (Processes tab): top or htop.

Task Manager (Details tab), tasklist: ps aux.

Services (services dot msc): systemd and systemctl, a separate subject.

taskkill slash PID 1234 (asks the program to close): kill 1234 (SIGTERM).

taskkill slash F slash PID 1234 (ends it immediately): kill -9 1234 (SIGKILL).

## What Is a Process?

When you run a command, Linux creates a process: a running instance of the program, with its own memory, its own open files (tracked as numbered file descriptors), and its own state. Every process has:

A PID (Process ID): unique numeric identifier. A Parent Process ID (PPID): the process that created it. An owner: the user whose permissions it runs with. A state: running, sleeping, stopped, or zombie.

In the figure: A process tree. systemd, PID 1, is the ancestor of every user-space process. Under it, the SSH daemon sshd, PID 892, starts one session process per login, shown as sshd-session: you pts slash 0; that session starts your shell, bash, PID 1234, which starts the command you ran, ls, PID 1235. Also under systemd, the nginx master, PID 445, starts an nginx worker, PID 446, which does the actual serving.

Every user-space process descends from PID 1, which is systemd on current distributions. (The kernel's own threads, shown in square brackets in ps output, hang off a separate kernel process, kthreadd, PID 2.) When a parent exits before its children, they're re-parented to PID 1, or to a process that has registered to adopt orphans, such as a user's own systemd instance.

The session process name depends on the OpenSSH version: sshd-session from OpenSSH 9.8 on (current Fedora, RHEL 10, Debian 13, Ubuntu 25.04 and later), sshd you pts slash 0 before that (RHEL 9, Ubuntu 24.04). There's also a privileged priv process between it and sshd, which the figure leaves out.

That tree is the map. ps is how you read it.

## Viewing Processes: ps.

ps (process status) prints a snapshot: one look at what's running at the moment you run it, which you can then read, filter and compare.

## The Essential ps Invocations.

ps accepts two styles of options, BSD (no dash, as in ps aux) and standard (with a dash, as in ps dash E F); both work, and these are the forms worth knowing:

Ps aux. Every process, with owner, CPU and memory use, state and full command line.

Ps auxf. The same, drawn as a tree of parents and children (f for forest).

Ps dash U nginx. Processes owned by one user: nginx on the RHEL family, www-data on Debian and Ubuntu.

Ps. Only the processes started from your current terminal.

Every process (dash E) with exactly the columns you choose (dash O); etime is time since the process started. man ps lists every column name under STANDARD FORMAT SPECIFIERS.

Pgrep dash L eh nginx. Processes by name: their PIDs and full command lines, with no grep needed (dash L adds the name, dash eh the full command line).

## Reading ps aux Output.

The columns of ps aux are the ones you'll read most often:

The code is on the page.

The page has a table here of ten columns. For each one, it gives the meaning.

The CPU definition matters in an incident. A test process that ran flat out for three seconds and then went idle showed 74.7 in ps a second later, and 0.0 in top; a long-idle process that has just started spinning shows the opposite. top, next, measures current use.

## Process States.

The first letter of the STAT column is the process state; any letters after it are extra flags. Ss, for example, is a sleeping session leader:

The page has a table here of ten codes. For each one, it gives the state and the meaning.

What to watch for:

Many processes in D: storage that is slow or not responding, often a network mount. On Linux, D processes count toward the load average even though they use no CPU. Z (zombie): already dead and using no CPU or memory, only a process-table entry. Signals can't remove one; it goes when its parent collects it or the parent itself exits. A steadily growing count points to a bug in the parent.

T (stopped): paused, often by a Ctrl Z someone forgot about.

## top and htop: Live Monitoring.

ps is a snapshot. top and htop are live views that refresh every few seconds, and their CPU figures are current use.

## top, Always Available.

top is part of the same procps-ng package as ps, so it's present on almost every system:

Top. Launches the live process monitor.

Top dash U jsmith. Filter to one user's processes.

Top dash P 1234. Monitor a specific PID.

Inside top, question mark shows the full list of interactive keys. Three are worth knowing before an incident: P sorts by CPU, M by memory, and 1 splits the CPU line into one line per core, which shows whether one core is saturated while the rest are idle. q quits.

Reading the top header:

Uptime and load averages (1-, 5-, 15-minute).

Process states at a glance.

CPU breakdown: user, system, nice, idle, I O wait, hardware and software interrupts, steal.

us (user) is time spent running application code, and sy (system) is time spent in the kernel on the applications' behalf: system calls, networking, memory management. wa (I O wait) is idle time during which something was waiting for storage; a value that stays high, with processes in D, points at the disks. On a virtual machine, st (steal) is time the hypervisor gave to other guests; a consistently high value means the host is oversubscribed and nothing inside the VM will fix it.

## htop, If Available.

htop shows the same information with color, per-core meters, a tree view (F5), scrolling and mouse support, and lets you send a signal to the selected process with F9. It usually needs installing:

The page covers this for RHEL or Fedora and Debian or Ubuntu.

Now, for RHEL or Fedora.

Sudo dnf install htop. Fedora packages it directly; on RHEL and its rebuilds it comes from Extra Packages for Enterprise Linux (EPEL), which has to be enabled first.

Now, for Debian or Ubuntu.

Sudo apt install htop.

## Finding Processes.

top answers what's using the most right now? When you already know which process you want and need its PID, searching is quicker than watching:

Pgrep nginx. By name: PIDs only. The name is a pattern, so pgrep nginx also matches a process called nginx-exporter; dash X requires an exact match.

Pgrep dash L eh nginx. By name, with full command lines.

Pgrep dash U nginx. By owner (www-data on Debian and Ubuntu).

By name using ps. The bracket trick (n ginx) stops grep from matching its own process, as grep explains.

Ps u dash capital C nginx. Selects processes whose command name is exactly nginx (dash capital C) and prints them in the ps aux column format (u), header row included.

The process listening on TCP port 8080: dash T TCP, dash L listening sockets, dash N numeric ports, dash P the owning process. Without sudo, ss can't show the process for sockets owned by other users.

Sudo lsof dash I colon 8 0 8 0. The same with lsof, if it's installed.

A tip: Keep the Header Row.

ps aux pipe grep nginx drops the header line, leaving you to guess which column is CPU and which MEM. Let ps do the selecting instead and the header stays: ps u dash capital C nginx by name, or the expression on the page for anything pgrep can match (-d joins the PIDs with commas). A trick that circulates widely, the expression on the page, isn't reliable: head reads its input in blocks, not lines, so the lines it reads past the first one never reach grep. Fed 99,999 lines, open brace head -1 wc -l close brace counted 98,141.

A PID is only useful for what you do with it next, and the main thing you do is send it a signal.

## Signals: Communicating With Processes.

A signal is a small numbered message the kernel delivers to a process. For most signals the process can choose what to do: run a handler of its own (to clean up, or to reload its configuration), ignore the signal, or accept the default action, which is usually to exit. Two signals, SIGKILL and SIGSTOP, never reach the program at all; the kernel acts on them directly. You can only signal your own processes unless you're root.

Kill PID. The default signal, SIGTERM (15): a request to stop, which the program can handle by cleaning up first.

Kill -9 PID. SIGKILL (9): the kernel ends the process; the program gets no chance to respond.

Kill -1 PID. SIGHUP (1): by convention, reload your configuration for daemons. For a program without a handler, the default action is to exit.

Kill dash STOP PID. Pause the process (SIGSTOP).

Kill dash CONT PID. Resume a paused process (SIGCONT).

Killall nginx. SIGTERM to every process named exactly nginx. killall comes from the psmisc package.

Pkill dash U jsmith. SIGTERM to all of jsmith's processes.

Pkill -9 dash U jsmith. SIGKILL to all of jsmith's processes, for those still running after the SIGTERM.

## The Essential Signals.

A handful of signals cover nearly all day-to-day use. The numbers are the ones on x86 and ARM Linux; a few differ on other architectures, so use the names in scripts, and kill dash L lists them all:

The page has a table here of nine signals. For each one, it gives the number, the meaning, and whether it can be caught.

## The SIGTERM versus SIGKILL Decision.

Most of the time, the choice is between SIGTERM and SIGKILL, and the order matters.

A warning: Send SIGTERM First, and Wait.

kill -9 always seems to work, which is why it gets used first. Because the program never sees SIGKILL, everything it would have done on the way out is skipped:

Data still buffered in memory is never written, so files can be left half-written. Lock files, PID files and temporary files stay behind, and can stop the next start. Requests in progress are cut off instead of finished, and child processes it would have stopped keep running. The last log lines, often the ones that explain the problem, are never written.

Send SIGTERM (kill PID), give the program time to finish, and check again. Reach for kill -9 only when it's still running after that. systemd follows the same order when it stops a service: SIGTERM, then SIGKILL after a timeout (Default Timeout Stop Sec, 90 seconds upstream and 45 on Fedora).

SIGKILL can't help with a process in D state: the kill takes effect only when the kernel call it's waiting in returns. If that wait never ends (a dead network mount, a failing disk), the process can't be killed; fix the storage, or reboot.

## SIGHUP for Config Reloads.

Many daemons treat SIGHUP as reload your configuration: they re-read their files and apply the changes without dropping connections. The nginx master, for example, starts new workers with the new configuration and lets the old ones finish their requests:

Sudo nginx dash T. Test the new configuration first. A reload with a broken file is refused, and the old configuration keeps running, but the error only shows up in the log.

Pgrep dash O dash X nginx. The master's PID: dash O picks the oldest process named exactly nginx, which is the master.

Sudo kill dash H U P 445. Send SIGHUP to the master.

Sudo systemctl reload nginx. For a service managed by systemd, prefer this: it runs the reload action the unit defines, so systemd's record of the service stays accurate, and it fails visibly if the service has no reload action.

Everything so far has been about processes someone else started: a service, a stuck script, something already running. The other half of process management is the processes you start.

## Background Jobs and Job Control.

A command runs in the foreground by default: the terminal is busy until it finishes. Job control, built into the shell, lets you run several commands from one terminal, move them between foreground and background, and pause them. Each command line you start is a job, with a small job number (1, 2) that's separate from its PID.

Long-running-command ampersand. Run a command in the background from the start. The shell prints the job number and PID and gives you the prompt back.

Press Ctrl Z while a command runs in the foreground: it sends SIGTSTP, and the job stops (state T) until you resume it.

Bg 1. Resume job 1, running in the background.

Fg 1. Resume job 1 in the foreground.

Jobs. List current jobs. plus marks the current job, which fg and bg use when you give no number.

Kill 1. Send SIGTERM to job 1. For a stopped job, Bash also sends SIGCONT, because a stopped process doesn't act on SIGTERM until it runs again; Exercise 3 shows this.

## nohup, Survive Logout.

When the terminal goes away (an SSH connection drops, a terminal window closes), the shell receives SIGHUP and passes it on to its jobs, whose default action is to exit. nohup starts a command with SIGHUP ignored:

Nohup dot slash long-script dot sh ampersand. Output goes to nohup dot out in the current directory if you don't redirect it.

Better: send output and errors to a log file you choose. (A regular user can't write to slash var slash log.)

Pgrep dash L eh long-script. After logging back in, check it's still running.

nohup gives no way back to the program's terminal. A terminal multiplexer such as tmux does: the session keeps running on the server after you disconnect, and you reattach to it later, as the scenario below shows. Some systems are also configured to stop every process a user left running at logout (Kill User Processes equals yes in systemd's logind dot conf; the default on Fedora, Debian and Ubuntu is no), and neither nohup nor tmux survives that. Work that must survive anything belongs in a systemd service.

## Common Scenarios.

There are four to cover here.

First: Server Is Slow: Find the Culprit.

The server feels slow. Find out which resource is short, then which process is using it.

Uptime. The load average: processes running or waiting to run, plus those in D, averaged over 1, 5 and 15 minutes. Rising, as here, means it's getting worse.

Nproc. The number of CPUs. A load of 8.45 on 4 CPUs means work is queuing.

One batch-mode screen of top, sorted by current CPU use, which ps dash dash sort, cpu can't show.

The largest memory users. RSS is the column to read.

Processes in uninterruptible sleep. If load is high, CPU use is low, and this list is long, the problem is storage, and wa in top will agree.

Sudo iotop dash O. Which processes are doing disk I O right now (dash O hides idle ones). It needs root, and installing: iotop-c on Fedora (which installs the iotop command), iotop on Debian and Ubuntu.

Next: Kill a Hung Process.

An application has stopped responding. If it runs as a systemd service, sudo systemctl stop (or restart) does all of this for you, in the right order. For a process you started yourself:

Pgrep dash L eh myapp. Find the PID.

Kill 1234. Ask it to stop (SIGTERM).

Give it time, then check. If it's still listed, escalate.

Kill -9 1234. Force it (SIGKILL).

Ps dash P 1234. Only the header row means it's gone. If it's still there, check its state: Z means it already exited and its parent hasn't collected it, D means it's stuck waiting on storage. No signal will remove either.

Next: Check What a Process Is Doing.

A process is using resources and you don't know what it's doing. The kernel exposes each process's details under slash proc slash PID; for processes owned by other users, most of it needs sudo.

Sudo lsof dash P 1234. Every file it has open, including network sockets.

Sudo lsof dash eh dash P 1234 dash I. Only its network connections: dash eh makes the two conditions AND instead of the default OR.

Sudo ls dash L slash proc slash 1234 slash fd. The same open files via slash proc: one symbolic link per file descriptor.

The full command line that started it. The arguments are separated by null bytes, which tr turns into spaces.

Its environment variables, as they were when it started. This often includes passwords and API tokens, so don't paste the output into tickets or chat.

Sudo readlink slash proc slash 1234 slash cwd. Its current working directory.

Last: Long-Running Job: Run and Detach.

A script will run for hours, and you need to log out while it does.

Option 1, nohup: run with SIGHUP ignored, logging to a file.

Echo dollar exclamation mark. dollar exclamation mark holds the PID of the last background command; note it down.

Disown. Remove the job from the shell's job table, so the shell won't signal it or wait for it.

Tmux new-session dash S backup. Option 2, tmux (install the tmux package if needed): start a named session that keeps running after you disconnect.

Tmux attach dash T backup. Later, from a new login: reattach and see the script's output as if you'd never left.

Pgrep dash L eh backup-script. Either way, check whether it's still running.

## Quick Recap.

Every process has a PID, PPID, owner, and state; all descend from PID 1 (systemd). ps aux: snapshot of all processes; ps auxf: with the parent or child tree; CPU there is a lifetime average. pgrep dash L eh name: find PIDs by name; ps u dash capital C name: the same, with the header row.

top: live, current use; P sorts by CPU, M by memory, 1 shows each core. Process states: R running, S sleeping, D uninterruptible (no signal reaches it), Z zombie (already dead), T stopped. SIGTERM (15): a request the program can clean up after; SIGKILL (9): ended by the kernel, no cleanup; SIGTERM first, then wait.

SIGHUP (1): reload configuration for daemons; prefer systemctl reload for services. Job control: command ampersand runs in background, Ctrl Z pauses, fg or bg to move; tmux to leave and come back.
