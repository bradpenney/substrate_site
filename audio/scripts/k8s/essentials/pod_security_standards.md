---
title: "Meeting Pod Security Standards"
---

Substrate. Kubernetes, Security Essentials. Meeting Pod Security Standards.

[pause 1]

A Pod that ran for months on one cluster can be refused by the next, before it starts:

The page shows it.

It says Forbidden, but this isn't about who you are. You were allowed to create a Pod; this Pod wasn't acceptable. The check is Pod Security Admission, it's built into Kubernetes, and it compares each new Pod with one of three published profiles, the Pod Security Standards.

That makes it a contract with two sides. The namespace states what it will accept, and the Pod shows that it complies. This article takes the Pod's side first, because that's where the error lands, and then the namespace's: how to turn the check on without breaking what's already running.

What You'll Learn.

By the end of this article, you'll understand:

Three profiles, and which one to aim for. How to turn a rejection into a fix, clause by clause. Why a Deployment can succeed while its Pods are refused. How to turn enforcement on for a namespace that's already in use.

## Three Profiles, Each Inside the Last.

The profiles are cumulative: each one allows less than the one before.

In the figure: Three nested boxes. The outermost, privileged, allows anything and is for node agents and storage drivers. Inside it, baseline blocks the known ways out: privileged containers, the host's network and process namespaces, and host Path volumes. Innermost, restricted also requires running as a non-root user, dropping all capabilities, no privilege escalation and a seccomp profile. An arrow points at restricted: aim here for applications.

Privileged has no restrictions. It's for software that manages the node itself, such as network plugins and storage drivers, in namespaces of their own. Baseline blocks the well-known ways out of a container: privileged true, the node's network and process namespaces, and host Path volumes, which mount the node's own files. Most ordinary images pass without changes.

Restricted also requires the Pod to give up what it doesn't need, explicitly. Most images need a few lines of YAML to pass.

Aim for restricted for anything you wrote. The four things it asks for are four of the five settings in Securing Your Containers.

## From Rejection to Fix.

Each clause of the message has two parts: the rule that failed, and in brackets the container and field that would satisfy it. The fixes are mechanical:

allow Privilege Escalation not equal false: add this, allow Privilege Escalation false; where, Every container.

unrestricted capabilities: add this, the expression on the page; where, Every container.

run As Non Root not equal true: add this, run As Non Root true; where, The Pod, once.

seccomp Profile: add this, seccomp Profile type Runtime Default; where, The Pod, once.

restricted volume types: add this, Replace host Path and similar with empty Dir, a ConfigMap, a Secret or a PersistentVolumeClaim; where, spec dot volumes.

Every container includes init containers and any sidecar that something else injected. When a Pod you've hardened is still refused, read the container names in the brackets: it's usually one you didn't write.

With all of it in place:

Note one. Not required, as long as the image's own user isn't root. Zero is refused.

Note two. Restricted lets you add back exactly one: NET BIND SERVICE, for binding low ports.

Note three. Not checked by any profile, which surprises people. Set it anyway.

Find out before you merge.

A server-side dry run goes through the same check and creates nothing. It needs the same permission as creating the Pod for real:

The command is on the page.

Run it on the Pod itself. For a Deployment, a clean result can mislead you, which is the next section.

## The Deployment That Succeeds and Does Nothing.

This is the version of the problem that costs people an afternoon. You apply a Deployment, Kubernetes accepts it, and no Pods appear.

In the figure: A Deployment is accepted, with a warning at most. It creates a Replica Set, which is accepted. The Replica Set tries to create a Pod, and Pod Security Admission refuses it. The error is recorded as a Failed Create event on the Replica Set, so kubectl apply reports success and the Deployment shows zero of two ready.

Enforcement applies to Pods and to nothing else. The refusal goes to whatever tried to create the Pod, so that's where to look:

The code is on the page.

The remedy is on the namespace's side of the contract: a second mode that does speak up early.

## The Namespace's Side.

A namespace states its terms in labels. Three modes can each be set to a profile, separately:

enforce refuses a Pod that violates the profile. warn accepts it, and prints a warning to whoever applied it. This one also checks Deployments, Jobs and the like. audit accepts it, and notes the violation in the cluster's audit log.

Setting warn along with enforce closes the gap above: the Deployment is still accepted, but the person applying it is told what's coming.

Note one. The profiles gain rules over time. Pinning the version means a cluster upgrade can't start refusing Pods that were fine the day before.

Note two. Warnings follow the newest rules, so you hear about a change before you have to act on it.

## Turning It On Without an Outage.

Adding enforce to a busy namespace doesn't touch the Pods already running. It refuses their replacements. Everything looks fine until a node is drained or a Deployment rolls out, possibly days later and in the middle of something else. Go in steps:

Ask what would fail. A dry run of the label checks every running Pod against the profile and changes nothing:

The code is on the page.

Set warn and audit to restricted, in Git. If the namespace has no enforce yet, set that to baseline now; most workloads already pass.

Fix what warns, one workload at a time.

Raise enforce to restricted when the warnings stop.

If one workload can't comply, move it to a namespace of its own with a looser profile. The label covers the whole namespace, so leaving it where it is lowers the bar for its neighbours too.

## Who May Change the Label.

The label is the control, so whoever can edit it decides how secure the namespace is. If an application team can label its own namespace, privileged is one line away the first time an app won't start. Two decisions belong to whoever runs the cluster:

Make restricted the default. A namespace with no label is treated as privileged unless the API server's Pod Security Configuration says otherwise. Namespaces that a distribution or an add-on creates for itself often have no label. Make loosening it a platform decision. Application teams don't need write access to Namespaces. Each exception is set by the platform team, with its reason in the manifest.

Check that it's enforced, not just labelled.

A label shows what was configured. Pods that were already running aren't checked again, so a namespace can say restricted and still be full of Pods that aren't. First, list the labels. A blank gets the cluster's default:

The command is on the page.

Then try something that must be refused. This creates nothing, though it needs permission to create Pods:

The code is on the page.

If it's admitted, restricted isn't being enforced there.

## Why This Matters for Platform Work.

RBAC decides who may create Pods. This decides what those Pods may be. You need both: anyone who can create an unrestricted Pod can mount the node's filesystem and stop caring what RBAC says.

Pod Security Admission is deliberately simple. It has three profiles and no custom rules. When you need images only from our registry or every workload has an owner label, that's a job for a ValidatingAdmissionPolicy, which is also built in, or a policy engine. Start with this one.

## Quick Recap.

Here are three profiles and, for each one, what it allows and what to use it for.

privileged: allows, Anything; use it for, Node agents, network and storage plugins.

baseline: allows, No known ways out to the node; use it for, A first step for existing workloads.

restricted: allows, Only Pods that give up root, capabilities, escalation and unfiltered system calls; use it for, Every application.

Here are three modes and, for each one, what it checks and the effect.

enforce: checks, Pods only; effect, Refuses.

warn: checks, Pods and what creates them; effect, Tells whoever applied it.

audit: checks, Pods and what creates them; effect, Writes to the audit log.
