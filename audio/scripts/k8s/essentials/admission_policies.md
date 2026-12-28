---
title: "Writing Your Own Admission Rules"
---

Substrate. Kubernetes, Security Essentials. Writing Your Own Admission Rules.

[pause 1]

Every team has rules for what runs in its cluster. Images carry a version. Every container has a memory limit. Every namespace has an owner. They're usually written on a wiki page, and they hold until someone is in a hurry.

Kubernetes can hold them for you. A ValidatingAdmissionPolicy is a rule the API server checks before it stores an object. If the object breaks the rule, it's refused, with a message you wrote. It's built into Kubernetes, stable since version 1.30, and there's nothing extra to install or keep running.

This article builds one rule from start to finish: every image names a version. The rule itself is three lines. The rest is about the ways a rule can look switched on while doing nothing, and how to turn one on without stopping people's work.

What You'll Learn.

By the end of this article, you'll understand:

Where a rule is checked, and what has already changed the object by then. The policy and its binding, and why one without the other does nothing. Failing closed: what happens when a rule can't be worked out. How to turn a rule on in a cluster that already breaks it. When to reach for something else.

## Where the Check Happens.

A request to create something passes through several steps. The API server works out who is asking, and whether role-based access control (RBAC) lets them. Then comes admission, which looks at the object itself.

In the figure: A Pod's path through the API server: who are you, are you allowed, then admission in two stages, then stored. The first stage of admission changes the object: a Limit Range fills in a missing memory limit. The second stage checks it: Pod Security, then your own rules. A refusal there means nothing is stored.

Admission has two stages, and the order matters. The first can change the object. A Limit Range, for example, fills in a memory limit for a container that didn't set one. The second can only check it, and that's where your rules run.

So the two work as a pair. With a Limit Range in the namespace, a Pod with no memory limit gets one, and then passes a rule that requires it. The rule only stops Pods in namespaces where nobody set a default.

## Write the Rule.

Note one. If the rule can't be worked out, refuse. More on this below.

Note two. Which requests to look at. Matching Pods catches them all, whether a person, a Deployment or a Job created them.

Note three. Skip updates that don't touch the Pod's spec. Without this, adding a label to an old Pod that breaks the rule is refused as well.

Note four. A name for something used in the rules. Init containers run images too, so they're included.

Note five. What people see. Say what to do, and show it done right.

The fields are defined by the Validating Admission Policy Spec type in the Kubernetes API.

The expressions are written in the Common Expression Language (CEL), a small language for conditions like this one. Read aloud, the rule says: for all containers, the image has a digest, or it has a tag and the tag isn't latest. When the expression is true, the object passes.

The odd-looking part is colon open bracket caret slash close bracket plus dollar sign, which finds a tag at the end of the name. A simpler check for any colon would be wrong: registry dot example dot com port 5000 slash web has one, but it belongs to the port, and the image has no tag at all. Rules are code, and they have edge cases like any other.

A tag is still a label that someone can move to a different image. A digest can't be moved. To insist on digests, keep only the first half of the rule.

## Bind It.

On its own, that policy does nothing. A second object says where it applies, and what happens when it's broken:

Note one. Deny refuses the request. Warn lets it through and tells whoever sent it. Audit lets it through and notes it in the cluster's audit log.

Note two. Everywhere but here. The cluster's own Pods live in kube-system, and a rule that refuses one of those can stop the cluster repairing itself.

Now try it. A dry run goes through admission like a real request, but nothing is stored:

The code is on the page.

Test both, the one that should fail and the one that should pass. A rule that refuses everything also passes the first test.

A warning: A Deployment still goes in.

This rule looks at Pods, so kubectl apply on a Deployment with a bad image succeeds. The refusal comes a moment later, when the ReplicaSet tries to create the Pods, and it's in kubectl describe replicaset. It's the same surprise as with Pod Security Standards. A second policy that matches Deployments, bound with Warn, tells people while they're still looking at the terminal. Keep the one on Pods as well, since not every Pod comes from a Deployment.

## Ways to Be Off While Looking On.

In the figure: Four clusters with the same policy installed, each sent the same bad Pod. With no binding, it gets in. With a binding that only warns, it gets in with a message. With failure Policy Ignore and a rule that hits an error, it gets in silently. With a Deny binding and failure Policy Fail, it is refused.

It has no binding. The policy was applied and the binding was forgotten, or named the wrong policy. Kubernetes accepts both without complaint.

It only warns. Warn was meant to last a week, two years ago.

It gives up on errors. This one needs a closer look.

## Fail Closed.

Here's a rule that wants every container to have a memory limit:

The code is on the page.

A container with no limits at all has no limits field to look in. The rule doesn't come out false; it stops with an error, no such key limits. That's exactly the container the rule was written for.

What happens next is up to failure Policy. With Fail, an error refuses the request, so the Pod is still kept out. With Ignore, an error lets it in, silently. The rule would stop everyone who set a CPU limit and forgot memory, and wave through everyone who set nothing.

Fail is the default, and worth writing out anyway so nobody has to wonder. Then fix the rule, so that people get your message and not an error:

The code is on the page.

## Turn It On Without Stopping Work.

A new rule doesn't touch what's already running. It's checked when a Pod is created, so an old Pod that breaks it carries on until something replaces it. Then it doesn't come back. That could be a node drain at the weekend, weeks after the rule went in.

In the figure: Four steps to turn on a rule. One: list the Pods that already break it. Two: bind it with Warn and Audit, so nothing is refused. Three: fix what turns up, until nothing new appears. Four: change the binding to Deny.

Look for what would fail today. For this rule, that's a list of images:

The code is on the page.

Bind it with open bracket Warn comma Audit close bracket. Nothing is refused yet. Warn reaches people who create Pods themselves. When a Deployment's Pods break the rule, the warning goes to the controller that created them, and nobody reads it. The audit log has both, if your cluster keeps one.

Fix what turns up, and give it long enough to see a normal week of releases.

Change the binding to open bracket Deny close bracket, in Git like any other change. If it goes wrong, setting that line back is the way out, and it takes effect in seconds.

## Which Tool for Which Rule?

Several things run at admission, and they suit different jobs:

Pods without root, host access or extra privileges: Pod Security Standards: one label, no rules to write.

A sensible default for memory and CPU: A Limit Range, covered in Resource Requests and Limits.

A rule of your own about what an object contains: A ValidatingAdmissionPolicy.

To change objects as they arrive: A Mutating Admission Policy, stable since Kubernetes 1.36.

A check that needs something outside the request, such as an image's signature: A policy engine or webhook.

The last row works differently. A webhook is a program the API server calls for an answer, so it can look anything up. It's also something that can be down. If it's set to fail closed, nothing it covers can be created until it's back. If it's set to Ignore, the check is off whenever the webhook is. Policy engines such as Kyverno and Gatekeeper have usually worked this way, and they come with many rules already written.

A ValidatingAdmissionPolicy runs inside the API server, so if the API server is answering, the rule is on. Use it for whatever it can express, and keep webhooks for the rest.

## Why This Matters for Platform Work.

A rule in the pipeline only covers what goes through the pipeline. A rule at admission covers every request: the pipeline, a person with kubectl, a Helm chart from a vendor, and a controller nobody thought of. Many teams run the same check in both places. The pipeline's version is faster feedback, and the cluster's version is the one that can't be skipped.

Anyone who can edit the policy or its binding can turn it off, so that access should be as narrow as cluster-admin. Policies like this can't guard themselves, either: Kubernetes doesn't apply them to admission policies and bindings, so that nobody can lock themselves out.

To see what a cluster really enforces, look at both halves:

The code is on the page.

Every policy should say Fail, and every one should appear in the second list with Deny. Anything else is a rule that's written down but not enforced.

## Quick Recap.

Here are six questions and, for each one, the answer.

What does the policy hold?: Which requests to look at, and the rule.

What does the binding hold?: Where it applies, and whether to deny, warn or audit.

What if there's no binding?: Nothing is checked.

What if the rule hits an error?: Fail refuses, Ignore lets it in.

Does it affect running Pods?: No, until something replaces them.

How do I test one?: dash dash dry run server, with one object that should fail and one that should pass.
