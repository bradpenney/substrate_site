---
title: "Diagnosing Pod Failure States"
---

Substrate. Kubernetes, Troubleshooting. Diagnosing Pod Failure States.

[pause 1]

Most Pod problems announce themselves in the STATUS column of kubectl get pods, as one of a handful of words. Each maps to a small set of causes and one command that tells them apart, so reading the status correctly is most of the diagnosis.

The column mixes two things. Sometimes it shows the Pod's phase (Pending, Running; see Pods for the lifecycle); more often, when something's wrong, it shows the reason one container is waiting or last stopped (Crash Loop Back Off, Image Pull Back Off, OOM Killed). Keeping those apart is what makes the table below work.

In the figure: kubectl get pods, then read the STATUS column. Crash Loop Back Off: the container started, then crashed; run kubectl logs dash dash previous to read its last output, and check whether its Last State is OOMKilled: if yes, the memory limit killed it; if not, it is the app's own error. Pending: the scheduler rejected every node; run kubectl describe pod and read the Events. Image Pull Back Off: a registry or image problem, such as the name, tag or credentials; run kubectl describe pod. Running but unresponsive: an application problem, not a Kubernetes one; use kubectl logs or kubectl exec.

Here are six statuses and, for each one, what actually failed and the first command.

Crash Loop Back Off: what actually failed, The container starts, then exits, again and again; first command, kubectl logs pod dash dash previous.

Pending: what actually failed, The scheduler couldn't find a Node that qualifies; first command, kubectl describe pod pod (Events).

Image Pull Back Off or Err Image Pull: what actually failed, The Pod has a Node, but the image can't be pulled; first command, kubectl describe pod pod (Events).

Create Container Config Error: what actually failed, A ConfigMap or Secret the container references is missing; first command, kubectl describe pod pod (Events).

OOM Killed: what actually failed, The container exceeded its memory limit; first command, kubectl describe pod pod (Last State).

Running, but unresponsive: what actually failed, The container is alive; the application inside it isn't answering; first command, kubectl logs or kubectl exec.

## CrashLoopBackOff.

Crash Loop Back Off is not a Pod phase. It's a container's waiting reason: the container started, exited, was restarted, exited again, and the kubelet is now waiting before the next attempt.

What it tells you:

The image was pulled and the container started, so the problem is inside it, or in what it was given. It keeps exiting, whether in a second (a bad command or a missing setting) or after minutes (a crash under load, a failing liveness probe, a memory limit). The kubelet waits longer between restarts each time (the BackOff part), up to five minutes, so a loop that's been going a while restarts slowly.

What to do:

Kubectl get pods. See the status and the restart count.

Read Last State (its Reason and Exit Code) and the Events, which also record liveness probe failures.

The current run's output, which may be empty if it only just restarted.

The previous run's output, up to the crash. Usually the most useful of the four.

The exit code narrows it down. 1 (or another small number) is the application exiting with its own error; 137 means the container was killed with SIGKILL, by the memory limit (the Reason says OOM Killed) or by the kubelet after a failed liveness probe or a shutdown that ran past its grace period; 143 means it exited on SIGTERM. The most common causes: a missing or wrong environment variable, a wrong command or entrypoint, a configuration file the application expected that isn't mounted, or a dependency it refuses to start without.

## Pending: The Pod Won't Schedule.

A Pod stuck in Pending hasn't been placed on a Node yet: the scheduler looked at every Node in the cluster and found none that qualified. The Kubernetes Scheduler covers the two-phase filtering or scoring decision behind this; here, the diagnosis is simpler than the mechanism.

Possible causes:

No Node has enough unbooked CPU or memory for the Pod's requests (Insufficient cpu, Insufficient memory). Every eligible Node has a taint this Pod doesn't tolerate (untolerated taint). A node Selector or required affinity rule matches no Node. A PersistentVolumeClaim the Pod mounts doesn't exist, or isn't bound to a volume yet.

An image problem is not on this list: images are pulled after scheduling, by the Node's kubelet, so a bad image shows up as Image Pull Back Off instead (below).

Look at the Events section at the bottom: for scheduling failures specifically, it lists exactly how many Nodes were rejected and why (for example, the expression on the page).

## ImagePullBackOff.

The Pod was scheduled, but its Node's kubelet couldn't pull the container image. The status first reads Err Image Pull (the attempt failed), then Image Pull Back Off (waiting before retrying). The Pod's phase is still Pending, because no container has started, which is why the two are easy to confuse; the STATUS column shows the more specific reason.

Possible causes: a wrong image name or tag, a private registry without pull credentials (an image Pull Secrets entry, or one on the Pod's service account), a policy that blocks the registry, or a Node that can't reach it.

The Events at the bottom show the pull error. Its wording varies by registry and runtime, but not found points to the name or tag, and unauthorized or 403 Forbidden points to credentials.

A close relative is Create Container Config Error: the image is fine, but the container references a ConfigMap or Secret (or a key in one) that doesn't exist in the namespace. The Events name the missing object.

## OOMKilled.

kubectl get pods shows RESTARTS climbing (and STATUS showing OOM Killed briefly, then Crash Loop Back Off), and kubectl describe pod shows Reason OOM Killed under the container's Last State. The container tried to use more memory than its resources dot limits dot memory allows, and the kernel's out-of-memory (OOM) killer, the mechanism from Swap and the OOM Killer applied to one container's cgroup instead of the whole Node, killed it.

It's the Reason that proves an OOM kill, not the exit code: 137 only says the process got SIGKILL, which a failed liveness probe or an overrun shutdown also produce.

Look at Last State under the specific container, not the Pod's Events: OOM Killed is a reason recorded per container.

Compare current usage with the limit, remembering that kubectl top shows a recent average; the short spike that triggered the kill can be invisible in it, the same trap Resource Requests and Limits covers for CPU.

Possible causes: a limit too low for legitimate peak usage, a memory leak that grows over the container's lifetime, or a startup or batch step that briefly needs far more than the steady state. Confirm which before raising the limit: on a leak, a higher limit only delays the same kill.

A Pod can also be evicted for memory, which is different: the Node as a whole ran short, and the kubelet stopped whole Pods (status Evicted), rather than the kernel killing one container at its limit. Resource Requests and Limits covers who goes first.

## Running, but the App Doesn't Respond.

kubectl get pods shows Running and 1 slash 1 ready, but requests to the application fail.

This means: the container is alive and, as far as Kubernetes can tell, ready. Without a readiness probe, ready means only the process started, so the application may not be listening on the expected port yet, may be listening on a different one, or may be answering with errors. (Health Checks and Probes is how to make ready mean more.)

Look for startup errors, and for the port the application says it's listening on.

Look around inside: is the process running, and does it answer locally? Minimal images often have no shell; kubectl debug attaches a temporary container with tools instead (Debug Running Pods).

If the application answers inside the Pod but not through its Service, the problem has moved to the Service; Services walks through that case.

## Why This Matters for Platform Work.

Each status points at a different part of the system, which is why the first command matters more than the first guess.

The STATUS column is a starting point, not a diagnosis. Pending and OOM Killed look alike in a table, but point to different subsystems (the scheduler's placement decision, the kernel's memory enforcement) with different fixes. The Events and Last State in kubectl describe pod beat guessing. Every status here has a specific, readable explanation waiting there. Events are kept for only about an hour by default, so read them early.

Give it more resources fixes exactly one of these (an undersized memory limit). A Crash Loop Back Off from a missing environment variable, or a Pending from an untolerated taint, won't move no matter how much CPU or memory it gets.

## Quick Recap.

Crash Loop Back Off describes a repeating pattern, not a root cause: always check Last State's Reason underneath it. Pending is the scheduler reporting zero feasible Nodes: Events names exactly which filter rejected each one. Image Pull Back Off means the Pod has a Node but not its image: name, tag, credentials or reachability, named in Events. Create Container Config Error is a missing ConfigMap or Secret.

OOM Killed is the kernel enforcing a memory limit, the same mechanism as a Linux host running out of memory, scoped to one container. Exit code 137 alone only means SIGKILL. Running with no response means the failure has moved from what Kubernetes can see into the application: kubectl logs and kubectl exec from here.
