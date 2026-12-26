---
title: "Linux Filesystem Hierarchy"
---

Substrate. Linux, The Command Line. Linux Filesystem Hierarchy.

[pause 1]

Inherit a new server. SSH in. Where's the config file? Where are the logs? Where did the team install that custom application?

On Linux, the answers are mostly settled before you log in, because the directory layout is standardized: configuration goes in one place, logs in another, installed software in a third. The vendor and the installer decide much less than they would on Windows. Learn the map once and it holds on nearly every Linux server and distribution you'll meet.

This article builds that map: the principle behind the layout, the directories you'll use most, the virtual ones the kernel generates, and where to look for each kind of file.

## Where You Might Have Seen This.

On Windows servers, the closest equivalents are: slash etc for the registry and C Program Data combined, slash home for C colon backslash Users backslash, slash var slash log for the files behind Event Viewer, and slash opt for C Program Files. The difference is that Linux writes the boundaries down in a standard, so the layout is the same on RHEL, Ubuntu and Debian.

Container images built on a Linux distribution use the same layout inside, which is why the official nginx image keeps its configuration at slash etc slash nginx slash nginx dot conf, the same path as an nginx installed from a package.

## Why Everything Is in the Same Place.

Linux distributions look different on the surface: different package managers, init systems, default software. But open a shell on RHEL, Ubuntu, Debian, or Arch and you'll find the same top-level directories in the same places.

That's not coincidence. The layout is defined by the Filesystem Hierarchy Standard (FHS), whose current version, 3.0, was published by the Linux Foundation in 2015. Distributions that follow it share the same conventions, so what you learn on one system transfers to another. systemd documents the modern refinements of the same layout in man file-hierarchy.

## The Organizing Principle.

Each top-level directory holds one kind of file, and the kinds are the same everywhere:

Configuration that controls behavior, then slash etc. Data that changes during operation (logs, state, cache) to slash var. Installed software (binaries, libraries, docs) to slash usr. User-specific files to slash home. Third-party, self-contained apps to slash opt. Runtime data (PIDs, sockets, disappears on reboot), then slash run.

The practical result: when something isn't working, you check slash etc for misconfiguration and slash var slash log for the error. When you need a binary, you check slash usr slash bin, slash usr slash sbin or slash usr slash local slash bin. You go to the right place instead of searching for it.

A tip: Why This Matters in Production.

During an outage, every minute spent searching is a minute the service stays down. With the layout memorized, you go straight to slash var slash log slash nginx slash error dot log or journalctl dash U myapp; without it, you run find across the whole disk and wait.

## The Map.

The top level of the tree, with what each directory is for:

In the figure: The top of the Linux filesystem tree. From the root, slash: slash etc holds system configuration; slash var holds data that changes, including slash var slash log for log files, slash var slash lib for application state and slash var slash cache for cached data; slash usr holds installed software, including slash usr slash bin for user programs, slash usr slash sbin for admin programs and slash usr slash local for software you install yourself; slash home holds users' home directories; slash opt holds third-party applications; slash boot holds the boot loader and kernel; slash proc, slash sys, slash run and slash dev are virtual, made by the kernel rather than stored on disk; and slash tmp, slash srv, slash mnt and slash root cover the rest.

Those six categories cover most of the map. The cards below go inside the directories you'll use most:

## The Directories That Matter Most.

Each card says why the directory matters, then what you'll find in it:

slash etc, System Configuration.

Why it matters: This is where you make changes. Every service's configuration file lives here. Edit something in slash etc and it survives reboots, this is persistent, on-disk configuration.

Ls slash etc slash nginx. nginx configuration.

Ls slash etc slash ssh. SSH server configuration.

Cat slash etc slash hosts. hostname to IP mappings.

Cat slash etc slash fstab. filesystem mount configuration.

Cat slash etc slash os-release. distribution identity.

Key insight: when something isn't working, slash etc is where you look for misconfiguration, and where behavior is changed. On servers managed by a configuration tool such as Ansible, that tool writes these files, and a hand edit is overwritten on its next run: change the tool's source, not the server.

slash var, Variable Data.

Why it matters: Anything that changes during normal operation lives here. Logs, application state, package manager databases, mail spools. It's designed to grow over time.

Ls slash var slash log. system and application logs.

Ls slash var slash lib. each service's persistent state, plus the package manager's own database.

Ls slash var slash cache. cached package data.

Ls slash var slash spool. queued jobs (mail, print, cron).

Key insight: slash var slash log is your first stop when diagnosing problems, and slash var is the usual suspect when a disk fills up: logs, caches and application data all grow there.

slash usr, Installed Software.

Why it matters: almost every executable, library and documentation file that packages install lives here. It's meant to be read-only during normal operation: the package manager writes it, everything else only reads it.

Ls slash usr slash bin. executables for all users (ls, grep, cat,).

Ls slash usr slash sbin. system admin executables (sshd, nginx, iptables,).

Ls slash usr slash lib. shared libraries.

Ls slash usr slash local slash bin. locally installed executables (your scripts, custom tools).

Ls slash usr slash share. architecture-independent data, man pages.

Key insight: If you install a tool from the package manager, its binary goes in slash usr slash bin. If you compile something yourself or install it manually, put it in slash usr slash local slash bin, that directory won't be touched by system updates.

slash home and slash root, User Directories.

Why it matters: Every user gets a home directory. It's where personal files, shell configuration (dot bashrc, dot ssh), and user-specific data live.

Ls slash home. one directory per regular user.

Ls slash home slash jsmith. jsmith's files.

Ls slash root. root user's home (separate from slash home).

Echo dollar HOME. your home directory.

Cd tilde. shortcut to go home.

Key insight: slash root is the root user's home, not slash home slash root, so that root can still log in when slash home is on a separate disk that hasn't mounted. Each user's home slash.ssh slash authorized keys lists the public keys allowed to log in as that user, which is the first file to check when key-based login fails.

slash opt, Third-Party Applications.

Why it matters: Applications that don't follow the FHS layout, vendor software, self-contained apps, things not installed via the package manager, typically land here.

Ls slash opt. list installed third-party apps.

Key insight: slash opt is self-contained. Each application gets its own subdirectory with everything it needs. This makes it easy to install, upgrade, and remove without touching the rest of the system.

slash boot, Boot Loader and Kernel.

Why it matters: The kernel image, initial RAM disk, and boot loader configuration live here. You rarely touch it directly, but you need to know it exists.

Key insight: slash boot is often a small separate partition, and it fills up when many kernel versions pile up. rpm dash Q kernel (RHEL family) or dpkg dash dash list linux-image star (Debian or Ubuntu) shows what's installed. dnf keeps three kernels by default and removes the oldest on each update; on Debian and Ubuntu, apt autoremove removes ones no longer needed.

slash srv, Service Data.

Why it matters: the FHS intends it for data the system serves to others, such as web or file-transfer content. Few distributions use it by default, so it's often empty, but some teams put their sites here.

Ls slash srv. often: http, ftp, or empty.

Key insight: web servers usually default elsewhere: slash var slash www slash html for Apache on both families and nginx on Debian and Ubuntu, slash usr slash share slash nginx slash html for nginx on the RHEL family. The root setting in the web server's config in slash etc says where the document root actually is.

slash mnt and slash media, Mount Points.

Why it matters: Temporary and removable filesystems get mounted here. slash mnt is for manually mounted filesystems (NFS shares, extra disks). slash media is typically for auto-mounted removable media.

Df dash H T dash X tmpfs dash X devtmpfs. Every mounted filesystem that's on a real device, with its type (dash capital T) and usage, leaving out the in-memory ones.

Findmnt. Every mount on the system as a tree, showing what's mounted inside what.

## Virtual Filesystems: The Exceptions.

Not everything under slash is on disk. Several directories are virtual filesystems: the kernel generates their contents on demand, in memory, and they vanish when the system powers off.

A warning: Don't Write to Virtual Filesystems.

Writing to slash proc or slash sys can change kernel behavior immediately: some changes are used intentionally (tuning kernel parameters via slash proc slash sys), but doing so incorrectly can destabilize a running system. Never write to these directories unless you know exactly what you're doing.

slash proc: Type, Virtual (procfs); What It Is, Running processes, kernel state, hardware info, everything as files.

slash sys: Type, Virtual (sysfs); What It Is, Kernel's view of hardware devices and drivers.

slash run: Type, Virtual (tmpfs); What It Is, Runtime data: PID files, sockets, lock files, reset at boot.

slash dev: Type, Virtual (devtmpfs); What It Is, Device files, your disks, terminals, random number generators.

slash tmp: Type, Depends on the distribution; What It Is, Temporary files. In memory (tmpfs) on Fedora and Debian 13 and later, so emptied at every reboot. On disk on RHEL and Ubuntu, where systemd-tmpfiles deletes old files (after 10 days, on RHEL); slash usr slash lib slash tmpfiles dot d slash tmp dot conf holds the rule. Never rely on it either way.

Cat slash proc slash cpuinfo. CPU model, cores, flags.

Cat slash proc slash meminfo. detailed memory statistics.

Cat slash proc slash version. kernel version string.

Ls slash proc slash 1234. everything about process with PID 1234.

Cat slash proc slash 1234 slash cmdline. what command started that process.

Ls slash sys slash class slash net. network interfaces.

The slash proc trick: every running process has a directory at slash proc slash PID. Knowing a process's ID (PID), you can read its open files (slash proc slash PID slash fd), its environment variables (slash proc slash PID slash environ) and more, with no special tools.

A warning: What slash proc reveals about secrets.

By default, slash proc slash PID slash cmdline is readable by every user on the system, so a password passed as a command-line argument is visible to all of them. slash proc slash PID slash environ is readable only by the process's owner and root, which makes environment variables safer, but every program running as that user can read them, and every child process inherits a copy. That's why secrets belong in files with tight permissions, or in a secrets manager, rather than on command lines. The history warning in Command Line Fundamentals covers the other place command-line secrets end up.

One more wrinkle to the map before it's complete: a few of the real directories aren't where they used to be either.

## The Modern Symlink Consolidation.

On modern systems (RHEL 7 or more, Ubuntu 20.04 or more, Debian 10 or more), you'll notice that several top-level directories are symlinks:

slash bin, slash sbin, slash lib, and slash lib64 are now symlinks pointing into slash usr. This is called UsrMerge: a consolidation that simplifies package management and makes systems easier to snapshot and maintain.

What this means practically: slash bin slash bash and slash usr slash bin slash bash point to the same file. You'll see both paths in documentation, they're interchangeable on modern systems.

## Where Do I Find,? Scenarios.

Configuration Files.

The answer is almost always slash and so on.

Ls slash etc slash nginx. nginx.

Ls slash etc slash ssh. SSH server.

Ls slash etc slash systemd slash system. systemd unit overrides.

Cat slash etc slash hosts. hostname resolution.

Cat slash etc slash fstab. disk mounts.

Cat slash etc slash environment. system-wide environment variables.

Cat slash etc slash profile. login shell profile (all users).

Pattern: Start with ls slash etc and look for a directory named after the service you're investigating.

Log Files.

Check slash var slash log first, then the journal.

Ls slash var slash log. Every log file and per-application log directory.

Ls slash var slash log slash nginx. nginx access and error logs.

Sudo tail dash F slash var slash log slash messages. General system messages on the RHEL family (root-only).

Sudo tail dash F slash var slash log slash syslog. General system messages on Debian and Ubuntu, where rsyslog is installed.

Journalctl dash F. The systemd journal, on every modern distribution.

Journalctl dash U nginx dot service. One service's journal entries.

Reading Logs covers both kinds of log in depth.

Pattern: If you know the service name, look in slash var slash log slash servicename. If nothing's there, use journalctl dash U servicename.

Executables and Binaries.

Depends on how it was installed.

Package manager (dnf, apt): slash usr slash bin or slash usr slash sbin.

Manual compilation or make install: slash usr slash local slash bin.

Third-party installer: slash opt slash appname slash bin.

Your own scripts: slash usr slash local slash bin (recommended).

Application Data and State.

Check slash var slash lib, slash opt, or slash srv depending on the app.

Ls slash var slash lib. One directory per service that keeps persistent state.

Ls slash var slash lib slash containers. Podman's image and container storage when run as root (Docker's is slash var slash lib slash docker).

Ls slash opt slash myapp. A self-contained third-party application.

State Directory equals myapp in a unit file means systemd creates and owns slash var slash lib slash myapp for the service.

Pattern: for services installed by the package manager, start with slash var slash lib slash servicename. For everything else, check slash opt, and the service's unit file or its config in slash etc for the data directory setting.

## Quick Recap.

The Linux filesystem is organized by purpose, not by application:

slash etc, configuration (persistent, edit here to change behavior). slash var, variable data (logs in slash var slash log, state in slash var slash lib). slash usr, installed software (slash usr slash bin for packages, slash usr slash local slash bin for custom). slash opt, self-contained third-party applications.

slash proc, slash sys, slash run, virtual filesystems (kernel-generated, ephemeral). slash tmp, temporary files, cleared at reboot or on a schedule depending on the distribution.

When something isn't working: check slash etc for misconfiguration, slash var slash log for error messages. When you can't find a binary: which it or check slash usr slash bin, slash usr slash sbin, slash usr slash local slash bin, and slash opt. When the disk is full: sudo du dash X S H slash var slash star is your first move.
