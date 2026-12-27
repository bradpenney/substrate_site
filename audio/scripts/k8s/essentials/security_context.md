---
title: "Securing Your Containers"
---

Substrate. Kubernetes, Security Essentials. Securing Your Containers.

[pause 1]

Most container images run as root unless told otherwise, and Kubernetes doesn't tell them otherwise. The app works, ships and gets forgotten. Then a flaw in the app, or in one of its libraries, lets someone run commands inside the container, and everything the container was allowed to do now belongs to them.

security Context decides how much that is. It's a block of fields in the Pod spec, about ten lines for a typical web app, and each field takes away one thing an attacker would reach for next. This article follows that order: what an intruder tries, which setting stops it, and what the setting breaks if your app was relying on it.

What You'll Learn.

By the end of this article, you'll understand:

What each setting takes away from someone who gets into your container. Pod level or container level: where each field goes, and which one wins. A complete hardened Deployment you can adapt. What breaks, and the fix for each case. How to confirm the settings took effect.

In the figure: Five moves an intruder makes inside a container, each blocked by one setting. Act as root: run As Non Root true. Install a tool on the filesystem: read Only Root Filesystem true. Gain privileges through a setuid program: allow Privilege Escalation false. Use one of root's powers, such as forging packets: capabilities drop ALL. Call a rarely used part of the kernel: seccomp Profile Runtime Default.

## Why the Default Is a Problem.

A container is a Linux process with a restricted view of the machine, and it shares the node's kernel with every other container there (Namespaces and cgroups covers how). Root inside the container is, by default, the same user ID as root on the node: UID 0. The container's walls stop it from acting like the node's root. If a kernel or runtime bug opens a hole in those walls, whoever comes through it as UID 0 arrives with far more than someone who comes through as UID 1000.

The app rarely needs any of this. A web server that listens on a high port and writes logs to standard output has no use for root, for a writable slash usr slash bin, or for the right to load a network driver. Removing what the app doesn't use costs it nothing.

## Five Settings, Five Moves.

The settings are listed in the order they'd frustrate an intruder.

## Don't Run as Root.

Root is where most attacks want to start, so take it away first:

Note one. A check, not a change: the kubelet refuses to start the container if it would run as UID 0.

Note two. The change: run as UID 1000, whatever the image says.

Note three. Set the group too. Leave it out and the process can end up in group 0, root's group, which owns a surprising number of files.

run As Non Root on its own is worth having even when the image already uses an ordinary user. If someone later swaps the base image for one that runs as root, the Pod fails to start instead of quietly getting more powerful.

## Make the Root Filesystem Read-Only.

The next move is to bring in a tool or alter the app itself. Both need somewhere to write:

The code is on the page.

The app's code, its libraries and the system's programs can't be changed while the container runs. Paths the app does need to write to are granted one at a time, by mounting a volume there; the complete example below does it for slash tmp.

## Block Privilege Escalation.

An ordinary user can still become root by running a program that has the set-user-ID bit, such as sudo or su (File Permissions explains the bit). One field turns that off:

The code is on the page.

It sets the kernel's no new privs flag on the process, and every process it starts inherits the flag. Set-user-ID programs still run, but they no longer change who you are.

## Drop Every Capability.

Linux splits root's powers into about 40 capabilities: changing file owners, sending raw packets, binding low ports and so on. Container runtimes grant about a dozen by default. An app that isn't managing the system needs none:

If the app does need one, add it back by name with add. Then the exception is written down where a reviewer will see it.

## Filter System Calls.

Every escape through the kernel begins with a system call, often an obscure one. A seccomp (secure computing mode) profile is an allow-list of the calls a process may make:

The container runtime's own profile. It blocks dozens of calls that ordinary programs never make.

Without this field, a Pod runs with no filter at all unless the node's administrator has turned one on for everybody. That surprises people used to Docker, which applies its profile automatically.

## Pod Level or Container Level.

security Context exists in two places, and some fields work in only one of them.

In the figure: Where each security Context field can go. In the Pod's security Context only: fs Group. In either, with the container's value winning: run As Non Root, run As User, run As Group and seccomp Profile. In the container's security Context only: read Only Root Filesystem, allow Privilege Escalation and capabilities.

Settings under spec dot security Context apply to every container in the Pod. Settings under spec dot containers.security Context apply to that container, and win where both set the same field. The usual split is to put identity (run As Non Root, run As User, seccomp Profile) on the Pod, and the rest on each container.

The container-only fields are the ones that get missed. Adding a sidecar or an init container means repeating them there: nothing is inherited from the container next door.

## Putting It Together.

Here's a stateless web app with all five applied:

Note one. The Pod level: identity and the system-call filter, for every container.

Note two. Volumes that support it are made writable by group 1000, so the non-root user can use them.

Note three. A build of NGINX made to run without root. It keeps its temporary files and PID file in slash tmp.

Note four. A high port. The Service in front can still offer port 80 and send it to target Port 8080.

Note five. The container level: the three fields that only exist here.

Note six. The one place this container may write.

Note seven. Scratch space that lasts as long as the Pod. It survives a container restart, and goes when the Pod is deleted.

As with any other manifest, this belongs in the config repository, and reaches the cluster the way the rest of your workloads do.

Check that it took effect.

Ask the running container who it is and what it holds. This needs permission to use kubectl exec, and changes nothing:

The code is on the page.

Cap Eff is the set of capabilities in effect: all zeros means none. Seccomp 2 means a filter is active.

## When It Breaks the App.

Hardening breaks apps that were relying on what you removed. The failure usually names the setting, and four cases cover most of them.

Here are four symptoms and, for each one, the cause and the fix.

Read-only file system or a permission error at startup: cause, The app writes somewhere on its root filesystem: a cache, a PID file, a temporary directory; fix, Mount an empty Dir at exactly that path.

the expression on the page: cause, The image runs as root; fix, Use an image built to run without root, or add a USER line to your own Dockerfile.

the expression on the page: cause, The image names its user, and the kubelet can't tell what number that is; fix, Set run As User to the number, or use a number in USER.

Permission denied binding port 80: cause, Ports below 1024 can need a capability you dropped, depending on the container runtime's settings; fix, Listen on a high port, and let the Service offer 80.

The second and third stop the container before it starts, so its status is Create Container Config Error. kubectl describe pod shows the message under Events.

A warning: Don't fix it by going back to root.

Setting run As User 0, or privileged true, makes every row of that table go away. privileged also hands the container every capability, no system-call filter, and the node's devices, which is close to being root on the node. If a vendor's image insists on it, treat that as a finding about the image.

## Why This Matters for Platform Work.

On a shared cluster, one team's compromised container sits on the same kernel as everyone else's. These settings are what keeps an incident in one Pod from becoming an incident on the node.

They're also moving from advice to requirement. Kubernetes has a built-in check that rejects Pods without them, namespace by namespace, and four of the five are mandatory at its strictest level. Meeting Pod Security Standards covers it.

There's a further step for workloads that need it. Setting host Users false in the Pod spec gives the Pod its own range of user IDs, so that even root inside it is an unprivileged user on the node. It's a stable feature from Kubernetes 1.36, and depends on the node's kernel and runtime.

## Quick Recap.

Here are five settings and, for each one, what it takes away and where it goes.

run As Non Root, run As User, run As Group: what it takes away, Being root; where it goes, Pod or container.

read Only Root Filesystem true: what it takes away, Writing tools or changing the app; where it goes, Container only.

allow Privilege Escalation false: what it takes away, Becoming root through a set-user-ID program; where it goes, Container only.

capabilities dot drop ALL: what it takes away, Root's individual powers; where it goes, Container only.

seccomp Profile Runtime Default: what it takes away, Rarely used system calls; where it goes, Pod or container.
