---
title: "What Is Kubernetes and Why?"
---

Substrate. Kubernetes, Your First Deployment. What Is Kubernetes and Why?

[pause 1]

Kubernetes turns up in job descriptions, architecture diagrams and stand-up meetings (we're deploying to K8s now), usually with no explanation attached. This article supplies the explanation: what problem Kubernetes solves, how it solves it, and what it costs you in return. (K8s is shorthand: the K, the eight letters in between, and the s.)

What You'll Learn.

By the end of this article, you'll understand:

What Kubernetes is, Container orchestration at scale. Why it exists, The problem it solves (managing thousands of containers). Why your company uses it, Real-world benefits (reliability, scaling, zero-downtime deploys). What problems it doesn't solve, Setting realistic expectations.

Whether you need to learn it, Yes, if your code is deployed to it.

## The Container Orchestration Challenge.

A few containers on one machine are easy to look after. Spread the same work across a hundred servers and someone has to keep track of every container, all the time.

In the figure: Three panels. On a laptop, four containers run on one machine and docker compose up starts them: easy. With 100 servers managed by hand, a sample of 12 servers shows crashed containers and one dead server, with three questions nobody can answer fast enough. With Kubernetes, a control plane connected to every server keeps 90 containers running out of 90 desired, restarting crashes and moving work off dead servers.

## The Problem: Too Many Containers, Not Enough Hands.

Take an application that has been containerized: each part is packaged as a container image (its code plus everything it needs to run) and runs as an isolated process called a container. The next section has a box comparing images, containers and Pods. This application has four parts:

A frontend container (a React web app). A backend container (an API server). A cache container (Redis, an in-memory data store). Possibly a message queue (RabbitMQ, which passes work between services).

On a laptop: Docker Compose, a tool that starts a set of containers from one file, handles this well. One docker compose up and everything runs.

New to Docker Compose?

Plenty of people come to Kubernetes without having used Docker Compose.

The key point: On a single computer, managing a few containers is easy. Your company probably already has a solution for this (Docker Compose, single-server Docker, or even just running processes directly).

The problem Kubernetes solves is managing hundreds or thousands of containers across dozens or hundreds of servers. Running a few on one machine was never the hard part. At that larger scale, managing them by hand stops being practical.

You can learn Kubernetes without Docker Compose experience. The concepts transfer: containers need to run, they need to talk to each other, they need to restart when they crash. Kubernetes does those same jobs across many machines.

In production: the same application might run as 50 frontend containers and 30 backend containers spread over 100 servers. Now someone has to:

Ensure containers are running (and restart them if they crash). Decide which server each container runs on (scheduling). Connect them together (networking). Handle traffic spikes (scaling up or down). Deploy updates without downtime. Monitor everything.

Doing this by hand doesn't scale. A person can't watch thousands of containers around the clock and react within seconds. That gap is why Kubernetes exists.

## What Kubernetes Actually Is.

Kubernetes (K8s) is a container orchestration platform. It's software that manages containers for you.

Think of it like an operating system for a data center:

Your laptop's OS manages processes, memory, and files. Kubernetes manages containers, servers, and networking.

The key idea: You tell Kubernetes what you want (I want 3 copies of my API running), and Kubernetes works continuously to make the cluster match. When a container crashes or a server dies, the running state drifts from what you asked for, and Kubernetes acts to close the gap. That loop of compare-then-correct is called reconciliation, and almost everything in Kubernetes is built on it.

Wait, What's the Difference Between Container, Image, and Pod?

If you're new to containers, these terms can be confusing. Here's the relationship:

Container Image (the blueprint):

A package holding your application code and everything it depends on. Like a dot zip file or installer: it doesn't run by itself. Stored in a registry, a server that hosts images (Docker Hub, Amazon ECR, Google Artifact Registry). Example: nginx port 1 dot 21 is an image: the nginx web server, version 1.21, packaged up.

Container (the running instance):

A running instance of an image. Like opening an application after installing it: now it's executing. Has its own isolated view of the filesystem, processes, and network. Example: docker run nginx port 1 dot 21 starts a container from the image.

Pod (Kubernetes wrapper):

Kubernetes doesn't manage containers one by one; it wraps them in Pods. A Pod is the smallest unit Kubernetes manages. Usually 1 container per Pod (but can have multiple containers that work together). Example: Your nginx container runs inside a Pod managed by Kubernetes.

The flow:

The image is the package, the container is the running process, and the Pod is the wrapper Kubernetes manages.

TL;DR: Image equals packaged app, Container equals running app, Pod equals Kubernetes' management unit for containers.

An example: What Does 'Telling Kubernetes What You Want' Look Like?

You interact with Kubernetes using the kubectl command-line tool.

Here's what checking on your app looks like:

The code is on the page.

One command shows what's running: three copies of the app, all ready. The READY column counts ready containers out of the total in each Pod.

If this looks foreign, that's expected. The next articles walk through these commands one at a time.

## The Shipping Container Analogy.

The name Kubernetes comes from the Greek for helmsman (the person who steers a ship), and the logo is a ship's wheel. The nautical theme follows from the word container, which software borrowed from shipping.

Before shipping containers (1950s):

Every cargo was different (boxes, barrels, crates). Loading or unloading was manual and slow. Each port handled things differently.

After shipping containers:

Everything goes in standard 20-foot or 40-foot boxes. The same cranes move every box. Any port can handle any container. Shipping became far cheaper and faster.

Kubernetes is the port's operations office:

Container images are the standardized boxes (their format is an open standard from the Open Container Initiative (OCI), not tied to Docker). Kubernetes decides where each box goes and keeps track of it. What's inside a container doesn't matter; Kubernetes handles every one the same way.

## Why Companies Adopt Kubernetes.

Run Anywhere.

Less vendor lock-in, and the same skills everywhere.

The same Kubernetes API runs on:

AWS (EKS). Google Cloud (GKE). Azure (AKS). Your company's data center. Your laptop (for development).

Benefit: Your Deployments, Services and other manifests move between providers largely unchanged. The parts that touch the provider (load balancers, storage, identity) still differ, so a move is easier, not free.

Self-Healing.

Fewer middle-of-the-night alerts, because common failures recover without a person.

Kubernetes handles these failures on its own:

Container crashes to Kubernetes restarts it. Server dies to Kubernetes replaces its Pods on healthy servers, after a short wait (five minutes by default) to be sure the server is really gone. Traffic spike to Kubernetes adds copies, if autoscaling has been configured (it's off by default).

Benefit: The routine failures stop needing a human.

Declarative Configuration.

Infrastructure as Code (configuration kept in files and version control, not typed by hand).

Traditional approach: Imperative scripts.

Kubernetes approach: Declarative YAML.

The file is written in YAML, a plain-text format for structured data. Don't worry about each field yet; Your First Deployment walks through them.

Benefit: Git tracks every change, a rollback is a revert, and there's no step order to get wrong.

Rolling Updates.

Deploy at any time, with no maintenance window (a scheduled period of planned downtime).

Update your app from v1 to v2 without downtime:

Kubernetes starts new v2 containers. Waits for them to report ready. Gradually stops v1 containers. If v2 never becomes ready, the rollout stops and the v1 copies keep serving.

Kubernetes doesn't roll back on its own. A stalled rollout is only reported as a status condition (Deployment docs: Failed Deployment); someone runs the rollback, or a deployment tool does. And ready only means something if the app defines a readiness check, covered in Health Checks and Probes.

Benefit: With those checks in place, deploys can happen during business hours without users noticing.

## What Kubernetes Isn't.

Kubernetes is NOT:

A container runtime. It hands containers to one (usually containerd or CRI-O), which does the actual running. A cloud provider. It runs on clouds, and in data centers. Easy. It has many moving parts. Required for small projects, where it's often more machinery than the problem needs.

Kubernetes IS:

An orchestrator for containers. A platform for running systems spread across many machines. Offered as a managed service by every major cloud provider. Worth learning if your software runs on it.

## The Trade-Off.

Complexity versus Capability.

Kubernetes adds complexity:

New concepts to learn (Pods, Services, Deployments). YAML configuration everywhere. More moving parts.

Kubernetes adds capability:

Automatic healing, and automatic scaling once it's configured. Deployments without downtime, when the app reports its readiness. Runs on any major cloud or on your own hardware. A design that descends from Borg, the system Google built to run its own services (see Further Reading).

When it's worth it: Teams that ship many services, need high availability, or run at large scale.

When it's not: Single-server apps, hobby projects, and teams with no one experienced enough to operate it.

## Your Company Probably Uses Kubernetes If.

Microservices Architecture.

Many independent services, each deployed on its own, rather than one large application (a monolith).

High Availability Requirements.

An availability target such as 99.9 percent (about 8.8 hours of downtime a year), which leaves no room for long outages.

Frequent Deployments.

Many deployments a day, so releasing has to be fast and routine.

Major Cloud Provider.

Running on AWS, Google Cloud or Azure, which all offer managed Kubernetes.

Platform or DevOps Team.

A dedicated team runs the infrastructure the developers build on.

These are the usual reasons an organization takes on Kubernetes. The more of them apply, the more the complexity pays for itself.

What this means for you: You don't need to learn how to install Kubernetes (that's the platform team's job). You need to learn how to use Kubernetes to deploy your applications.

That's what Day One is about.

## What You'll Actually Do with Kubernetes.

Remember the scenarios from the overview? Here's how Kubernetes addresses them:

Deploy your app to kubectl apply sends your YAML to the cluster. Check logs to kubectl logs shows what a container has printed. Update config to ConfigMaps and Secrets (Kubernetes objects that hold settings and sensitive values) supply environment variables and files. Roll back to kubectl rollout undo returns a Deployment to its previous version.

Scale to change replicas in the YAML and apply it again.

We'll cover each of these in Day One, Essentials, and Efficiency.

A tip: Is Your Company Using GitOps?

Many production Kubernetes environments use a GitOps controller such as Flux, which watches a Git repository and applies it to the cluster. There you deploy by merging a pull request, not by running kubectl apply. If that's your situation, What Is GitOps? explains the paradigm.

## Reflection Questions.

These aren't hands-on exercises (those start in the next article), but they connect what you've read to your own workplace:

The page has them.

## Quick Recap.

Here are four questions and, for each one, the answer.

What is Kubernetes?: Container orchestration platform.

Why does it exist?: Managing thousands of containers by hand doesn't scale.

What problem does it solve?: Automated deployment, scaling, healing, and updates.

Do I need to learn it?: If your software runs on it, yes.
