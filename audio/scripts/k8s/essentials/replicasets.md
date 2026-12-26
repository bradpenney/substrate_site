---
title: "ReplicaSets Under the Hood"
---

Substrate. Kubernetes, Workloads. ReplicaSets Under the Hood.

[pause 1]

Creating a Deployment automatically creates a ReplicaSet behind it. So what does a ReplicaSet actually do, and why does Kubernetes bother with the extra layer?

Short answer: a ReplicaSet is deliberately simple. It has two inputs, a target count and a selector for finding Pods, and one job: make the number of matching Pods equal the count. It has no memory of versions and no rollout logic. Everything below follows from that narrowness: what a controller this simple is good at, what it can't do (hence the Deployment), and what goes wrong when one of its two inputs is wrong.

In the figure: Three frames. Steady: desired 3, current 3. A Pod crashes: desired 3, current 2, one slot is gone. Replaced: the Replica Set controller notices the gap and creates a new Pod, so current is 3 again. No one runs a command.

## What ReplicaSets Do.

A ReplicaSet has one responsibility: maintain a stable set of replica Pods.

You want 3 Pods running? It makes that true. A Pod crashes? It creates a replacement. Too many Pods somehow exist? It deletes the extras.

Think of it as a thermostat, not a manager: it doesn't know or care about application versions, rollout strategy, or history. It watches a number and corrects toward it, continuously.

A controller that simple can't do everything a release needs, which is why it isn't the resource you create directly.

## ReplicaSet versus Deployment.

ReplicaSet.

Purpose: Maintain a steady Pod count.

When you'd touch it: Almost never directly.

Deployment.

Purpose: Manage ReplicaSets, plus versioning.

When you'd touch it: Always, in production.

Why the separation exists: a ReplicaSet only knows how to hold a count steady. It has no concept of old version versus new version. A Deployment adds that layer: when you change the image, it creates a new ReplicaSet for the new Pod template and scales the old one down, coordinating the handoff. Splitting these means each controller has exactly one job.

Note one. The desired Pod count.

Note two. How the ReplicaSet finds the Pods it's responsible for.

Note three. The Pod spec it stamps out to reach that count.

Those three fields are the actual Replica Set Spec struct in the Kubernetes API source: Replicas, Selector, Template, apps or v1/types.go. The YAML is a serialized view of that Go struct.

A warning: The selector must match the template's labels.

selector must match the labels under template dot metadata dot labels, and the API server enforces it: a ReplicaSet (or Deployment) whose template labels don't satisfy its own selector is rejected, with an error that the selector does not match template labels. What the API server can't catch is the reverse problem, covered under troubleshooting: a selector that also matches Pods you never meant it to.

## How a Deployment Uses Its ReplicaSet.

Count and selector are all a ReplicaSet ever sees; the Deployment decides what values to give it. Applying a Deployment named web with replicas 3 and the image nginx port 1 dot 21 creates three layers of objects:

Deployment (web). ReplicaSet (web-7c5ddbdf54): the Deployment's name plus a hash of the Pod template, which the Deployment also adds to the ReplicaSet's selector and its Pods as the pod-template-hash label, so two versions' ReplicaSets never claim each other's Pods. 3 Pods (web-7c5ddbdf54-xxxxx).

Safe (Read-Only):

## Rolling Updates: Two ReplicaSets, Briefly.

That single ReplicaSet is the steady state. Changing the image to nginx port 1 dot 22 in the Deployment's manifest and applying it is where the split between the two controllers earns its keep:

The old ReplicaSet isn't deleted; it's scaled to zero and kept. That's the whole mechanism behind a rollback:

Caution (Modifies Resources):

Nothing is rebuilt: the old ReplicaSet still holds the previous version's exact template. (On a cluster Flux manages, Deployments covers why the undo also needs a Git revert.)

## When You'd Touch a ReplicaSet Directly.

Almost never in production. The two legitimate cases:

Static replication with no updates, ever. Rare: changing the template of a bare ReplicaSet doesn't touch its running Pods, so updating means deleting and recreating Pods by hand, which is what a Deployment automates.

Debugging. What a ReplicaSet reports is often the fastest way to understand why a Deployment is stuck; see below.

## ReplicaSet Behavior.

Three scenarios show the one job, matching a count, from different directions: succeeding on its own, being fought, and being switched off.

## Self-Healing.

The job succeeding on its own:

DANGER (Destructive): deletes one Pod; safe to try only on a scratch Deployment.

## Manual Scaling (Don't, in Production).

The job being overruled:

Caution (Modifies Resources):

Bypasses the Deployment, which notices within seconds and sets the count back.

The Deployment owns its ReplicaSet's replica count, so a change made one layer down is overwritten almost immediately. It's the same mistake as editing a Pod that a ReplicaSet manages: changing state a controller considers its own. The count belongs in the Deployment's manifest.

## Orphaned Pods.

And the job switched off, deliberately:

DANGER (Destructive):

Blast radius: an orphaned Pod is a naked Pod: nothing replaces it if it's deleted or its node fails. Orphaning exists for one deliberate move, handing Pods to a new controller. A new ReplicaSet whose selector matches them adopts them (sets itself as their owner) instead of starting fresh ones.

## Troubleshooting ReplicaSets.

Every failure below traces back to one of the two inputs: the count isn't being met, or the selector isn't matching what you expect (the same query mechanism as in Labels and Selectors, applied to a ReplicaSet instead of a Service).

## Pods Not Starting.

A count problem: the ReplicaSet knows it's short, but something stops it closing the gap.

Safe (Read-Only):

Two kinds of cause look different here. If the ReplicaSet couldn't create a Pod at all (a namespace quota refused it, or Pod Security rejected its settings), the error is in these events and no Pod exists. If it created the Pod but the Pod won't run (an image that can't be pulled, no node with room for its resources dot requests), the Pod exists, and kubectl describe pod has the details (Resource Requests and Limits, Diagnosing Pod Failure States).

## Wrong Number of Pods.

Also a count problem, seen from the ReplicaSet's own status:

Safe (Read-Only):

## Pods Not Managed by the ReplicaSet You Expect.

And the other input: the selector, not matching what you assumed.

The fix is to align the label; the ReplicaSet is doing exactly what it was told.

The opposite mistake is worse. A ReplicaSet adopts any Pod that matches its selector and has no owner, including a naked Pod someone created by hand with app web. Adopted Pods count toward replicas, so if the count is now too high, the ReplicaSet deletes Pods to correct it, and the one it deletes may be yours. Keep selectors specific to one workload, and don't create Pods by hand with labels a controller selects on.

## Quick Recap.

ReplicaSet: Maintains desired Pod count.

Deployment: Manages ReplicaSets for versioning and updates.

Selector: How a ReplicaSet finds its Pods.

Template: Pod spec used to create new Pods.

Self-Healing: Automatic replacement of failed Pods.

Rolling Update: Two ReplicaSets, briefly; the old one scaled to 0 and kept for rollback.

Adoption: A ReplicaSet takes ownership of any unowned Pod its selector matches.

Orphaning: dash dash cascade orphan deletes the owner and leaves its Pods running, unowned.
