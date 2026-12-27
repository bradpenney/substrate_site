---
title: "Getting Docker Running on Your Machine"
---

Substrate. Containers, What a Container Is. Getting Docker Running on Your Machine.

[pause 1]

A tip: Skip This If You Can.

Skip to Writing Your First Dockerfile if docker run hello-world (or podman run hello-world) already works.

The rest of Day One assumes docker or podman is a command that works. This article gets one of them installed and checked, on Linux, macOS or Windows.

Everything below is done from the command line, without Docker Desktop. Docker Desktop is a graphical app that manages its engine for you, and two things count against it here. A server, a CI (continuous integration) runner or an SSH session has no graphical interface, so the command-line setup is the one that carries over. And Docker Desktop is free only for personal use, education, non-commercial open source, and businesses with fewer than 250 employees and under 10 million US dollars in annual revenue; larger companies need a paid subscription (Docker's license terms). The command-line engines below, and Podman, carry no such condition.

## Why Every OS Needs Something Different Underneath.

A container shares the host's kernel, as What Is a Container, Really? explained. Linux has that kernel already, so installing Docker or Podman there is installing a program. macOS and Windows have no Linux kernel, so on both, running Linux containers means running a small Linux virtual machine (VM) underneath. Docker Desktop hides that VM; the tools below start and stop it with a command.

In the figure: Three routes to the docker or podman CLI. Linux runs it on the native kernel with no VM needed. mac OS uses Colima or podman machine, a small Linux VM managed from the CLI. Windows uses WSL2, a real Linux distribution running under Windows. Every route ends at a real Linux kernel.

## Installing It.

The page covers this for Linux, macOS, and Windows.

Now, for Linux.

No VM is needed: the kernel is already there.

Podman is the simpler and safer start on Linux. It has no background service (daemon), needs no group membership, and runs containers as your own user rather than as root (rootless):

Sudo apt update. Sudo apt install dash Y podman.

Sudo dnf install dash Y podman.

Podman accepts the same commands as Docker, so every docker command in Day One works with podman in its place. Running alias docker equals podman makes that automatic.

Docker comes from the distribution's own package. Its engine runs as a root service, and adding yourself to the docker group lets you use it without sudo:

The code is on the page.

The group change applies from your next login: log out and back in (or run newgrp docker in the current shell) before docker works without sudo. RHEL's own repositories don't include Docker at all, only Podman; Docker on RHEL needs Docker's own repository.

Danger: The docker Group Is Root Access.

Anyone in the docker group can start a container that mounts the host's whole filesystem and changes anything on it, so membership is equivalent to root on that machine (Docker's documentation says so too). That's acceptable on your own laptop. On a shared machine or a server, use Podman, or Docker's rootless mode, instead of adding people to the group.

Either tool works for Writing Your First Dockerfile.

Now, for macOS.

macOS has no Linux kernel, so both options run a small Linux VM, started and stopped from the terminal. Homebrew installs both.

Docker, through Colima, which runs the VM and the Docker engine inside it; Homebrew's docker package is only the command-line client:

Brew install docker colima. Colima start.

colima start brings up the VM in the background, and docker commands work once it returns. No account is needed.

Podman, with its own VM command:

The code is on the page.

First Start Takes a Minute.

Both colima start and podman machine start download a Linux VM image the first time, then boot it. Later starts are much faster, because the image is kept.

Now, for Windows.

On Windows, the command-line route is Windows Subsystem for Linux, version 2 (WSL2), which runs a real Linux distribution in a lightweight VM. Install it, then follow the Linux tab inside it, unchanged.

Wsl dash dash install.

Restart when asked. On first launch it installs Ubuntu by default and asks for a Linux username and password; after that, the Ubuntu terminal is a full Linux system with a real Linux kernel.

Many tutorials instead install Docker Desktop on the Windows side and enable its WSL2 backend. That's the graphical route this article avoids: run the Linux tab's commands inside the Ubuntu terminal, and nothing needs installing on the Windows side.

## Confirm It Works.

One command checks the whole chain, from the command-line tool through the VM (where there is one) to a running container:

The page covers this for Docker and Podman.

For Docker, the commands are on the page.

Now, for Podman.

The message says Docker under Podman too, because the text is part of the hello-world image. If it printed, the rest of Day One will work as written.

## Watch Out For.

These four problems account for most failed first runs:

Permission denied talking to the Docker daemon, right after install (Linux). The shell session started before the docker group change. Log out and back in, or run newgrp docker. Running Linux commands in PowerShell. wsl dash dash install sets up Linux but doesn't change the shell you're typing into. Open the Ubuntu app from the Start menu, or type wsl, to get the Linux prompt before running apt or docker.

Not knowing which tool answers to docker. Fedora and RHEL offer a podman-docker package that makes docker run podman. It's useful once you know it's installed, and confusing if you've forgotten. docker dash dash version says which one answers. A slow first container on macOS. Colima and podman machine give their VM modest CPU and memory by default. colima start dash dash cpu 4 dash dash memory 8 gives it more; for Podman, podman machine set dash dash cpus 4 dash dash memory 8192 while the machine is stopped.

## Quick Recap.

The page has a table here. It gives what differs between operating systems.
