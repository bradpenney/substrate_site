---
title: "The Kubernetes Scheduler: How a Pod Picks a Node"
---

Substrate. Kubernetes, Under the Hood. The Kubernetes Scheduler: How a Pod Picks a Node.

[pause 1]

A Pod that stays in Pending after a rollout has no logs and no crash to read, because no container has started. The explanation is in one place: the Events section of kubectl describe pod, written by the component that failed to make a decision. That component is the scheduler, and its decisions follow rules precise enough to predict.

## Where You Might Have Seen This.

The scheduler is visible from the outside in a few familiar places:

A Pod stuck in Pending with an event like the expression on the page: the scheduler telling you, precisely, why every candidate was rejected. Taints on dedicated node pools (GPU nodes, spot instances): deliberately narrowing which Pods may land there. A StatefulSet or Deployment whose Pods always seem to spread across availability zones: a scoring preference doing exactly what it's configured to do.

node Selector kubernetes dot io slash os linux, present in many published manifests and charts: the simplest scheduling constraint, common enough to stop noticing.

## Same Problem, Cluster Altitude.

An operating system's scheduler (How the OS Scheduler Actually Decides) handles one shape of problem: many contenders, a shared resource (a CPU core), and a decision about who goes next. kube-scheduler handles the same shape one level up: many Pods, a fleet of Nodes, and a decision about which Pod belongs on which machine. Neither the kubelet nor the Pod makes this call. It's a dedicated control-plane component that watches the API server for Pods with no Node assigned and decides, one Pod at a time, where each goes.

In the figure: A Pod is placed in three steps. Filtering starts from all six nodes and removes the three that cannot run it: one without enough CPU left, one with a taint the Pod doesn't tolerate, and one whose labels don't match its node Selector. Scoring ranks the three feasible nodes, here 87, 64 and 52. Bind writes the winner, node-4, into the Pod's node Name. If no node survives filtering, the Pod stays Pending. The scores are illustrative.

Every unscheduled Pod goes through the same two phases:

Filtering: starting from every Node, discard any that cannot run this Pod: not enough unrequested CPU or memory for its requests, a taint it doesn't tolerate, a node Selector or required affinity rule that doesn't match, a port conflict, a volume it can't reach. What's left are the feasible Nodes.

Scoring: rank the feasible Nodes (each scoring plugin gives 0 to 100, and the scores are summed with weights) and pick the highest. This is where the best of several valid choices is decided: balancing resource use, spreading replicas across failure domains, and any preferences in the Pod spec.

The winner is then written into the Pod's spec dot node Name (the bind step), and that Node's kubelet takes over. If filtering leaves zero feasible Nodes, the Pod stays Pending, correctly reporting that no legal placement exists right now.

## Filtering: Taints, Tolerations, and Affinity.

Taints go on a Node and repel Pods; tolerations go on a Pod and permit a specific taint. This is the mechanism behind dedicated node pools: taint the GPU nodes, and only Pods that tolerate that taint are eligible to land there. A toleration only permits; to make the Pod go there, it also needs affinity (or a node Selector), which is why the example below has both.

Note one. Matches a taint of workload-type equals gpu No Schedule on the GPU node pool. Without it, filtering rejects those Nodes outright.

Note two. Required makes this a hard filter, not a preference: with no matching Node, the Pod stays Pending rather than landing somewhere else. Ignored During Execution means a label change on the Node after the Pod is running doesn't evict it.

Note three. The GPU itself is an extended resource, advertised by the GPU vendor's device plugin on each node, and filtered like CPU and memory: a Node with no free GPU is infeasible.

Each entry under tolerations is a Toleration, core or v1/types.go in the Kubernetes API source. The affinity field is an Affinity, core or v1/types.go: a small struct holding pointers to three much larger ones (Node Affinity, Pod Affinity, Pod Anti Affinity), one per kind of rule.

Taints have three effects: No Schedule (new Pods without a matching toleration don't land here; running ones are unaffected), Prefer No Schedule (the scheduler avoids the Node if it can), and No Execute (also evicts running Pods that don't tolerate it, optionally after a toleration Seconds grace).

A taint controls placement, not security. Any Pod can carry any toleration, so a taint keeps out only the Pods that don't ask; a team that wants GPU nodes can add the toleration to its own manifests. Reserving nodes for one tenant takes an admission policy that rejects the toleration (or the affinity) from everyone else, and even then the tenants' workloads still share the cluster's control plane and network.

Danger: Node Affinity Targets a Type of Node, Never a Specific Node.

Affinity should match a label describing a class of machine, carried by every interchangeable Node of that class: gpu-type a100, disk nvme-ssd, topology dot kubernetes dot io slash zone us-east-1a. Pinning a Pod to one Node's identity (kubernetes dot io slash hostname ip-10-0-1-42) is a production anti-pattern. That Node is a replaceable instance in a pool; the moment it's drained, rebooted or replaced, the Pod has nowhere to go and sits Pending indefinitely. If a workload needs specific hardware, give every Node of that type the same label and match the label, so any Node of the class, including one provisioned tomorrow, is a valid place to land.

## Scoring: Bin-Packing versus Spreading.

Among the Nodes that survive filtering, scoring plugins rank them. For resources, the Node Resources Fit plugin has two strategies that pull in opposite directions; a cluster's scheduler configuration picks one:

Least Allocated (the default): favors the Nodes with the most unrequested capacity, spreading load evenly and leaving headroom on every machine. Most Allocated: favors Nodes that are already busier, packing workloads tightly and leaving other Nodes empty, so an autoscaler can remove them: better bin-packing, lower cost, less headroom.

The strategy is set in the scheduler's own configuration file, which self-managed clusters control and managed services mostly don't (some expose a profile instead, such as GKE's optimize-utilization).

A separate mechanism, Pod topology spread constraints, serves a different goal: not balancing resource use, but putting replicas of the same workload in different failure domains (Nodes, zones), so one failure doesn't take out every replica. The scheduler applies a soft default (spread across Nodes and zones when it's cheap), but it's one score among several and never prevents two replicas sharing a Node. A topology Spread Constraints entry with when Unsatisfiable Do Not Schedule makes it a hard rule; the older pod anti-affinity can do the same, at more cost to the scheduler.

## When Nothing Fits: Priority and Preemption.

Filtering can leave zero feasible Nodes and the Pod can still run, if it matters more than something already running. Every Pod has a priority, a number taken from the Priority Class it names (priority Class Name), or 0 by default. When a Pod can't be placed, the scheduler looks for a Node where evicting lower-priority Pods would make room, and preempts them: they're deleted with their normal grace period, and the waiting Pod gets that Node.

Note one. Higher numbers win. Values above one billion are reserved for the cluster's own system-cluster-critical and system-node-critical classes.

Note two. The default. Never gives a Pod priority in the scheduling queue without letting it evict anything.

Preemption is a cluster-wide power: any team that can name a high Priority Class can evict another team's Pods. Platform teams therefore keep the classes few and restrict their use with a Resource Quota scoped by priority class, per namespace. A preempted Pod's events say so, which turns a puzzling disappearance into a readable one.

## Why This Matters for Platform Work.

Each of these mechanisms shows up in day-to-day operation:

Pending is the scheduler stating what it couldn't satisfy: read the Events. Insufficient cpu means the Node's allocatable CPU is already booked by requests (see Resource Requests and Limits), however idle the Node looks; untolerated taint is a placement rule, not a shortage. Same symptom, different fixes.

Taints keep general workloads off dedicated capacity. GPU, high-memory and spot pools are usually tainted, because a node Selector only attracts the Pods that set it, while a taint repels every Pod that doesn't tolerate it. It's placement policy, not isolation (see above). Replicas on the same Node are allowed unless something forbids it. The default spreading is a preference; a hard topology Spread Constraints rule is what guarantees a single Node failure can't take every replica.

A cluster autoscaler and the scheduler solve related but separate problems. The scheduler chooses only among existing Nodes; a Pod Pending for lack of room is the signal an autoscaler watches for, and adding a Node is its own control loop.

## Quick Recap.

kube-scheduler solves the operating system scheduler's problem one level up: many contenders, limited capacity, a decision about what runs where. Every unscheduled Pod goes through filtering (which Nodes can run it), then scoring (which of those is best), then bind. Taints repel; tolerations permit; affinity attracts. A taint is placement policy, not isolation.

Pending is readable: the Events name the filter that rejected each Node. Preemption lets a higher-priority Pod evict lower-priority ones when nothing fits, so Priority Class use belongs under quota. Scoring strategy (Least Allocated or Most Allocated) and spread constraints are opposing levers over cost, headroom and blast radius.
