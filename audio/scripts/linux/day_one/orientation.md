---
title: "First 60 Seconds: Orientation"
---

Substrate. Linux, First Day on a Server. First 60 Seconds: Orientation.

[pause 1]

The SSH connection worked, and a prompt is waiting on an unfamiliar Linux server:

That's the default prompt on the Red Hat Enterprise Linux (RHEL) family. Debian and Ubuntu show the same three facts in a different order, jsmith prod-web-01: your username, the server's short name, and the directory you're in (tilde means your home directory). The prompt already answers part of the first question; a handful of read-only commands answer the rest.

The first minute on a server is for learning where you are before you touch anything, the way you'd find the exits in a new building before rearranging the furniture.

## The Orientation Workflow.

Four questions cover what you need to know, and each one has a short group of commands that only read information:

In the figure: Four questions to answer in your first minutes on a new server, all with read-only commands. 1, who am I: whoami and id show your user and groups. 2, what is this box: hostname and cat slash etc slash os-release show its name and distribution. 3, how healthy is it: free dash H, df dash H slash and uptime show memory, disk and load. 4, who else is here: w shows other sessions and what they are running.

The cards below take the questions one at a time, with what each command's output means.

## What You Need to Check.

Each card says why the question matters, then shows the commands and how to read their output:

Your Identity.

Why it matters: Your privilege level decides what a mistake could damage. Can you run commands as the administrator with sudo?

Key insight: wheel is the administrators group on the RHEL family; Debian and Ubuntu call the same group sudo. Membership of either means you can run any command as root, the all-powerful administrator account, so treat every sudo as a production change.

Server Identity.

Why it matters: The same command is harmless on a test machine and an incident on production. Know which one this is.

slash etc slash os-release describes the installed distribution on every modern Linux. grep prints only the lines that match a pattern: caret means at the start of the line, and NAME VERSION means either word, so you get exactly those two lines and not PRETTY NAME equals or VERSION ID equals. On Ubuntu the same command prints NAME equals Ubuntu and a version such as 24 point 04 point 1 LTS Noble Numbat.

Key insight: Where a team names servers by role, the hostname tells you a lot: prod-web-01 is a production web server, staging-db a staging database. Where names don't help, ask before you act.

Resource Check.

Why it matters: A server that is already short of memory, disk or CPU is the wrong place to start anything heavy.

Free dash H. Memory. Read the available column: how much memory new work could use. Linux fills otherwise idle memory with cached file data, so free looks small on a healthy server; available counts the cache it can give back.

Df dash H slash. Disk space on the root filesystem, slash. The Use column is the one to watch.

Uptime. How long the server has been up, and its load average over the last 1, 5 and 15 minutes.

Nproc. The number of CPU cores, which is what the load average is compared against.

Key insight: Load average counts the tasks running or waiting to run (on Linux, including tasks waiting on disk). A load at or below the core count means the server is keeping up; one well above it means work is queuing. Combined with available memory under about a tenth of the total, or a disk over 90 percent full, it means proceed carefully. The next section's scenarios show real output.

Who Else Is Here?

Why it matters: If someone else is working on this server right now, a change you make could collide with theirs.

W. Lists each logged-in session: the user, when they logged in, how long they've been idle, and the command they're running.

Key insight: An IDLE time of a few minutes or less means that person is actively working. Talk to them before changing anything.

## Common Scenarios.

Different situations call for different orientation checks. Pick your scenario:

Just Logged In, First 30 Seconds.

Goal: Get your bearings immediately after connecting.

Four commands answer who you are, where you are, which server this is, and whether it's busy:

Whoami. Your username.

Pwd. Where am I in the filesystem?

Hostname. Server name.

Uptime. How long it's been up, and how busy it is.

What you learned:

You're logged in as jsmith. You're in your home directory (slash home slash jsmith). This is the prod-web-01 server. It's been running 47 days, and a load of 0.15 is light for any server with at least one core.

A tip: Understanding Your Location.

When you log in, you start in your home directory:

Regular users: slash home slash username. Root user: slash root. Service accounts: Varies (often slash var slash lib slash servicename).

The tilde symbol is shorthand for your home directory. You'll see it in prompts like open bracket jsmith at sign server tilde close bracket dollar sign.

Next step: if it's the right server and the load is light, carry on exploring with read-only commands.

Before Making Changes.

Goal: Safety check before modifying files, restarting services, or running commands.

Before you change anything, verify three things: the right server, a load it can handle, and nobody else actively working:

Hostname. Confirm correct server.

W. Who else is here?

Uptime. Is it busy?

Decision time:

Proceed: Load is low, other users are idle, correct server. Wait: load is well above the core count (from nproc): find out why first. Coordinate: another user has a short idle time: ask before changing things.

Manager Asked About Resources.

Goal: Report on server capacity and utilization.

A capacity question (can this server take another service?) is answered with the same read-only commands, read more carefully:

Df dash H dash X tmpfs dash X devtmpfs. dash X excludes a filesystem type. tmpfs and devtmpfs live in memory rather than on a disk, so they'd only clutter a disk-capacity report.

What to report:

CPU: 4 cores, with a load of 0.15, so almost idle. Memory: 15 gigabytes total, 10 gigabytes available for new processes. Disk: 55 gigabytes free on the root filesystem, 180 gigabytes free on slash data. OS: Red Hat Enterprise Linux 9.4, kernel 5.14.0. Assessment: Server has significant capacity for additional workloads.

Something Seems Wrong.

Goal: Diagnose why the server feels slow or unresponsive.

When a server is sluggish, the same commands show which resource is short:

Red flags:

Load well above the core count: more work than the server can run at once; something is consuming CPU or waiting on disk. Available memory under about a tenth of the total: the server is short of memory. Disk over 90 percent full: applications start failing when it reaches 100 percent, often without a clear error.

What to do:

Don't make changes yet; a fix attempted on a struggling server can make it worse. If load is the issue, top (already in the commands above) lists the busiest processes first, so the cause is usually near the top. htop is a friendlier alternative if it's installed. Document what you found (screenshot or copy the output).

Escalate to your team: Server XYZ has high load or low memory or full disk, top process is name. Let experienced team members decide whether to intervene.

## What NOT to Do Yet.

Orientation tells you what server you're on, what resources it has, and who else is around. It doesn't yet tell you how the system is meant to work, so for now avoid:

Start editing config files. Restart any services. Delete anything. Run scripts you don't understand.

Everything up to this point has been read-only, and the next two articles keep it that way: first what you're permitted to do, then how to look further without changing anything.

A tip: Make It a Habit.

Run these orientation commands every time you log into a server. They take under a minute and prevent the most common Day One mistake: running the right command on the wrong machine.

## Quick Recap.

Your first 60 seconds should answer:

Who am I? to whoami, id. Where am I? to pwd, hostname. What is this? to cat slash etc slash os-release, uname dash eh. What resources? to free dash H, df dash H, nproc. How's it doing? to uptime, top. Who else is here? then w.
