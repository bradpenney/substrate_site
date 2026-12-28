---
title: "ValidatingAdmissionPolicy: Your Own Kubernetes Rules"
heading: "Writing Your Own Admission Rules"
description: "Refuse what your team never wants in the cluster, such as unpinned images, with a ValidatingAdmissionPolicy. No webhook to run, and safe to roll out."
date: "2026-12-27 21:50"
reviewed: "2026-12-27"
level: Essentials
---

Every team has rules for what runs in its cluster. Images carry a version. Every container has a memory limit. Every namespace has an owner. They're usually written on a wiki page, and they hold until someone is in a hurry.

Kubernetes can hold them for you. A **ValidatingAdmissionPolicy** is a rule the API server checks before it stores an object. If the object breaks the rule, it's refused, with a message you wrote. It's built into Kubernetes, stable since version 1.30, and there's nothing extra to install or keep running.

This article builds one rule from start to finish: **every image names a version**. The rule itself is three lines. The rest is about the ways a rule can look switched on while doing nothing, and how to turn one on without stopping people's work.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **Where a rule is checked**, and what has already changed the object by then
- **The policy and its binding**, and why one without the other does nothing
- **Failing closed**: what happens when a rule can't be worked out
- **How to turn a rule on** in a cluster that already breaks it
- **When to reach for something else**
:::

## Where the Check Happens

A request to create something passes through several steps. The API server works out who is asking, and whether [role-based access control (RBAC)](/k8s/essentials/understanding_access/) lets them. Then comes **admission**, which looks at the object itself.

<figure>
<img src="/images/k8s/admission_policies/pipeline.svg" alt="A Pod's path through the API server: who are you, are you allowed, then admission in two stages, then stored. The first stage of admission changes the object: a LimitRange fills in a missing memory limit. The second stage checks it: Pod Security, then your own rules. A refusal there means nothing is stored." loading="lazy">
<figcaption>Changes come first, checks second. Your rule sees the object as it will be stored, not as it was sent.</figcaption>
</figure>

Admission has two stages, and the order matters. The first can **change** the object. A `LimitRange`, for example, fills in a memory limit for a container that didn't set one. The second can only **check** it, and that's where your rules run.

So the two work as a pair. With a `LimitRange` in the namespace, a Pod with no memory limit gets one, and then passes a rule that requires it. The rule only stops Pods in namespaces where nobody set a default.

## Write the Rule

```yaml title="pinned-images-policy.yaml"
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: pinned-images
spec:
  failurePolicy: Fail  # (1)!
  matchConstraints:  # (2)!
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["pods"]
  matchConditions:  # (3)!
    - name: new-or-changed
      expression: request.operation == 'CREATE' || object.spec != oldObject.spec
  variables:  # (4)!
    - name: containers
      expression: >-
        object.spec.containers +
        (has(object.spec.initContainers) ? object.spec.initContainers : [])
  validations:
    - expression: >-
        variables.containers.all(c,
          c.image.contains('@sha256:') ||
          (c.image.matches(':[^/]+$') && !c.image.endsWith(':latest')))
      message: >-  # (5)!
        Every image needs a version tag or a digest, and not :latest.
        Example: registry.example.com/web:1.4.2
```

1. If the rule can't be worked out, refuse. [More on this below](#fail-closed).
2. Which requests to look at. Matching Pods catches them all, whether a person, a Deployment or a Job created them.
3. Skip updates that don't touch the Pod's spec. Without this, adding a label to an old Pod that breaks the rule is refused as well.
4. A name for something used in the rules. Init containers run images too, so they're included.
5. What people see. Say what to do, and show it done right.

The fields are defined by the [`ValidatingAdmissionPolicySpec`](https://github.com/kubernetes/api/blob/v0.36.2/admissionregistration/v1/types.go#L212) type in the Kubernetes API.

The expressions are written in the **Common Expression Language (CEL)**, a small language for conditions like this one. Read aloud, the rule says: *for all containers, the image has a digest, or it has a tag and the tag isn't `latest`*. When the expression is true, the object passes.

The odd-looking part is `':[^/]+$'`, which finds a tag at the end of the name. A simpler check for any colon would be wrong: `registry.example.com:5000/web` has one, but it belongs to the port, and the image has no tag at all. Rules are code, and they have edge cases like any other.

A tag is still a label that someone can move to a different image. A digest can't be moved. To insist on digests, keep only the first half of the rule.

## Bind It

On its own, that policy does nothing. A second object says where it applies, and what happens when it's broken:

```yaml title="pinned-images-binding.yaml"
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: pinned-images
spec:
  policyName: pinned-images
  validationActions: ["Deny"]  # (1)!
  matchResources:
    namespaceSelector:
      matchExpressions:
        - key: kubernetes.io/metadata.name
          operator: NotIn
          values: ["kube-system"]  # (2)!
```

1. `Deny` refuses the request. `Warn` lets it through and tells whoever sent it. `Audit` lets it through and notes it in the cluster's audit log.
2. Everywhere but here. The cluster's own Pods live in `kube-system`, and a rule that refuses one of those can stop the cluster repairing itself.

Now try it. A dry run goes through admission like a real request, but nothing is stored:

```bash title="What does it refuse? (changes nothing)"
kubectl -n payments run test --image=nginx --dry-run=server
# The pods "test" is invalid: : ValidatingAdmissionPolicy 'pinned-images'
# with binding 'pinned-images' denied request: Every image needs a version
# tag or a digest, and not :latest. Example: registry.example.com/web:1.4.2

kubectl -n payments run test --image=nginx:1.27 --dry-run=server
# pod/test created (server dry run)
```

Test both, the one that should fail and the one that should pass. A rule that refuses everything also passes the first test.

:::warning[A Deployment still goes in]
This rule looks at Pods, so `kubectl apply` on a Deployment with a bad image succeeds. The refusal comes a moment later, when the ReplicaSet tries to create the Pods, and it's in `kubectl describe replicaset`. It's the same surprise as with [Pod Security Standards](/k8s/essentials/pod_security_standards/). A second policy that matches Deployments, bound with `Warn`, tells people while they're still looking at the terminal. Keep the one on Pods as well, since not every Pod comes from a Deployment.
:::

## Ways to Be Off While Looking On

<figure>
<img src="/images/k8s/admission_policies/looks_on.svg" alt="Four clusters with the same policy installed, each sent the same bad Pod. With no binding, it gets in. With a binding that only warns, it gets in with a message. With failurePolicy Ignore and a rule that hits an error, it gets in silently. With a Deny binding and failurePolicy Fail, it is refused." loading="lazy">
<figcaption>All four show the policy in <code>kubectl get</code>. One of them refuses anything.</figcaption>
</figure>

**It has no binding.** The policy was applied and the binding was forgotten, or named the wrong policy. Kubernetes accepts both without complaint.

**It only warns.** `Warn` was meant to last a week, two years ago.

**It gives up on errors.** This one needs a closer look.

### Fail Closed

Here's a rule that wants every container to have a memory limit:

```yaml title="A rule that can break"
- expression: "object.spec.containers.all(c, 'memory' in c.resources.limits)"
```

A container with no limits at all has no `limits` field to look in. The rule doesn't come out false; it stops with an error, `no such key: limits`. That's exactly the container the rule was written for.

What happens next is up to `failurePolicy`. With `Fail`, an error refuses the request, so the Pod is still kept out. With `Ignore`, an error lets it in, silently. The rule would stop everyone who set a CPU limit and forgot memory, and wave through everyone who set nothing.

`Fail` is the default, and worth writing out anyway so nobody has to wonder. Then fix the rule, so that people get your message and not an error:

```yaml title="The same rule, checking that the field is there first"
- expression: >-
    object.spec.containers.all(c,
      has(c.resources.limits) && 'memory' in c.resources.limits)
  message: "Every container needs resources.limits.memory."
```

## Turn It On Without Stopping Work

A new rule doesn't touch what's already running. It's checked when a Pod is created, so an old Pod that breaks it carries on until something replaces it. Then it doesn't come back. That could be a node drain at the weekend, weeks after the rule went in.

<figure>
<img src="/images/k8s/admission_policies/rollout.svg" alt="Four steps to turn on a rule. One: list the Pods that already break it. Two: bind it with Warn and Audit, so nothing is refused. Three: fix what turns up, until nothing new appears. Four: change the binding to Deny." loading="lazy">
<figcaption>The policy never changes along the way. Only one line of the binding does.</figcaption>
</figure>

**Look for what would fail today.** For this rule, that's a list of images:

```bash title="Which running images have no version? (read-only)"
kubectl get pods -A -o json | jq -r '.items[]
  | .metadata.namespace as $ns
  | (.spec.containers + (.spec.initContainers // []))[]
  | select((.image | contains("@sha256:")) or
           ((.image | test(":[^/]+$")) and (.image | endswith(":latest") | not)) | not)
  | "\($ns)  \(.image)"' | sort -u
```

**Bind it with `["Warn", "Audit"]`.** Nothing is refused yet. `Warn` reaches people who create Pods themselves. When a Deployment's Pods break the rule, the warning goes to the controller that created them, and nobody reads it. The audit log has both, if your cluster keeps one.

**Fix what turns up,** and give it long enough to see a normal week of releases.

**Change the binding to `["Deny"]`,** in Git like any other change. If it goes wrong, setting that line back is the way out, and it takes effect in seconds.

## Which Tool for Which Rule?

Several things run at admission, and they suit different jobs:

| You want | Use |
| :--- | :--- |
| Pods without root, host access or extra privileges | [Pod Security Standards](/k8s/essentials/pod_security_standards/): one label, no rules to write |
| A sensible default for memory and CPU | A `LimitRange`, covered in [Resource Requests and Limits](/k8s/essentials/resource_requests_limits/) |
| A rule of your own about what an object contains | A ValidatingAdmissionPolicy |
| To change objects as they arrive | A `MutatingAdmissionPolicy`, stable since Kubernetes 1.36 |
| A check that needs something outside the request, such as an image's signature | A policy engine or webhook |

The last row works differently. A **webhook** is a program the API server calls for an answer, so it can look anything up. It's also something that can be down. If it's set to fail closed, nothing it covers can be created until it's back. If it's set to `Ignore`, the check is off whenever the webhook is. Policy engines such as Kyverno and Gatekeeper have usually worked this way, and they come with many rules already written.

A ValidatingAdmissionPolicy runs inside the API server, so if the API server is answering, the rule is on. Use it for whatever it can express, and keep webhooks for the rest.

## Why This Matters for Platform Work

A rule in the pipeline only covers what goes through the pipeline. A rule at admission covers every request: the pipeline, a person with `kubectl`, a Helm chart from a vendor, and a controller nobody thought of. Many teams run the same check in both places. The pipeline's version is faster feedback, and the cluster's version is the one that can't be skipped.

Anyone who can edit the policy or its binding can turn it off, so that access should be as narrow as cluster-admin. Policies like this can't guard themselves, either: Kubernetes doesn't apply them to admission policies and bindings, so that nobody can lock themselves out.

To see what a cluster really enforces, look at both halves:

```bash title="Is each policy on? (read-only)"
kubectl get validatingadmissionpolicies \
  -o custom-columns=NAME:.metadata.name,FAILURE:.spec.failurePolicy
kubectl get validatingadmissionpolicybindings \
  -o custom-columns=POLICY:.spec.policyName,ACTIONS:.spec.validationActions
# NAME            FAILURE
# pinned-images   Fail
# POLICY          ACTIONS
# pinned-images   [Deny]
```

Every policy should say `Fail`, and every one should appear in the second list with `Deny`. Anything else is a rule that's written down but not enforced.

## Practice Exercises

::::question[Exercise 1: Applied, and ignored]{collapsed}
You apply a policy that refuses images tagged `:latest`. `kubectl get validatingadmissionpolicies` lists it. A colleague then creates a Pod with `nginx:latest`, and it works. What are the three things to check?

:::tip[Solution]{collapsed}
1. **Is there a binding,** and does its `policyName` match?
2. **Does the binding say `Deny`?** With `Warn` your colleague would have seen a warning, and with `Audit` alone, nothing.
3. **Does it cover that namespace?** A `namespaceSelector` may leave it out.

If all three are right, test the expression itself: it may not say what you meant.
:::

::::

::::question[Exercise 2: What does this one do?]{collapsed}
A policy on Deployments has `failurePolicy: Ignore` and this rule:

```yaml
- expression: "'owner' in object.metadata.labels"
```

What happens to a Deployment with labels but no owner? And to one with no labels at all?

:::tip[Solution]{collapsed}
With labels but no owner, the expression is false and the Deployment is refused, as intended.

With no labels, there's no `labels` field to read. The expression hits an error, and `Ignore` lets the Deployment in without a word. Set `failurePolicy: Fail`, and check for the field first:

```yaml
- expression: "has(object.metadata.labels) && 'owner' in object.metadata.labels"
  message: "Every Deployment needs an owner label."
```
:::

::::

::::question[Exercise 3: The weekend drain]{collapsed}
A team turned on `pinned-images` with `Deny` on Monday. Everything kept running. On Saturday a node was drained and one app never came back. Why, where is the message, and which step was missed?

:::tip[Solution]{collapsed}
Its Pods had been running an image with no tag since before the rule. The rule isn't checked while a Pod runs. The drain removed the Pods, the ReplicaSet tried to create new ones, and those were refused.

The message is in the ReplicaSet's events: `kubectl describe replicaset`. The missed step was listing what already broke the rule before switching to `Deny`.
:::

::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **What does the policy hold?** | Which requests to look at, and the rule |
| **What does the binding hold?** | Where it applies, and whether to deny, warn or audit |
| **What if there's no binding?** | Nothing is checked |
| **What if the rule hits an error?** | `Fail` refuses, `Ignore` lets it in |
| **Does it affect running Pods?** | No, until something replaces them |
| **How do I test one?** | `--dry-run=server`, with one object that should fail and one that should pass |

## What's Next?

[Pod Security Standards](/k8s/essentials/pod_security_standards/) refuse the Pods that are dangerous everywhere. Rules like this one refuse the ones that are wrong for you.

**Next:** [Limiting Who Your Pods Can Reach](/k8s/essentials/network_policies/): refusing every connection, then allowing the ones the app makes.

## Further Reading

### Official Documentation

- [Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/): Every field, with parameters and more examples
- [Common Expression Language in Kubernetes](https://kubernetes.io/docs/reference/using-api/cel/): What an expression can use
- [Admission Control in Kubernetes](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/): The two stages, and what's built in

### Deep Dives

- [CEL Playground](https://playcel.undistro.io): Try an expression against an object in the browser

### Related Articles

- [Resource Requests and Limits](/k8s/essentials/resource_requests_limits/): Memory limits, and the `LimitRange` that fills them in
- [Kubernetes Architecture](/k8s/essentials/architecture/): The rest of a request's journey
