---
title: "What Is a Container, Really? (Not a Lightweight VM)"
heading: "What Is a Container, Really?"
description: "What a container is: an ordinary process on the host kernel, isolated by namespaces and cgroups, unlike a virtual machine. Plus how an image differs from a container."
date: "2026-07-14 09:15"
level: Day One
---

:::tip[Choose Your Path]
Read this before [Writing Your First Dockerfile](/containers/day_one/app/first_dockerfile/) or [Why the Monolith Has to Move](/containers/day_one/monolith/why_it_has_to_move/) — both pathways build on it.
:::

The most common explanation of a container is "a lightweight virtual machine." It's close enough to get started, and wrong in ways that surface later: when the host can see a container's processes in its own process list, or when two "isolated" containers slow each other down because neither had a memory limit.

A container is an ordinary process, running on the same kernel as everything else on the machine, which the kernel shows a restricted view of the system.

## Two Ways to Isolate a Program

A virtual machine (VM) and a container solve the same problem, running one program without letting it interfere with others, from opposite directions.

<figure>
<img src="/images/containers/what_is_a_container/vm_vs_container.svg" alt="Two stacks on the same physical hardware. A virtual machine runs your app on a full guest OS with its own kernel, on a hypervisor: a whole computer, emulated, that boots in seconds and weighs gigabytes. A container runs your app through a container runtime directly on the shared host kernel: a process with walls around it, that starts in milliseconds and weighs megabytes." loading="lazy">
<figcaption>The guest OS layer is the difference.</figcaption>
</figure>

A VM virtualizes the hardware. Each VM has its own kernel and its own full operating system (OS), and a hypervisor, the software that runs VMs, shares out the real hardware between them. That's why a VM boots: it starts an entire OS.

A container virtualizes nothing. It's a process started directly on the host's kernel, the same kernel every other container and process on that machine uses. With no guest OS to boot, a container starts in the time it takes to start a process.

**What contains it is a set of kernel features that give the process its own view of the machine.** Two of them do most of the work:

- **Namespaces** give the process a private view of the filesystem, network interfaces, process list and hostname, instead of the host's.
- **Control groups (cgroups)** limit how much CPU, memory and disk input/output the process can use, so one container can't starve the others.

Day One needs only the shape of the idea: the kernel shows the process a narrower world; there's no hardware boundary keeping it in. [Namespaces and cgroups](/linux/efficiency/namespaces_cgroups/) on Exploring Linux shows both at work with ordinary commands.

:::warning[Why This Distinction Matters Later]
Because a container shares the host's kernel, a Linux image needs a Linux kernel to run on. On macOS and Windows, Docker and Podman run a small Linux VM to provide one, as [Getting Docker Running](/containers/day_one/getting_docker_running/) shows. Sharing the kernel also makes the boundary thinner than a VM's: a bug in the kernel can let a process escape its container, where escaping a VM means also breaking the hypervisor. That's why containers run with a reduced set of [root's privileges](/linux/efficiency/capabilities/), and why running them as an ordinary user rather than root, the default in Podman, matters.
:::

## Image vs. Container: The Blueprint and the Building

The other early confusion is treating "image" and "container" as the same thing. They're related the way a blueprint is related to a building.

- **Image** — a read-only package of everything the app needs to run: its code, a language runtime if it needs one, system libraries, and the command that starts it. It sits on disk or in a registry and does nothing by itself.
- **Container** — what a runtime makes from an image: a running process, plus a writable layer on top where the container can create and change files. None of that changes the image underneath.

<figure>
<img src="/images/containers/what_is_a_container/image_vs_container.svg" alt="An image is a stack of read-only layers on disk: base layer, dependencies and app code. docker run hands it to the runtime, which can start any number of containers from it, each a running process with its own writable layer. Delete a container and its writable layer goes with it; the image is untouched." loading="lazy">
<figcaption>The image is the blueprint; each container is a building made from it.</figcaption>
</figure>

That's why the same image can run as ten independent containers at once. Deleting a container leaves the image untouched, and a fresh container can start from it at any time. It's also what makes containers disposable in a way VMs rarely are: a running container isn't patched; a new image is built and the container replaced.

## Watch Out For

Two habits carried over from VMs cause most of the early confusion:

- **Expecting a container to "boot."** A container that takes more than a second or two to become ready is waiting on its application (loading a framework, warming a cache), not on an OS. There's no boot phase.
- **Expecting files to persist.** A container's writable layer survives a stop and restart, but is deleted with the container. Anything worth keeping belongs in a volume, which [Building and Running Your Image](/containers/day_one/app/build_and_run/) covers.

## Practice Exercises

::::question[Exercise 1: Spot the Bad Analogy]{collapsed}
A colleague says: "Containers are basically tiny VMs; they're just faster because the cloud provider optimized them really well."

What's wrong with this explanation, and what's the one-sentence correction?

:::tip[Solution]{collapsed}
Containers aren't a faster kind of VM; they isolate in a different way. A VM virtualizes hardware and runs its own kernel; a container is a process on the host's kernel, isolated by kernel features rather than a hypervisor. The one-sentence correction: "A container is a process that shares the host's kernel, so there's no operating system to boot." The speed comes from that, not from any optimization.
:::

::::

::::question[Exercise 2: Image or Container?]{collapsed}
On a laptop, `docker pull nginx` runs once, then `docker run -d nginx` three times, and none of the containers is stopped. (`-d` runs a container in the background.) How many images are on the laptop, and how many containers?

:::tip[Solution]{collapsed}
One image: `docker pull` fetched one read-only nginx image, and running it doesn't copy it. Three containers: each `docker run` started a new process from that image, each with its own writable layer. `docker images` and `docker ps` show both counts.
:::

::::

## Quick Recap

| Concept | What It Means |
|---------|---------------|
| **Virtual machine** | Virtualizes hardware; own kernel, own OS, boots like a computer |
| **Container** | A process on the host's kernel, isolated by kernel features, starts like a process |
| **Image** | Read-only, packaged bundle of code + dependencies + start instructions |
| **Container (running)** | An image, executed — a process plus a writable layer on top |
| **Disposability** | Containers are replaced, not patched; the image is the source of truth |

## What's Next

[Getting Docker Running on Your Machine](/containers/day_one/getting_docker_running/) is next, unless `docker run hello-world` already works.

## Further Reading

### Official Documentation

- [Open Container Initiative](https://opencontainers.org/) — the vendor-neutral specs that define what an image and a runtime actually are
- [Docker Docs: What Is a Container?](https://www.docker.com/resources/what-container/) — Docker's own framing of the concept

### Deep Dives

- [Namespaces and cgroups](/linux/efficiency/namespaces_cgroups/) — the two kernel features, tried by hand without any container tool
- [Linux Capabilities](/linux/efficiency/capabilities/) — why root inside a container is weaker than root on the host

### Related Articles

- [Day One Overview](/containers/basics/) — see both Day One pathways
