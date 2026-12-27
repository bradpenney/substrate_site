---
title: "Deployments: Scaling and Self-Healing"
---

Substrate. Kubernetes, Workloads. Deployments: Scaling and Self-Healing.

[pause 1]

In production, almost nobody creates Pods directly. They create a Deployment, and the Deployment creates and replaces the Pods.

That matters beyond convenience. A Deployment is what brings an application back after a node fails in the night, without anyone being paged, and what lets a new image ship without a maintenance window. Every team calling the application's Service depends on both.

## The Controller Loop: The Secret Sauce.

Kubernetes works on a desired-state model:

You say: I want 3 copies of my web app running. (desired state). The Deployment controller looks at the cluster and sees 0 copies. (current state). The controller creates 3 Pods. (action).

The loop never stops. If a node dies and takes a Pod with it, the count drops to 2, and a replacement starts on a healthy node with no human involved. (Strictly, it's the Deployment's ReplicaSet that counts Pods; the next section explains the layering.) This is self-healing, and it's why naked Pods aren't a production pattern: nothing is watching them.

In the figure: A loop run by the Deployment controller. Observe: 2 Pods are running. Compare: desired 3 is not current 2. Act: create 1 Pod. Watch again, with no human involved, and repeat forever. Desired state, replicas: 3, is authored in Git, published as an OCI artifact and applied by a Git Ops controller such as Flux. When a node dies and takes a Pod with it, the next observation sees 2 and the loop puts the third back.

A warning: In practice: GitOps applies this, and manual changes don't stick.

Every example on this page uses kubectl apply dash F directly, because that's the fastest way to learn what a Deployment does. In production, the applying is done by a controller such as Flux, reconciling on a loop. The configuration is authored in Git, then packaged and pushed to an Open Container Initiative (OCI) registry as an artifact, and that artifact is what the cluster pulls, so the cluster doesn't depend on a Git host being reachable. It's the same controller loop shown above; only the thing putting the manifest in front of the API server changes.

The consequence: if a resource is under Flux's control, editing it directly (kubectl edit, kubectl scale, kubectl set image, any of it) only lasts until the next reconcile. Flux compares live state back to the artifact on its own schedule and overwrites the drift, silently, whether or not the change was intentional. It reverted my fix is expected behavior here, not a bug.

For an emergency where a manual change has to last (a live incident, a debugging session), suspend reconciliation first:

The code is on the page.

A suspended Kustomization stops correcting drift in both directions: Flux won't undo your change, and it won't notice anything else that changes underneath you either. Treat suspension as a narrow, deliberately temporary window, and resume it the moment the incident's over. If this workflow is new to you, Your Flux Workflow walks through it.

## Deployments, ReplicaSets, and Pods.

A Deployment doesn't manage Pods directly: it manages a ReplicaSet, which manages the Pods.

The ReplicaSet's only job is keeping the right number of Pods running. The Deployment's job is managing which version of those Pods should exist.

In the figure: A Deployment with image web port 1 dot 2 manages two Replica Sets. The Replica Set for web port 1 dot 1 is scaled to 0 and kept so a rollback needs no rebuild; its three Pod slots are empty. The Replica Set for web port 1 dot 2 is the current version and runs 3 Pods.

Why the extra layer? When the Pod template changes (a new image, say), the Deployment creates a new ReplicaSet for the new version and scales the old one down. Two ReplicaSets side by side, briefly, is what makes rolling updates and quick rollbacks possible; ReplicaSets Under the Hood covers the handoff in detail.

## Creating a Deployment.

The smallest Deployment worth running looks like this:

Note one. The API group for workload controllers (Deployments, ReplicaSets, StatefulSets).

Note two. The desired number of Pod replicas.

Note three. Which Pods this Deployment owns: the same label selectors Services use. It can't be changed after the Deployment is created.

Note four. The Pod template: everything below template is stamped onto each Pod.

Note five. The template's labels must match the selector above; the API server rejects a Deployment where they don't.

Note six. The container image. Changing anything in the template, usually this, triggers a rolling update.

replicas, selector, template, and the rolling-update controls further down are all fields on one real Go struct: Deployment Spec, apps or v1/types.go in the Kubernetes API source.

A production Deployment also sets resources (what the scheduler books and the kernel enforces) and probes (how Kubernetes knows a Pod is ready for traffic) in the same container block. Each has its own article: Resource Requests and Limits and Health Checks and Probes.

## Rolling Updates: Zero Downtime.

Moving from nginx port 1 dot 21 to nginx port 1 dot 22 doesn't mean deleting everything and starting over. A Deployment performs a rolling update: it starts some new Pods, waits for them to become ready, removes some old ones, and repeats until only the new version remains. How many at a time is set by max Surge and max Unavailable, below.

Whether callers see a gap depends on two things the Deployment can't supply itself. Ready only means something if the container has a readiness probe; without one, a Pod counts as ready the moment its container starts, before the application can answer, and traffic arrives too early. And the old Pods have to shut down gracefully: finish their in-flight requests when sent SIGTERM instead of dropping them. Health Checks and Probes covers both.

The production path is declarative: edit the manifest and apply it. The change is in Git, reviewable and revertible:

The code is on the page.

Caution (Modifies Resources): a dev shortcut, not the production path:

The command is on the page.

This does the same thing imperatively. It's fine for a quick test on a scratch cluster, but it changes nothing in Git: the next apply of the manifest, or Flux's next reconcile, quietly puts the old image back. Treat it the way you'd treat editing a file directly on a server.

## Controlling Rollout Speed.

The default pace is a reasonable guess, not a rule. Two fields trade speed against capacity and availability:

Note one. Rolling Update is the default. Recreate stops every old Pod before starting new ones, which means downtime; it exists for applications that can't run two versions at once.

Note two. How many Pods may exist above replicas during the rollout. A percentage rounds up.

Note three. How many of the replicas may be unavailable during the rollout. A percentage rounds down.

Why these get tuned: max Surge costs capacity: 2 extra Pods means 2 extra Pods' worth of CPU and memory the scheduler has to find right now, on a cluster other teams are scheduling onto too. max Unavailable costs availability: during the rollout, fewer replicas serve traffic. The defaults (25 percent each) are a reasonable start; for anything user-facing, set max Unavailable 0 so capacity never drops, as long as max Surge stays above 0 (both can't be 0).

## Rollback: The Panic Button.

A Deployment keeps its previous ReplicaSets (10 by default, set by revision History Limit), so a bad rollout can be reversed without rebuilding anything:

Safe (Read-Only): rollout history. Caution (Modifies Resources): rollout undo.

CHANGE-CAUSE is copied from the Deployment's kubernetes dot io slash change-cause annotation, so setting that annotation in the manifest alongside each change gives the history meaning. (Old guides use kubectl dash dash record for this; the flag is deprecated.)

Puts the previous revision's Pod template back. It's a normal rolling update in reverse: the kept ReplicaSet scales up as the current one scales down, so it takes about as long as a rollout, minus any image build.

Or go back to a specific revision.

How a rollback fits depends on who applies the cluster's configuration. Applied by hand, rollout undo is the quick way back. Under Flux, it lasts only until the next reconcile, which re-applies the manifest with the bad image. The rollback that sticks is a git revert of the change, published as a new artifact. In an incident, rollout undo with the Kustomization suspended buys time while the revert goes through; the revert is still the fix.

## Scaling Deployments.

Scaling is a change to replicas, and the production path is the same as for an image: change the number in the manifest and apply it.

Caution (Modifies Resources): a dev shortcut:

The command is on the page.

Fine for more capacity for this load test, right now. It lasts until the next apply or reconcile, which resets replicas to the manifest's number.

Autoscaling: a HorizontalPodAutoscaler (HPA) adjusts replicas automatically, here to keep average CPU use near 80 percent of what the Pods request:

Note one. The Deployment whose replicas this HPA controls.

Note two. A percentage of the Pods' CPU requests, which is why an HPA can't work on containers without them (Resource Requests and Limits). It also needs the cluster's metrics-server installed.

Once an HPA owns replicas, remove replicas from the Deployment's manifest. Otherwise every apply, and every Flux reconcile, resets the count to the manifest's number and fights the autoscaler. (Removing it from a running Deployment drops it to the default of 1 at the next apply, so do it with the HPA already in place and expect a brief dip.)

## Working with Deployments.

The commands from this article, gathered as a reference and grouped by how much each can affect:

The code is on the page.

A warning: Blast Radius: Deleting a Deployment.

Deleting a Deployment deletes its ReplicaSets and every Pod they own. A Service that routed to those Pods now has no endpoints, and callers get connection failures, not a graceful error. Check the name and your context before running it. On a cluster Flux manages, a Deployment deleted by hand comes back at the next reconcile; removing it for good means removing it from Git.

## Quick Recap.

Here are seven objects and, for each one, the purpose.

Pod: Atomic unit of execution.

ReplicaSet: Ensures the correct number of Pods exist.

Deployment: Manages versions, rollouts, and rollbacks.

Rolling Update: Gradual replacement, old version, then new; no downtime only with readiness probes and graceful shutdown.

Rollback: rollout undo reuses a kept ReplicaSet; under GitOps, git revert is what makes it stick.

Self-Healing: Automatic Pod replacement on failure.

HPA: Owns replicas once in place; remove replicas from the manifest.
