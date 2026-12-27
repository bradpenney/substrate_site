---
title: "How a Kubernetes Cluster Is Built"
---

Substrate. Kubernetes, Core Objects. How a Kubernetes Cluster Is Built.

[pause 1]

The rest of Essentials refers to the cluster's machinery constantly: the scheduler places the Pod, the kubelet restarts the container, a controller reconciles it. This article names those parts and what each one does, so that Pods, Services and the articles after them can be precise. It covers what each component is responsible for, not how to run one: etcd internals, highly available control planes and cluster networking are separate subjects.

What You'll Learn.

By the end of this article, you'll understand:

The two halves of a cluster: the control plane that decides, and the nodes that run your Pods. What each control plane component does: API server, scheduler, controllers, etcd, and the cloud controller manager. What a request passes through inside the API server before anything is stored.

What each node component does: kubelet, kube-proxy, and the container runtime. The reconcile loop: the idea that makes kubectl apply repeatable and self-healing.

In the figure: Two regions. The control plane decides: the scheduler picks a node for each Pod, controllers reconcile desired against actual state, and etcd is the cluster's only database. All three connect to the API server, the front door, and only the API server talks to etcd. On each node, the kubelet watches the API server for work and reports status, calls the container runtime (containerd or CRI-O) through the CRI to run your Pods, and kube-proxy programs Service routing to those Pods. Every node runs these components, though some network plugins replace kube-proxy with their own.

## Two Halves: the Brain and the Muscle.

A cluster is two kinds of machine working together:

The control plane decides: what should run, where, and whether reality matches what was asked for. Every kubectl command talks to it. In managed services (EKS, AKS, GKE) the provider runs it and you never see its machines; in clusters you build yourself, it runs on servers you manage, usually kept separate from your workloads.

The nodes do the work. These are the machines your Pods actually run on.

The rest of this article goes through that split one component at a time.

## The Control Plane: What Decides.

The control plane is four components, plus a fifth in clouds.

API server (kube-apiserver) is the only way in. Every kubectl command, every controller and every kubelet on every node talks to the cluster through it, and nothing else reads or writes the stored state. Each request passes through the same checks, in order:

Authentication: who is this? (a certificate, a token, an identity provider). Authorization: may they do this? Usually decided by RBAC (role-based access control) rules. Admission: should this exact object be allowed? Mutating admission controllers can change it first (adding defaults, for example); the object is then checked against its schema; validating admission controllers then enforce policy, such as refusing Pods that run as root or requests that exceed the namespace's quota.

Storage: the accepted object is written to etcd.

A request that fails a step goes no further, so a rejected kubectl command changed nothing.

Scheduler (kube-scheduler) watches for Pods that exist but haven't been assigned to a node, and picks one for each. It compares the Pod's resource requests with what each node has left unrequested, and applies placement rules such as taints and affinity. Once it has written its choice into the Pod, its job is done; it runs nothing itself.

Controllers (kube-controller-manager) are reconcile loops, each watching one kind of object and acting to make reality match it. The Deployment controller creates and scales ReplicaSets; the ReplicaSet controller creates and deletes Pods to keep the count right; the Node controller notices when a node stops responding. There are dozens, compiled into one process.

etcd is where the cluster's state lives: a consistent key-value store that only the API server talks to. If etcd is lost and there's no backup, the cluster has no record of anything it's meant to be running. (Some lightweight distributions, k0s and k3s among them, can store this in a SQL database behind an etcd-compatible layer instead.)

Cloud controller manager (cloud-controller-manager) is optional, and present only where Kubernetes runs on a cloud provider. It holds the controllers that talk to the provider's API: registering cloud machines as nodes, and creating a cloud load balancer when a Service asks for one. On your own hardware there's no provider to call, which is why a Service of type Load Balancer needs something else to fulfil it there; LoadBalancer Services covers that.

None of these run your Pods. That happens on the nodes.

## The Nodes: What Runs Your Pods.

Every node runs the same small set of components, and the control plane reaches them only through the API server.

kubelet is the agent on every node. It watches the API server for Pods assigned to its node and makes reality match: it starts the containers that should be running, restarts any that exit, stops the ones that shouldn't exist, and reports their status back.

kube-proxy programs the node's networking so that traffic sent to a Service's virtual IP address reaches one of that Service's Pods. It watches the API server for the list of ready Pod addresses behind each Service and turns that into packet-forwarding rules: iptables rules by default, or nftables, the mode intended to become the default. Some network plugins, such as Cilium, do this job themselves, and then the node runs no kube-proxy at all. Services shows the result from the Service's side.

Container runtime is what actually starts and stops containers on the node, usually containerd or CRI-O. The kubelet asks; the runtime does it.

Why the runtime is a separate, swappable piece.

The kubelet doesn't call containerd or CRI-O directly. It talks to both through one standard interface, the Container Runtime Interface (CRI), which is why one cluster can run containerd and another CRI-O with no change to the kubelet. The interface, the history behind it, and how a request to start a Pod travels from the kubelet to a running process are covered in The CRI: How kubelet Talks to Container Runtimes.

## The Reconcile Loop: Desired versus Actual.

One idea makes the rest of Kubernetes predictable: you declare the state you want, and controllers continuously compare it with the actual state and act to close the gap.

The objects you create are records of desired state. Applying a manifest with kubectl apply stores that record through the API server, and the controllers and kubelets do the rest. Three consequences follow:

Applying the same manifest again changes nothing. The desired state is already met, so there's no gap to close. Deleting a Pod that a ReplicaSet manages brings a replacement within seconds. The ReplicaSet controller sees two Pods where three are wanted, and creates one. When a node fails, its Pods are recreated elsewhere. Same loop, different trigger: the Node controller marks the node unreachable, its Pods are evicted after a grace period (five minutes by default), and the ReplicaSet controller replaces them.

A change is never a one-off command that runs and is forgotten: it's a new desired state, and the loop keeps enforcing it. That's also why a change made by hand to an object a controller manages tends not to last.

## Quick Recap.

Here are eight components and, for each one, where it lives and its job.

API server: lives on, Control plane; job, The only way in; authenticates, authorizes, admits, validates and stores every request.

Scheduler: lives on, Control plane; job, Picks a node for each new Pod, by requests and placement rules.

Controllers: lives on, Control plane; job, Reconcile loops that keep actual state matching desired state.

etcd: lives on, Control plane; job, Stores the cluster's state.

Cloud controller manager: lives on, Control plane (clouds only); job, Talks to the cloud provider: nodes, load balancers.

kubelet: lives on, Node; job, Starts, restarts and stops containers to match its node's Pods.

kube-proxy: lives on, Node (unless the network plugin replaces it); job, Programs Service routing on the node.

Container runtime: lives on, Node; job, Runs the containers, via the CRI.
