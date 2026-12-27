---
title: "Why the Monolith Has to Move"
---

Substrate. Containers, Break Up a Monolith. Why the Monolith Has to Move.

[pause 1]

The instruction to move a monolith off virtual machines (VMs) usually arrives without a design: a platform team or a management decision sets a deadline, and containerize it is left to whoever owns the application.

A monolith is one application that does everything (the web frontend, the API, the business logic, the batch jobs), built and deployed as a single unit and running as one process, or as several identical copies of it for redundancy. Codebases get there naturally when a small team ships for years without drawing internal boundaries, and it isn't a flaw in itself. It becomes a problem only when the organization needs something a single unit can't give.

Get off the VMs and break it into services are separate requests, and the first can be met without the second. Find out early which one you were asked for, because breaking an application into services is much more work.

In the figure: The mandate to get the monolith off VMs splits into two problems. Problem 1, leaving the VMs, with their patching, provisioning and drift, is solved today by containerizing the monolith as-is. Problem 2, independent scaling, deploys and blast radius, requires finding real seams first, the subject of the next article.

## What Get Off the VMs Actually Means.

The reasons behind this request are rarely about the monolith's code. They're usually about what VMs cost to operate:

Every VM is a whole operating system to patch, monitor and keep running, multiplied across development, staging and production, and again across the copies kept for redundancy. VMs are slow to provision and slow to replace. Standing up a new one means booting an OS; a container starts in the time it takes to start a process, which follows from what makes a container different from a VM.

It works on this VM is a recurring failure. VMs built the same way drift apart as each is changed by hand, and the differences surface as production incidents. A single versioned image is identical wherever it runs. Whatever comes next (a platform, an orchestrator, a cloud provider's managed compute) expects a container as the unit of deployment, not a VM image.

None of these reasons require the monolith to become several services. They're satisfied the moment the monolith runs as a container instead of a VM.

## The Tempting Shortcut (Which Is Also a Legitimate First Step).

The whole monolith, every module and dependency unchanged, can be containerized as one image. For a Java application packaged as a single dot jar file:

The code is on the page.

eclipse-temurin is the Docker Official Image for Java, here the Java 25 runtime; USER app keeps the monolith from running as root, as in Writing Your First Dockerfile.

This satisfies the app runs in a container, not on a VM, and it's a useful checkpoint rather than a cheat. It shows whether the app depends on its VM in hidden ways: an OS package installed by hand, a file at a fixed path, a scheduled job that assumed it was alone on the machine. Finding those before splitting anything means debugging one change at a time instead of two.

## What This First Step Doesn't Buy You.

A monolith in one container is still a monolith. A one-line change anywhere still means redeploying all of it. It still scales as one unit: if only the reporting feature is under load, the whole application has to be scaled to serve it. A bug in one module can still take down everything in the same process. The usual reasons for wanting microservices (deploying parts independently, scaling them independently, limiting the damage a failure can do, which is often called its blast radius) don't arrive with this step. They arrive only once there are separate pieces to deploy and scale.

That's a separate and harder problem, and more Dockerfiles don't solve it. It's solved by finding where the monolith can genuinely be divided, which may not match its folder structure. The next article covers how.

## Quick Recap.

Does containerizing it as it is answer the question? That depends on the question.

Get off VMs (patching, provisioning, drift): Yes, if the image is rebuilt to pick up base-image patches.

Standardize how we deploy: Yes.

Scale piece X independently of piece Y: No: requires actual decomposition.

Reduce blast radius of a bug in one module: No: requires actual decomposition.

Let separate teams own and deploy separate pieces: No: requires actual decomposition.
