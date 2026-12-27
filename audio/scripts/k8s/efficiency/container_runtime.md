---
title: "The CRI: How kubelet Actually Talks to Container Runtimes"
---

Substrate. Kubernetes, Under the Hood. The CRI: How kubelet Actually Talks to Container Runtimes.

[pause 1]

When Kubernetes 1.24 removed Docker support in 2022, many teams braced for broken clusters, and almost nothing broke. Most clusters run on containerd, some on CRI-O, a few on sandboxed runtimes, and the kubelet doesn't need to know which: it talks to all of them through one interface. That interface, and what sits below it, is the subject here.

What You'll Learn.

What the Container Runtime Interface (CRI) specifies: the two services the kubelet calls, not a vague runtime API. Why it exists: the history of Docker built into the kubelet, and what forced the boundary. The dockershim story: how Kubernetes kept running on Docker for years, and why that shim was removed.

The full path from kubectl apply to a running process: kubelet, then CRI, then runtime, then OCI runtime, then kernel. The runtimes you'll meet: containerd, CRI-O, and sandboxed runtimes like gVisor and Kata. How to inspect the runtime layer directly with crictl, and why its access is root on the node.

In the figure: A stack of four layers, each speaking one interface to the next. The kubelet, the node agent, makes CRI g RPC calls such as Run Pod Sandbox and Create Container to the container runtime, containerd or CRI-O; Kubernetes ends there, and any CRI runtime can be swapped in. The runtime hands an OCI runtime spec, a bundle of config dot json and a root filesystem, to the OCI runtime, runc or crun. That makes system calls such as clone and cgroup writes, and the kernel takes over: Linux namespaces and cgroups isolate your container's process.

## The Interface, Not the Implementation.

The CRI is an API defined in gRPC (a remote procedure call framework: typed requests and responses over HTTP/2), served on a Unix socket on each node. It has two services:

Runtime Service: the Pod and container lifecycle: create a Pod sandbox, create, start, stop and remove containers, run exec sessions, report status. Image Service: pulling, listing and removing container images on the node.

That's the whole contract. The kubelet is written against these two services and nothing else, so whatever process implements them (containerd, CRI-O, or something else) is a valid Kubernetes container runtime. The kubelet never links a runtime's libraries or shells out to its command line; it makes gRPC calls and gets structured answers back.

Kubernetes uses the same pattern elsewhere: the Container Network Interface (CNI) for Pod networking, and the Container Storage Interface (CSI) for volumes. Each is a hard boundary, with competing implementations behind it.

## Why This Existed: The Docker Problem.

It wasn't always this clean. Early Kubernetes had Docker's control logic built directly into the kubelet: no interface, just calls to the Docker daemon. That worked while Docker was the only serious container runtime.

Then rkt (CoreOS's container runtime) arrived wanting first-class support, and was wired into the kubelet as a second special case. Rather than add one runtime after another, the project drew a boundary: the CRI arrived in Kubernetes 1.5 (December 2016), and every runtime, Docker included, was expected to sit behind it from then on.

Docker didn't speak the CRI itself, so Kubernetes shipped dockershim: a translation layer built into the kubelet that spoke the CRI on one side and the Docker API on the other, so existing Docker-based clusters kept working. The shim outlived every plan for it: it was deprecated in 1.20 and not removed until Kubernetes 1.24 (May 2022), more than five years after the CRI arrived, because a compatibility layer most of the world's clusters depended on isn't something to rip out in a hurry.

A warning: What the dockershim removal actually broke.

Nothing that used the CRI. What broke were tools that reached past Kubernetes to the Docker daemon on a node: continuous integration (CI) pipelines that built images by mounting the Docker socket, some monitoring agents, and docker ps habits when debugging a node. Images built with Docker kept working, since they're standard OCI images. The lesson generalizes: at the node level, know which layer you're touching.

## The Full Path From kubectl apply to a Running Process.

Joined to the control-plane picture from Architecture and Pods, the whole chain is:

kubectl apply sends the manifest to the API server, which stores it in etcd as desired state. The scheduler assigns the Pod to a node. The kubelet on that node, watching the API server for Pods assigned to it, calls Run Pod Sandbox over the CRI. The runtime (containerd or CRI-O) creates the sandbox: the Pod's shared network namespace, usually held open by the small pause container from the Pods article.

For each container, the kubelet makes sure the image is present (Pull Image on the Image Service), then calls Create Container and Start Container. The runtime hands off to an OCI runtime (usually runc, sometimes crun), which does the low-level work: creating Linux namespaces and cgroups, setting up the root filesystem, and starting the container's entrypoint.

Status flows back up the chain; the kubelet reports it to the API server, which is what kubectl get pods reads.

Every container runtime you'll hear named (containerd, CRI-O) does steps 4 to 6: implementing the CRI above, and driving an OCI runtime below. OCI is the Open Container Initiative, whose runtime specification is a separate standard from the CRI, for a separate problem. The CRI answers how does an orchestrator talk to a runtime?; the OCI runtime specification answers how does a runtime build a container?

## Runtimes You'll Actually See.

There are three to cover here.

First: containerd.

The default runtime on the major managed services (Google's GKE, Amazon's EKS, Microsoft's AKS) and on most on-prem distributions, including k0s and k3s. A graduated Cloud Native Computing Foundation (CNCF) project, originally extracted from Docker itself. Without a specific reason to choose something else, it's the default to choose.

Next: CRI-O.

Built to implement the CRI and nothing more: no image building, no command line meant for people, just the surface Kubernetes needs. The default on OpenShift. Its scope is deliberately small, which means a smaller attack surface, and means it isn't a general-purpose container tool outside Kubernetes (that's what Podman, from the same ecosystem, is for).

Last: Sandboxed runtimes (gVisor, Kata).

For workloads that need stronger isolation than a shared kernel gives, such as untrusted code from many tenants. gVisor answers the container's system calls with its own kernel written in Go, running in user space, so the host kernel sees far fewer of them; Kata runs each Pod inside a lightweight virtual machine with its own kernel. Both plug in below containerd or CRI-O, so the kubelet drives them through the same CRI. A Pod selects one with runtime Class Name, naming a Runtime Class object, without reconfiguring the node.

## Debugging at the Runtime Layer.

kubectl answers what does the cluster think is happening? Sometimes the question is what does this node's runtime actually have? and a Pod stuck in Container Creating with vague events is the classic case. crictl is a command-line client that speaks the CRI directly, the same calls the kubelet makes, run on the node itself (usually with sudo, since the socket belongs to root):

Caution (Read-Only, but Root on the Node): these commands change nothing, but the access they need is full control of the node; see the danger box below.

What it shows can disagree with kubectl get pods, and the disagreement is the clue: a sandbox the API server never heard of, or a container that exited with an error the events summarized away.

Danger: The CRI socket is root on the node.

Nothing guards the CRI socket except file permissions. Anyone who can reach it can start a privileged container with the host's filesystem mounted, which is full control of the node and every Pod on it, with no Kubernetes role-based access control (RBAC) or admission policy in the way. Treat node access, and any Pod that mounts the runtime socket through a host Path volume, as granting root. kubectl debug node slash name opens a shell on a node for exactly this kind of work, and its permission belongs only to the platform team.

## Quick Recap.

Here are seven concepts and, for each one, what to know.

CRI: The gRPC interface (Runtime Service and Image Service) the kubelet uses to talk to any runtime.

Why it exists: Kubernetes 1.5 drew a boundary instead of building runtimes into the kubelet one by one.

dockershim: The Docker-to-CRI translation layer that let Docker clusters keep working; removed in 1.24.

OCI runtime spec: A separate standard for how a runtime actually builds a container (namespaces, cgroups).

containerd or CRI-O: Implement the CRI, then drive an OCI runtime like runc underneath.

RuntimeClass: How you select a non-default runtime (for example, a sandboxed one) per Pod.

crictl: Talks to the runtime directly on a node; access to the CRI socket is root on that node.
