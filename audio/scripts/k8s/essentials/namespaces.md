---
title: "Namespaces: The Boundary Everything Else Is Scoped To"
---

Substrate. Kubernetes, Core Objects. Namespaces: The Boundary Everything Else Is Scoped To.

[pause 1]

Almost every object covered so far (Pods, Services, ConfigMaps, Secrets) lives inside a namespace. Namespaces let many teams share one cluster without their object names colliding, let one cluster hold dev and staging side by side, and give the platform team a unit to attach quotas and access rules to.

A namespace is less of a wall than it looks. By default it separates names and nothing else: Pods in different namespaces can still talk to each other, and a namespace grants no permissions of its own (The Soft-Boundary Reality below has the details). Isolation comes from the policies attached to it, and this article covers where the boundary stops and what's added to make it real.

What You'll Learn.

By the end of this article, you'll understand:

What a namespace scopes, and the cluster-wide objects it doesn't. Why namespaces exist: name collisions, multi-tenancy, environment separation. Creating and targeting namespaces, declaratively and from the command line. ResourceQuotas and LimitRanges: keeping one tenant from starving the others.

Cross-namespace DNS: reaching a Service in another namespace. The soft-boundary reality: why access rules, network policies and Pod Security are the real walls. Deletion blast radius: what deleting a namespace takes with it.

In the figure: A cluster holds three namespaces. team-a and team-b each have their own Pods, Deployments, Services, Config Maps, Secrets and Persistent Volume Claims. kube-system holds cluster components such as Core DNS, kube-proxy and the network plugin's agents, and is marked hands off. Outside every namespace sit the cluster-scoped resources, one global copy shared by everyone: Nodes, Persistent Volumes, Storage Classes, the Namespaces themselves, Cluster Roles and Custom Resource Definitions. kubectl api-resources dash dash namespaced false lists them.

## What a Namespace Actually Scopes.

A namespace is a scope for the names of namespaced API objects. Two teams can both have a Deployment named web-app in different namespaces, because an object's full identity is namespace slash name.

Inside a namespace.

Each namespace has its own set.

Pods, Services, Deployments, ReplicaSets, StatefulSets, Jobs. ConfigMaps, Secrets, ServiceAccounts. PersistentVolumeClaims, Ingresses, NetworkPolicies, ResourceQuotas, LimitRanges.

Cluster-scoped.

Outside every namespace: one shared set for the whole cluster.

Nodes, PersistentVolumes, StorageClasses. Namespaces themselves. ClusterRoles and ClusterRoleBindings, CustomResourceDefinitions.

A quick way to see which is which:

Safe (Read-Only):

Every resource type that lives in a namespace.

Every cluster-scoped type. For these, dash N does nothing, and a change affects every team.

## Why Namespaces Exist.

Namespaces solve three overlapping problems.

## Name collisions.

Without namespaces, every object name would have to be unique across the whole cluster, which stops working as soon as two teams share it. Namespaces make team-a slash web-app and team-b slash web-app two separate objects.

## Multi-tenancy on a shared cluster.

This is the reason that matters most in operation. One cluster serves many tenants (teams, environments, or both), each with a namespace, and the platform team attaches the controls to it: access rules, resource quotas, network policies and Pod Security levels all apply per namespace. Give team-c a namespace is shorthand for setting all of those up.

## Environment separation.

dev and staging as namespaces in one cluster is common: the same manifests, applied to a different namespace. It's cheaper than separate clusters, but a namespace is a soft boundary (see below), and the cluster's control plane, nodes and upgrades are shared. Production usually gets its own cluster, so that a mistake in dev can't reach it.

## The Default Namespaces.

Every cluster starts with four namespaces:

default: Where objects land when no namespace is given; avoid it for real work.

kube-system: The cluster's own components: CoreDNS, kube-proxy, the network plugin's agents.

kube-public: Readable by everyone, even unauthenticated clients; holds cluster bootstrap information.

kube-node-lease: One Lease object per node, its heartbeat to the control plane.

Safe (Read-Only):

Kubectl get namespaces.

Danger: kube-system is the cluster's life support.

kube-system runs the components that make the cluster work. Deleting or changing objects here can take down DNS, networking or the cluster itself for every team, not just yours. Read it to understand your cluster; change it only if you own the cluster's operation, and then through the same reviewed manifests as everything else.

## Creating Namespaces.

A namespace is an object like any other, created from a manifest.

## Declaratively (the default).

Keeping the namespace's manifest in Git matters because of its labels, which other policies select on: network policies, Pod Security levels, cost reports:

Note one. Labels on a namespace are how network policies and tools select it. The control plane also adds kubernetes dot io slash metadata dot name team-a-dev to every namespace itself, so any namespace can be selected by name.

Note two. Pod Security Admission reads this label and rejects Pods in the namespace that don't meet the restricted standard (covered below).

Notice what a namespace doesn't have: Namespace Spec, core or v1/types.go in the Kubernetes API source holds a single field, Finalizers. A namespace enforces nothing itself; quotas, limits and policies are separate objects that point at it.

Caution (Modifies Resources):

Kubectl apply dash F namespace dot yaml.

On a shared cluster, creating namespaces is usually the platform team's job, and your account may not be allowed to. kubectl create namespace team-a-dev does the same from the command line, without the labels, so it's for scratch clusters only.

## Targeting the Right Namespace.

Every kubectl command runs against some namespace. Looking in the wrong one is the usual cause of my resources vanished: they're fine, in the namespace you aren't looking at.

Safe (Read-Only):

Kubectl get pods dash N team-a-dev. One specific namespace.

Kubectl get pods dash capital eh. Every namespace you're allowed to read.

The default namespace of your current context. No output means default.

To stop typing dash N on every command, set the default namespace for the current context. It changes only your own kubeconfig file, not the cluster:

From now on, commands without dash N target team-a-dev.

kubens, from the kubectx project, does the same in fewer keystrokes and lists the namespaces to choose from.

Manifests usually leave namespace out, so that the same files can be applied to dev and staging; the namespace comes from Kustomize's namespace setting, the Flux Kustomization that applies them, or dash N. Set it in the manifest only for an object that must always live in one place.

## Requests versus Limits: Floor and Ceiling.

The quota and limit range below are written in terms of two per-container settings:

requests is what the scheduler books for the container on a node: a node is full when its bookings add up to its capacity, however busy it really is. limits is the ceiling enforced while the container runs: above its CPU limit it's slowed down (throttled), above its memory limit it's killed (OOM Killed).

A namespace's quota caps the sum of those settings across every container in it. The per-container side, including why a CPU limit can throttle a Pod whose average usage looks low, is covered in Resource Requests and Limits.

## Resource Quotas: Stopping One Tenant from Eating the Cluster.

A namespace with no quota can keep adding Pods until the cluster runs out of capacity, and on a shared cluster that's every team's problem. A Resource Quota caps the namespace's total:

Note one. The CPU requests of all containers in the namespace can't add up to more than 10 CPUs.

Note two. Counts matter too: a misconfigured controller can create Pods in a loop without using much CPU.

The hard block is one field, Hard, on Resource Quota Spec, core or v1/types.go in the Kubernetes API source. The struct's other fields, scopes and scope Selector, apply a quota to only some Pods, such as those of one priority class.

Safe (Read-Only):

Shows Used against Hard for each resource.

A warning: A quota rejects Pods, and the error isn't where you look.

Once a quota covers requests dot cpu or limits dot memory, every new Pod in the namespace must set that value, and a Pod that would take the namespace over its quota is rejected. Rejected means the API server refuses to create the Pod at all, so there's no Pending Pod to describe. For a Deployment, the error appears in the events of its ReplicaSet (kubectl describe replicaset), which keeps retrying, while the Deployment shows fewer ready replicas than it asked for. A Limit Range (next) fills in defaults so that Pods without resource settings aren't rejected.

## LimitRanges: Defaults and Guardrails per Container.

A Resource Quota caps the namespace total; a Limit Range sets per-container defaults and bounds, so that Pods without resource settings still satisfy the quota:

Note one. Becomes the container's limit if it doesn't set one.

Note two. Becomes the container's request if it doesn't set one, which is what lets it pass the quota.

default, default Request, and the max and min bounds described next are all fields on Limit Range Item, core or v1/types.go in the Kubernetes API source; a Limit Range Spec is a list of them.

A Limit Range can also set max and min, rejecting any container that asks for more or less. Defaults are applied only when a Pod is created, so changing a Limit Range doesn't touch running Pods. A quota plus a limit range is the usual baseline a platform team gives every tenant namespace.

## Cross-Namespace Communication.

A Service's short name only resolves within its own namespace. From another namespace, the name needs the Service's namespace added: service. namespace works, and the fully qualified form is service. namespace.svc dot cluster dot local.

There are two to cover here: Same namespace and Different namespace.

First: Same namespace.

The short name resolves because the caller is in the same namespace.

Second: Different namespace.

The fully qualified domain name (FQDN). backend-svc dot team-b works too; the full form can't be confused with anything outside the cluster.

Services covers how those names are resolved. Nothing about the call needs a permission: any Pod can look up and connect to a Service in any namespace, which leads to the next section.

## The Soft-Boundary Reality.

By default, a Pod in one namespace can reach Pods and Services in every other namespace. The namespace scopes names and gives policies something to attach to. It doesn't separate network traffic, and it restricts nothing on its own.

Isolation comes from three kinds of policy, each attached to the namespace:

Role-based access control (RBAC) equals who can touch the objects.

RBAC decides which users and service accounts may read or change which objects in a namespace. A Role lists the allowed actions; a RoleBinding grants it to someone in that namespace. (Using RBAC Authorization).

NetworkPolicies equals who can talk to whom.

Until a NetworkPolicy selects a Pod, any Pod can connect to it. A policy lists the traffic a Pod accepts, and everything else is dropped, so it's how team-a is stopped from reaching team-b's Pods. It only works if the cluster's network plugin enforces it; most do, check yours. (Network Policies).

Pod Security equals what a Pod may do.

Pod Security Admission reads a label on the namespace and rejects Pods that ask for more than the level allows: privileged (anything), baseline (blocks known escalations such as host access), or restricted (non-root, no added capabilities). Without it, anyone who can create a Pod in the namespace can ask to run it privileged, with access to the node itself. (Pod Security Standards).

A warning: Why this matters when you're carving up a cluster.

If two tenants must not reach or affect each other, a separate namespace is the start: they also need access rules, network policies, Pod Security and quotas. Even then they share nodes, the kernel and the control plane, so tenants that don't trust each other (customers, say) usually get separate clusters. A namespace organizes and anchors policy; it isn't a firewall.

## Deletion Blast Radius.

A namespace is deleted as one object, but the delete reaches everything inside it.

Danger: Deleting a namespace deletes everything in it.

kubectl delete namespace team-a-dev deletes every object inside it: Pods, Services, Deployments, ConfigMaps, Secrets, PersistentVolumeClaims. Deleting a claim can delete its volume and the data on it too, if the storage class's reclaim policy is Delete, which it usually is. There is no undo. Check the name and your context first; on a cluster that Flux manages, recreating the namespace's objects is a reconcile, but the data in its volumes is gone.

DANGER (Destructive):

Kubectl delete namespace team-a-dev.

A namespace that stays in Terminating is waiting on a finalizer: some controller has to finish cleaning up an object inside before the delete can complete. kubectl get namespace team-a-dev dash O yaml shows which objects are holding it up in its status dot conditions. Removing finalizers by hand to force it through skips that cleanup, and can leave cloud resources such as load balancers behind.

## Quick Recap.

Here are nine concepts and, for each one, what to know.

Namespace: A scope for the names of namespaced objects, and the anchor for tenant policies.

Namespaced or cluster-scoped: kubectl api-resources dash dash namespaced true (or equals false).

default: Where objects land when no namespace is set; avoid it for real work.

kube-system: The cluster's own components; changes there affect every team.

ResourceQuota: Caps a namespace's total requests, limits and object counts; rejects Pods over it.

LimitRange: Per-container defaults and bounds, applied when a Pod is created.

Cross-namespace DNS: service dot namespace, or service dot namespace dot svc dot cluster dot local.

Soft boundary: A namespace alone isolates nothing; RBAC, NetworkPolicies and Pod Security do.

Deletion: Deletes everything inside, volumes' data included; no undo.
