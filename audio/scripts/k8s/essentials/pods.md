---
title: "Pods: What Actually Runs Your Application"
---

Substrate. Kubernetes, Core Objects. Pods: What Actually Runs Your Application.

[pause 1]

Every application on Kubernetes runs in Pods. A Deployment creates Pods, kubectl logs reads from a Pod, Crash Loop Back Off describes a container in a Pod, and scaling means more Pods. The Pod is the smallest thing Kubernetes schedules, and most of what's confusing about running containers on Kubernetes (why they get new IP addresses, why local files vanish, why two containers can talk over localhost) follows from what a Pod is.

This article covers what a Pod contains, what its containers share, the patterns that put more than one container in a Pod, and the lifecycle a Pod goes through.

What You'll Learn.

By the end of this article, you'll understand:

What a Pod is and why Kubernetes uses them instead of raw containers. What containers share inside a Pod (network, storage, lifecycle). When to use multiple containers in one Pod (and when not to). Sidecars and init containers: helpers that run beside your app, and setup steps that run before it.

The Pod lifecycle: the phases, what each one means, and which statuses signal trouble. The essential kubectl commands for creating, inspecting, and debugging Pods.

In the figure: A cluster holds two nodes, each a server, VM or bare metal. Node 1 runs two Pods and Node 2 runs two. Each Pod has its own IP address, such as 10.42.0.5, and holds its containers: one Pod on Node 1 holds two, the app container and a sidecar, which share the Pod's single IP. The Pod is the unit Kubernetes schedules; the node is where the kubelet runs Pods; the cluster is every node under one control plane.

## What Is a Pod?

Outside Kubernetes, with podman run or docker run, the container is the smallest thing you manage. Kubernetes puts a wrapper around containers, called a Pod, and manages that instead.

The relationship:

Your container is your application (the code, the runtime, the dependencies). A Pod is the box that holds your container, plus network configuration, storage, and metadata. Kubernetes schedules, manages, and monitors Pods (not containers directly).

Think of it like a Linux process: processes are the unit the operating system manages. Pods are the atomic unit Kubernetes manages. Just like you use ps to list running processes, you use kubectl get pods to list running Pods. If the Linux side feels unfamiliar, Processes in the Linux section covers listing and managing them with ps, top, and signals.

A Pod can hold one container (most common) or several containers that must run together on the same node.

## Why Not Just Manage Containers Directly?

Kubernetes adds the Pod wrapper for one critical reason: co-location guarantees.

Imagine you have two containers that must run on the same physical machine to work correctly: a web server and a log collector that reads the web server's log files directly from disk. If Kubernetes managed containers individually, it might schedule them on different nodes. The log collector couldn't find the log files.

A Pod solves this by guaranteeing all its containers run on the same node, every time. The scheduler treats the Pod as a single unit and places all of its containers together.

## What Containers Share Inside a Pod.

Containers inside a Pod share three things:

Shared Network.

Why it matters: The Pod gets one IP address. Every container inside uses localhost to talk to the others.

A web server on port 8080 and a sidecar on port 9090 can communicate on localhost port 8080 and localhost port 9090, as if they're running on the same machine, because from a network perspective they are.

Implication: No two containers in the same Pod can bind to the same port number.

Shared Storage (Volumes).

Why it matters: You can attach a volume to a Pod and all containers can read and write to it.

This is how the sidecar log pattern works: the main container writes logs to slash var slash log slash app, the sidecar container reads from the same path. One volume, both containers, same node.

Shared Lifecycle.

Why it matters: The Pod lives and dies as a unit.

A Pod is created on one node and stays there until it's deleted; it never moves. Deleting it stops every container in it. Containers inside can restart individually (the kubelet restarts one that crashes, in place, without touching the others), but the Pod is created and removed as a whole.

How this actually works under the hood.

The shared network, and optionally shared inter-process communication (IPC), come from shared Linux namespaces: the kernel mechanism covered in Namespaces and cgroups: How Linux Isolates a Process in the Linux section. When the kubelet starts a Pod, the container runtime first creates a tiny pause container that holds the Pod's network namespace open; every application container then joins that namespace instead of creating its own. That's the mechanism behind one IP, talk over localhost: the containers are in the same network namespace. Shared volumes are mounted into each container's filesystem. Containers don't share a process namespace by default, so ps in one won't show the other's processes, unless the Pod sets share Process Namespace true.

## Pods Are Cattle, Not Pets.

Pods are disposable by design, and Kubernetes leans on that fact constantly:

A node fails to its Pods are lost, and their controllers create replacements on healthy nodes. You roll out a new version, then old Pods are deleted, and new Pods with the new code start. A node runs short of memory, or a higher-priority Pod needs the room, then a Pod is evicted, and its controller creates a replacement elsewhere.

Each replacement is a new Pod, with a new name and a new IP address.

That's the property self-healing and rolling updates are built on. Controllers replace Pods rather than repairing them: a Deployment update is create new Pods, delete old ones, with ordering rules on top.

The consequence for anything you build: never address a Pod by its IP, and never keep anything in a Pod you can't afford to lose. Traffic goes through a Service (next article), which tracks the current, ready Pods. Files written inside a Pod disappear with it, so anything durable belongs in a volume backed by real storage, a PersistentVolume, or outside the cluster.

A warning: Why this matters on a shared cluster.

Disposable Pods are also what let a shared cluster pack many teams' workloads onto the same nodes, drain a node for maintenance, and evict Pods under pressure. A Pod treated as a pet (fixed by hand with kubectl exec, reached by its IP, holding important data on its local disk) breaks the first time a node is drained or a Pod is evicted, and the fix made by hand is lost with it.

## Pod Lifecycle.

Every Pod is in exactly one phase, shown in its status dot phase field:

Pending: Meaning, Pod accepted by cluster, but containers not yet running; What to Do, Normal during scheduling; wait and watch.

Running: Meaning, Bound to a node, all containers created, at least one running (or starting, or restarting); What to Do, Expected steady state.

Succeeded: Meaning, All containers exited successfully, and won't be restarted; What to Do, Normal for Jobs and batch tasks.

Failed: Meaning, All containers have stopped, at least one in failure, and none will be restarted; What to Do, Check logs with kubectl logs dash dash previous.

Unknown: Meaning, The Pod's state can't be read, usually because its node isn't responding; What to Do, Possible node failure; check node status.

A Pod in a crash loop is usually still Running: its container keeps restarting, so it never reaches Failed.

Statuses that aren't phases.

Much of what appears in the STATUS column of kubectl get pods (Crash Loop Back Off, Image Pull Back Off, Container Creating) isn't a phase. These are reasons attached to a container's state, and kubectl shows the most telling one in place of the phase. Reading each and finding its cause is covered in Diagnosing Pod Failure States.

## Creating Pods.

You never tell Kubernetes how to build a Pod step by step. You write down the Pod you want, a manifest, and hand it to the cluster with kubectl apply. Kubernetes compares what you asked for against what's actually running and makes reality match. The manifest is a description you keep in Git, so it can be reviewed, reapplied and rolled back. Applying the same file a hundred times gives the same Pod.

A warning: kubectl run is for experimentation only.

There is an imperative shortcut: kubectl run nginx dash dash image nginx port 1 dot 21 creates a Pod in a single line. Use it for nothing but throwaway experiments. It leaves no manifest behind: nothing in Git, nothing to review, nothing to re-apply, nothing to roll back to. Production runs off committed YAML, not shell history. Everything here is declarative: edit YAML, kubectl apply, commit.

## Single-Container Pod.

Every Kubernetes manifest (a Pod, a Service, a Deployment, a Secret) is built from the same four top-level keys, so every resource you write is a variation on one skeleton:

api Version: which part of the Kubernetes API you're addressing. Core objects such as Pods are in v1; others are in named groups such as apps slash v1 (Deployments) or batch slash v1 (Jobs). kind: what you're creating. metadata: the object's identity: its name, its namespace, and the labels other resources use to find it.

spec: the desired state. Everything specific to this kind of object goes here. (ConfigMaps and Secrets are the exception: they hold data instead.)

The simplest Pod worth running is a single nginx container:

Note one. v1 is the core API group, home of Pods and Services.

Note two. Tells Kubernetes to create a Pod (not a Deployment or Service).

Note three. Pod names must be unique within a namespace.

Note four. Labels are how Services and controllers find this Pod.

Note five. Container names must be unique within the Pod.

Note six. Pin a specific version; with colon L eh T E S T, two Pods from the same manifest can run different code.

Note seven. Records the port the application listens on. It's informational: leaving it out doesn't block traffic, but naming it lets a Service refer to the port by name.

api Version, kind and metadata are generic: every Kubernetes object has them. What's Pod-specific is each entry in containers, and that maps to one real Go struct: Container, core or v1/types.go in the Kubernetes API source. name, image and ports are three of dozens of fields on it.

A Pod spec for production sets more of them. Two matter on every workload: resources, which tells the scheduler what the container needs (Resource Requests and Limits), and security Context, which sets the user the container runs as and what it's allowed to do (Configure a Security Context). This example leaves them out so the four keys stay visible.

Hand it to the cluster:

READY 1 slash 1 means one of the Pod's one containers is ready. A two-container Pod reads 2 slash 2 when healthy; 1 slash 2 means one container is in trouble while the other carries on.

A warning: Use Deployments in practice.

Real workloads don't run as naked Pods, created on their own. A naked Pod has no controller watching it: if it's deleted, evicted, or its node fails, nothing recreates it. A Deployment adds that reconcile loop, which is why workloads are always managed by a controller.

## Multi-Container Patterns.

Co-location is the whole reason a Pod can safely hold more than one container: two processes that must share a filesystem or a network namespace can only get that guarantee from being in the same Pod, not from being scheduled onto the same node by luck.

## Sidecar Pattern.

A sidecar is a helper container that supports the main application without being part of it: shipping its logs, proxying its traffic, reloading its configuration.

Kubernetes has a dedicated form for this, stable since version 1.33: a sidecar is declared under init Containers with restart Policy Always. That one setting changes how the container behaves. An ordinary init container runs to completion before the app starts; a sidecar starts before the app and then keeps running beside it for the life of the Pod. It's also stopped after the app on shutdown, so it can still ship the app's last log lines, and it doesn't keep a Job's Pod alive once the main work is done.

In the manifest below, each container's definition begins with a dash name line (highlighted): everything indented beneath it belongs to that container.

Note one. The sidecar: declared as an init container, so it starts first.

Note two. Always is what makes it a sidecar rather than a one-off setup step: it keeps running, and is restarted if it exits.

Note three. tail dash capital F waits for the file to appear, then prints each new line; kubectl logs web-with-logger dash C log-sidecar shows them.

Note four. The main container, which runs the application.

Note five. Mounting the volume here hides the image's own slash var slash log slash nginx, which sends logs straight to the container's output, so nginx writes real log files into the shared volume instead.

Note six. empty Dir is a temporary directory that exists for the lifetime of the Pod; both containers can read and write it.

Key insight: the two containers only share a directory. The web server doesn't know the sidecar exists, and the sidecar doesn't need to understand nginx: it follows a file.

When to use sidecars: log shipping, metrics collection, configuration reloading, and network proxies such as the Envoy proxies a service mesh adds to every Pod. Older manifests put sidecars in containers alongside the app; that still works, but without the start-first, stop-last ordering.

## Init Containers.

Ordinary init containers, the ones without restart Policy Always, are setup steps. They run before the application containers, one at a time, in order; each must exit successfully before the next starts, and the application containers start only after all of them have. If one fails, the kubelet retries it (unless the Pod's restart Policy is Never, in which case the Pod fails), and the application doesn't start until it succeeds.

Common use cases:

Wait for a dependency (a cache, a message broker, a backend API) to exist. Prepare a file the application needs at startup: fetch a certificate bundle, or render a configuration file into a shared volume. Fix up a shared volume before the application uses it, such as setting its permissions.

One job that looks like a fit isn't: running a database schema migration. Every replica runs its own init containers, so three replicas would run the migration three times at once. Migrations belong in a single Job, run once per release.

Note one. This init container runs first, before my-app starts.

Note two. Loops until the name redis-svc resolves in DNS, which happens once a Service of that name exists. It doesn't prove the cache is answering, only that its Service is there.

Note three. Starts only after every init container has exited successfully.

In kubectl get pods: while init containers run, STATUS shows Init port 0 slash 1 (none of one finished) instead of Running. A Pod that stays there is waiting on its init container, and kubectl logs app-with-init dash C wait-for-cache shows what it's waiting for.

An application that retries its own connections on startup doesn't need a wait-for init container at all, and copes better when the dependency goes away later too.

## Working with Pods: Essential kubectl Commands.

Four groups of commands cover daily work with Pods, ordered by how much each can affect:

Viewing Pods.

Safe (Read-Only).

Kubectl get pods. List the Pods in the current namespace.

Kubectl get pods dash O wide. Adds each Pod's IP address and node.

Kubectl describe pod nginx-pod. Everything about one Pod: containers, resources, conditions, and recent events.

Kubectl get pods dash dash watch. Keeps running, printing a new line whenever a Pod changes.

Reading Logs.

Safe (Read-Only).

Kubectl logs nginx-pod. Current logs.

Kubectl logs nginx-pod dash dash follow. Follow (stream in real time, like tail dash F).

Kubectl logs nginx-pod dash dash previous. Logs from the container's previous run, the one that crashed (for Crash Loop Back Off).

Kubectl logs web-with-logger dash C web-server. A specific container in a multi-container pod.

Executing Commands.

Caution: you're running commands inside a live container.

Run a one-off command.

Kubectl exec dash I T nginx-pod dash dash slash bin slash bash. Open an interactive shell (if the container has bash or sh).

Exit. Exit the shell.

A tip: Not all containers have a shell.

Minimal images (distroless, or built FROM scratch) may have no bash or sh. Try slash bin slash sh if slash bin slash bash fails. For an image with neither, kubectl debug attaches a temporary container that brings its own tools, an ephemeral container; the official Debug Running Pods guide shows how.

Deleting Pods.

DANGER (Destructive): the Pod and its local data are gone.

Kubectl delete pod nginx-pod. Delete by name.

Kubectl delete dash F nginx-pod dot yaml. Delete using the file you applied.

Managed pods recreate automatically.

If a Deployment or ReplicaSet created the Pod, a replacement starts immediately, with a new name. To remove the workload, delete (or scale down) its controller instead.

## The One-Container-Per-Pod Rule.

A Pod can hold several containers, but the default is one application container per Pod, plus any sidecars the platform adds.

Put more than one application container in a Pod only when:

The containers must run on the same node (shared filesystem, inter-process communication). They have the same lifecycle: one shouldn't run without the other. They're so tightly coupled that deploying them separately would be operationally painful.

Scaling means more Pods. To handle more traffic, run more copies of the Pod, not more containers inside one. A second web server container in the same Pod would share the first one's node and IP address, and couldn't even listen on the same port. Running more copies is what a Deployment's replica count is for.

## Quick Recap.

Pod: The smallest unit Kubernetes manages; wraps one or more containers.

Co-location: All containers in a Pod always run on the same node.

Shared network: Containers in a Pod communicate via localhost; Pod gets one IP.

Shared storage: Volumes mounted in a Pod are accessible by all containers.

Disposable: Pods are replaced, not repaired; each replacement gets a new name and IP.

Sidecar: A helper container declared under init Containers with restart Policy Always: starts first, runs beside the app.

Init containers: Setup steps that run in order before the app; each must succeed for the app to start.
