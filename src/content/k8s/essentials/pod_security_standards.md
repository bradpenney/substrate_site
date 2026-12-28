---
title: "Pod Security Standards: Why Your Pod Was Rejected"
heading: "Meeting Pod Security Standards"
description: "What privileged, baseline and restricted require, how to read a PodSecurity rejection and fix it, and how to turn enforcement on without an outage."
date: "2026-12-26 21:37"
reviewed: "2026-12-26"
level: Essentials
---

A Pod that ran for months on one cluster can be refused by the next, before it starts:

```text title="Refused, with reasons"
Error from server (Forbidden): error when creating "pod.yaml": pods "app" is
forbidden: violates PodSecurity "restricted:v1.37":
allowPrivilegeEscalation != false (container "app" must set securityContext.allowPrivilegeEscalation=false),
unrestricted capabilities (container "app" must set securityContext.capabilities.drop=["ALL"]),
runAsNonRoot != true (pod or container "app" must set securityContext.runAsNonRoot=true),
seccompProfile (pod or container "app" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
```

It says `Forbidden`, but this isn't about who you are. You were allowed to create a Pod; this Pod wasn't acceptable. The check is **Pod Security Admission**, it's built into Kubernetes, and it compares each new Pod with one of three published profiles, the **Pod Security Standards**.

That makes it a contract with two sides. The namespace states what it will accept, and the Pod shows that it complies. This article takes the Pod's side first, because that's where the error lands, and then the namespace's: how to turn the check on without breaking what's already running.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **Three profiles**, and which one to aim for
- **How to turn a rejection into a fix**, clause by clause
- **Why a Deployment can succeed** while its Pods are refused
- **How to turn enforcement on** for a namespace that's already in use
:::

## Three Profiles, Each Inside the Last

The profiles are cumulative: each one allows less than the one before.

<figure>
<img src="/images/k8s/pod_security_standards/three_profiles.svg" alt="Three nested boxes. The outermost, privileged, allows anything and is for node agents and storage drivers. Inside it, baseline blocks the known ways out: privileged containers, the host's network and process namespaces, and hostPath volumes. Innermost, restricted also requires running as a non-root user, dropping all capabilities, no privilege escalation and a seccomp profile. An arrow points at restricted: aim here for applications." loading="lazy">
<figcaption>A Pod that meets restricted meets all three, so it runs anywhere.</figcaption>
</figure>

- **Privileged** has no restrictions. It's for software that manages the node itself, such as network plugins and storage drivers, in namespaces of their own.
- **Baseline** blocks the well-known ways out of a container: `privileged: true`, the node's network and process namespaces, and `hostPath` volumes, which mount the node's own files. Most ordinary images pass without changes.
- **Restricted** also requires the Pod to give up what it doesn't need, explicitly. Most images need a few lines of YAML to pass.

Aim for restricted for anything you wrote. The four things it asks for are four of the five settings in [Securing Your Containers](/k8s/essentials/security_context/).

## From Rejection to Fix

Each clause of the message has two parts: the rule that failed, and in brackets the container and field that would satisfy it. The fixes are mechanical:

| The message says | Add this | Where |
| :--- | :--- | :--- |
| `allowPrivilegeEscalation != false` | `allowPrivilegeEscalation: false` | Every container |
| `unrestricted capabilities` | `capabilities: {drop: ["ALL"]}` | Every container |
| `runAsNonRoot != true` | `runAsNonRoot: true` | The Pod, once |
| `seccompProfile` | `seccompProfile: {type: RuntimeDefault}` | The Pod, once |
| `restricted volume types` | Replace `hostPath` and similar with `emptyDir`, a ConfigMap, a Secret or a PersistentVolumeClaim | `spec.volumes` |

"Every container" includes init containers and any sidecar that something else injected. When a Pod you've hardened is still refused, read the container names in the brackets: it's usually one you didn't write.

With all of it in place:

```yaml title="pod.yaml"
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000  # (1)!
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: nginxinc/nginx-unprivileged:1.29
      ports:
        - containerPort: 8080
      securityContext:
        allowPrivilegeEscalation: false
        capabilities:
          drop:
            - ALL  # (2)!
        readOnlyRootFilesystem: true  # (3)!
      volumeMounts:
        - name: tmp
          mountPath: /tmp
  volumes:
    - name: tmp
      emptyDir: {}
```

1. Not required, as long as the image's own user isn't root. Zero is refused.
2. Restricted lets you add back exactly one: `NET_BIND_SERVICE`, for binding low ports.
3. Not checked by any profile, which surprises people. Set it anyway.

:::success[Find out before you merge]
A server-side dry run goes through the same check and creates nothing. It needs the same permission as creating the Pod for real:

```bash title="Would it be accepted?"
kubectl apply -f pod.yaml --dry-run=server
# pod/app created (server dry run)
```

Run it on the Pod itself. For a Deployment, a clean result can mislead you, which is the next section.
:::

## The Deployment That Succeeds and Does Nothing

This is the version of the problem that costs people an afternoon. You apply a Deployment, Kubernetes accepts it, and no Pods appear.

<figure>
<img src="/images/k8s/pod_security_standards/where_it_fails.svg" alt="A Deployment is accepted, with a warning at most. It creates a ReplicaSet, which is accepted. The ReplicaSet tries to create a Pod, and Pod Security Admission refuses it. The error is recorded as a FailedCreate event on the ReplicaSet, so kubectl apply reports success and the Deployment shows zero of two ready." loading="lazy">
<figcaption>Only the Pod is checked, and you didn't create the Pod. The ReplicaSet did, so it got the error.</figcaption>
</figure>

Enforcement applies to Pods and to nothing else. The refusal goes to whatever tried to create the Pod, so that's where to look:

```bash title="Find the refusal (read-only)"
kubectl get deployment web
# NAME   READY   UP-TO-DATE   AVAILABLE
# web    0/2     0            0

kubectl describe replicaset -l app=web
# Warning  FailedCreate  ...  violates PodSecurity "restricted:v1.37": ...
```

The remedy is on the namespace's side of the contract: a second mode that does speak up early.

## The Namespace's Side

A namespace states its terms in labels. Three modes can each be set to a profile, separately:

- **`enforce`** refuses a Pod that violates the profile.
- **`warn`** accepts it, and prints a warning to whoever applied it. This one also checks Deployments, Jobs and the like.
- **`audit`** accepts it, and notes the violation in the cluster's audit log.

Setting `warn` along with `enforce` closes the gap above: the Deployment is still accepted, but the person applying it is told what's coming.

```yaml title="namespace.yaml"
apiVersion: v1
kind: Namespace
metadata:
  name: payments
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: v1.37  # (1)!
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest  # (2)!
```

1. The profiles gain rules over time. Pinning the version means a cluster upgrade can't start refusing Pods that were fine the day before.
2. Warnings follow the newest rules, so you hear about a change before you have to act on it.

### Turning It On Without an Outage

Adding `enforce` to a busy namespace doesn't touch the Pods already running. It refuses their replacements. Everything looks fine until a node is drained or a Deployment rolls out, possibly days later and in the middle of something else. Go in steps:

1. **Ask what would fail.** A dry run of the label checks every running Pod against the profile and changes nothing:

    ```bash title="Which running Pods would be refused?"
    kubectl label --dry-run=server --overwrite namespace payments \
      pod-security.kubernetes.io/enforce=restricted
    # Warning: existing pods in namespace "payments" violate the new
    # PodSecurity enforce level "restricted:latest"
    ```

2. **Set `warn` and `audit` to restricted,** in Git. If the namespace has no `enforce` yet, set that to baseline now; most workloads already pass.
3. **Fix what warns,** one workload at a time.
4. **Raise `enforce` to restricted** when the warnings stop.

If one workload can't comply, move it to a namespace of its own with a looser profile. The label covers the whole namespace, so leaving it where it is lowers the bar for its neighbours too.

### Who May Change the Label

The label is the control, so whoever can edit it decides how secure the namespace is. If an application team can label its own namespace, `privileged` is one line away the first time an app won't start. Two decisions belong to whoever runs the cluster:

- **Make `restricted` the default.** A namespace with no label is treated as `privileged` unless the API server's `PodSecurityConfiguration` says otherwise. Namespaces that a distribution or an add-on creates for itself often have no label.
- **Make loosening it a platform decision.** Application teams don't need write access to Namespaces. Each exception is set by the platform team, with its reason in the manifest.

:::success[Check that it's enforced, not just labelled]
A label shows what was configured. Pods that were already running aren't checked again, so a namespace can say `restricted` and still be full of Pods that aren't. First, list the labels. A blank gets the cluster's default:

```bash title="Every namespace's level (read-only)"
kubectl get namespace -L pod-security.kubernetes.io/enforce
```

Then try something that must be refused. This creates nothing, though it needs permission to create Pods:

```bash title="Attempt a violation"
kubectl -n payments run probe --image=busybox:1.37 \
  --restart=Never --dry-run=server -- true
# Error from server (Forbidden): ... violates PodSecurity "restricted:v1.37"
```

If it's admitted, `restricted` isn't being enforced there.
:::

## Why This Matters for Platform Work

[RBAC](/k8s/essentials/understanding_access/) decides who may create Pods. This decides what those Pods may be. You need both: anyone who can create an unrestricted Pod can mount the node's filesystem and stop caring what RBAC says.

Pod Security Admission is deliberately simple. It has three profiles and no custom rules. When you need "images only from our registry" or "every workload has an owner label", that's a job for a ValidatingAdmissionPolicy, which is also built in, or a policy engine. Start with this one.

## Practice Exercises

::::question[Exercise 1: Two lines]{collapsed}
A Pod is refused with `allowPrivilegeEscalation != false (container "app" ...)` and `seccompProfile (pod or container "app" ...)`. What do you add, and where?

:::tip[Solution]{collapsed}
One goes on the container, because the field only exists there. The other can go on the Pod:

```yaml
spec:
  securityContext:
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      securityContext:
        allowPrivilegeEscalation: false
```

"Pod or container" in the message tells you which is which.
:::

::::

::::question[Exercise 2: Nothing happened]{collapsed}
You apply a Deployment to a namespace labelled only with `enforce: restricted`. The command reports success with no warning. Ten minutes later there are no Pods. What happened, how do you confirm it, and what would you change about the namespace?

:::tip[Solution]{collapsed}
The Deployment and its ReplicaSet were accepted, since enforcement checks only Pods. Every attempt to create a Pod was refused.

`kubectl describe replicaset -l app=<name>` shows `FailedCreate` with the violations. Fix the Pod template. Then add `warn: restricted` to the namespace, so that the next person is told when they apply it.
:::

::::

::::question[Exercise 3: The upgrade]{collapsed}
A namespace has `enforce: restricted` and `enforce-version: latest`. After a cluster upgrade, one Deployment can't replace its Pods, though its YAML hasn't changed in a year. What's going on, and what should have been different?

:::tip[Solution]{collapsed}
`latest` means the rules that ship with the cluster's current version, and the new version has a rule the Pods don't meet. The running Pods were left alone; their replacements are refused.

Fix the Pod if you can. If you need time, set `enforce-version` to the previous version. To avoid it next time, pin `enforce-version` and leave `warn-version` at `latest`, so that new rules arrive as warnings first.
:::

::::

## Quick Recap

| Profile | Allows | Use it for |
| :--- | :--- | :--- |
| **privileged** | Anything | Node agents, network and storage plugins |
| **baseline** | No known ways out to the node | A first step for existing workloads |
| **restricted** | Only Pods that give up root, capabilities, escalation and unfiltered system calls | Every application |

| Mode | Checks | Effect |
| :--- | :--- | :--- |
| **enforce** | Pods only | Refuses |
| **warn** | Pods and what creates them | Tells whoever applied it |
| **audit** | Pods and what creates them | Writes to the audit log |

## What's Next?

The container now holds little power, its credentials are contained, its identity can do only its job, and the namespace refuses anything that falls short. What these four don't limit is the network: by default, every Pod can still reach every other Pod in the cluster.

That gap is covered in [Limiting Who Your Pods Can Reach](/k8s/essentials/network_policies/). First, the same check at the door can hold rules of your own.

**Next:** [Writing Your Own Admission Rules](/k8s/essentials/admission_policies/): refusing what your team never wants in the cluster, such as an image with no version.

## Further Reading

### Official Documentation

- [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) - Every rule in each profile
- [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) - Modes, versions and exemptions
- [Enforce Pod Security Standards with Namespace Labels](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/) - The labels and the dry run

### Deep Dives

- [Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) - Writing rules of your own

### Related Articles

- [Securing Your Containers](/k8s/essentials/security_context/) - The settings that restricted asks for, one at a time
- [Diagnosing Pod Failure States](/k8s/essentials/pod_failure_states/) - The other reasons a Pod doesn't run
- [ReplicaSets](/k8s/essentials/replicasets/) - Why there's something between a Deployment and its Pods
- [Namespaces](/k8s/essentials/namespaces/) - What else is decided at this boundary
