---
title: "Kubernetes Namespace Stuck in Terminating: Find the Cause"
heading: "Resources Stuck in Terminating"
description: "A namespace, PVC or Pod that stays in Terminating is waiting for something specific. How to find the finalizer or dead API behind it, and what forcing it costs."
date: ""
level: Essentials
---

`kubectl delete namespace team-a-dev` prints that the namespace was deleted, then sits there. Ten minutes later it's still listed, with the status `Terminating`. There's no error, and running the delete again changes nothing.

Deletion in Kubernetes is a request, and an object can hold a list of parties that must sign off before it goes. An object that won't leave is waiting for one of those signatures. So the useful question is never "how do I force this?" but "who hasn't signed, and why?" This article shows how deletion works, how to read the missing signature for a namespace, a volume claim and a Pod, and what's lost when you sign on someone else's behalf.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Explain what a finalizer is and which part of the system removes it
- Find what a stuck namespace is waiting for with one command
- Tell a finalizer that's protecting your data from one that's been abandoned
- Decide when removing a finalizer by hand is safe, and what to check first
:::

## Deleting Is a Two-Step Process

When an object has no finalizers, the API server removes it at once. When it has some, the API server only stamps it with a `deletionTimestamp` and waits:

<figure>
<img src="/images/k8s/stuck_terminating/two_steps.svg" alt="kubectl delete reaches the API server, which checks for finalizers. With none, the object is gone. With one or more, the object is stamped with a deletion time and shows Terminating. The controller that owns the finalizer cleans up, then removes its name from the list; when the list is empty the object is gone. If that controller is missing or failing, the list never empties and the object stays." loading="lazy">
<figcaption>The API server never removes a finalizer itself. If the controller that owns one is gone, nobody will.</figcaption>
</figure>

A **finalizer** is a name in the object's `metadata.finalizers` list, put there by a controller that has something to clean up first. A controller that created a cloud load balancer adds one so that the load balancer is removed before Kubernetes forgets it ever existed. Once the cleanup is done, that same controller deletes its name from the list. When the list is empty, the object goes.

```yaml title="An object waiting for a signature"
apiVersion: v1
kind: ConfigMap
metadata:
  name: keepme
  namespace: team-a-dev
  deletionTimestamp: "2026-12-27T02:51:08Z"  # (1)!
  finalizers:
  - example.com/cleanup  # (2)!
```

1. Deletion was requested at this time. It can't be undone: from here the object can only finish leaving.
2. Whoever owns `example.com/cleanup` hasn't finished, or isn't running. The part before the slash usually says which product to look for.

Almost every stuck deletion is this picture with a different object in it.

## A Stuck Namespace

Namespaces get stuck most often because deleting one means deleting everything inside it, and any one object can hold up the rest. You don't have to search for it. The namespace reports what it's waiting for:

```bash title="Ask the namespace (read-only)"
kubectl describe namespace team-a-dev
```

```text title="The Conditions section, shortened"
Type                               Status  Message
----                               ------  -------
NamespaceDeletionDiscoveryFailure  False   All resources successfully discovered
NamespaceContentRemaining          True    Some resources are remaining: configmaps. has 1 resource instances
NamespaceFinalizersRemaining       True    Some content in the namespace has finalizers remaining: example.com/cleanup in 1 resource instances
```

Read the rows that say `True`. They lead to one of two causes.

### Something Inside Still Has a Finalizer

`NamespaceFinalizersRemaining` names both the kind of object and the finalizer. List that kind with its finalizers to find the object itself:

```bash title="Find the object that's holding on"
kubectl get configmaps -n team-a-dev \
  -o custom-columns='NAME:.metadata.name,DELETING:.metadata.deletionTimestamp,FINALIZERS:.metadata.finalizers'
```

Then find the controller that owns the finalizer and ask why it hasn't acted. The usual reasons:

- **It was uninstalled first.** Removing an operator before the objects it manages leaves finalizers that nobody will ever clear. This is the most common cause, and the order of deletion is the lesson: the objects first, then the operator.
- **It's running and failing.** Its logs say why: expired cloud credentials, a missing permission, an external system that's down.
- **It was running in the same namespace.** The namespace's deletion removed the controller along with the objects that were waiting for it.

### An API That No Longer Answers

`NamespaceDeletionDiscoveryFailure` set to `True` is a different fault, and a confusing one, because the namespace may be completely empty:

```text title="The namespace is empty and still can't go"
NamespaceDeletionDiscoveryFailure  True   Discovery failed for some groups, 1 failing: ... metrics.example.com/v1beta1
NamespaceContentRemaining          False  All content successfully removed
```

To be sure a namespace is empty, Kubernetes asks every API it knows about. Some of those are served by add-ons rather than by Kubernetes, and when one doesn't answer, "empty" can't be proven. Find the API that's down:

```bash title="Find the add-on API that isn't available (read-only)"
kubectl get apiservices | grep False
```

```text title="Output"
v1beta1.metrics.example.com   shop/gone   False (ServiceNotFound)   11s
```

Bring the add-on's Pods back, or, if it was uninstalled for good, have its leftover `APIService` removed. The namespace finishes deleting by itself shortly afterwards. This one is worth fixing quickly even if nobody needs the namespace gone, because it blocks *every* namespace deletion in the cluster.

## A Stuck Volume Claim

A PersistentVolumeClaim (PVC) in `Terminating` is usually being protected on purpose:

```bash title="See who's using the claim (read-only)"
kubectl describe pvc data -n shop
```

```text title="The lines that matter"
Status:        Terminating (lasts 2m)
Finalizers:    [kubernetes.io/pvc-protection]
Used By:       db
```

Kubernetes puts `kubernetes.io/pvc-protection` on every claim and removes it when no Pod uses the claim any more. Here the Pod `db` still does. Nothing is broken: delete the Pod, or whatever manages it, and the claim follows. Removing this finalizer by hand takes the claim away from under a running database, which is exactly what it exists to prevent.

## A Stuck Pod

Pods are the exception, because a Pod usually sticks for a reason that isn't a finalizer. After a delete, the Node's `kubelet` stops the containers, waits up to the grace period (30 seconds by default), and reports back. The Pod stays until that report arrives:

- **Up to the grace period** is normal. The application may be finishing its open requests.
- **Long after it**, check the Node: `kubectl get node`. A Node that's `NotReady` can't report that the containers stopped, so Kubernetes doesn't know whether they have.
- **With a healthy Node**, look for a finalizer on the Pod, and at the Pod's Events for a volume that won't unmount.

`kubectl delete pod --force --grace-period=0` removes the *record* without waiting for the Node, and kubectl warns that the container "may continue to run on the cluster indefinitely". For a stateless web Pod that's tolerable. For a member of a StatefulSet it can put two copies of the same database member on the same data, so be certain that the Node is really off before using it.

## Removing a Finalizer by Hand

Sometimes the owner is gone for good and somebody has to sign in its place. That's a decision about the thing being guarded, so answer three questions first:

1. **What was it going to clean up?** A load balancer, a DNS record, a disk, a database user. The finalizer's name and the controller's documentation say.
2. **Has that been cleaned up some other way?** If not, do it now. After the object is gone, nothing in the cluster remembers that the thing existed, and the first reminder may be a bill.
3. **Can the controller be brought back instead?** Reinstalling an operator for five minutes clears its finalizers correctly, for every object at once.

When all three have answers, edit the one object that's stuck:

```bash title="Caution: skips the cleanup this finalizer was guarding"
kubectl patch configmap keepme -n team-a-dev --type=merge \
  -p '{"metadata":{"finalizers":null}}'  # (1)!
```

1. Removes every finalizer on this object. If the list held more than one and only one is abandoned, use `kubectl edit` and take out that line only.

:::warning[Leave the Namespace's Own Finalizer Alone]
A popular shortcut removes the finalizer from the *namespace*, through its `/finalize` endpoint. It makes the namespace vanish from the list while the objects inside stay in the cluster's database, unreachable. Create a namespace with the same name later and they reappear in it. Fix the object inside instead.
:::

## Practice Exercises

::::question[Exercise 1: The Order Matters]{collapsed}

A team uninstalls a database operator, then deletes the namespace holding its `Database` objects. The namespace sticks. What happened, and what's the cleanest repair?

:::tip[Solution]{collapsed}
Each `Database` object carries the operator's finalizer, and the operator that would remove it is gone.

The cleanest repair is to reinstall the same version of the operator, let it finish the deletions it's been asked for, and uninstall it again afterwards. That also removes whatever the objects stood for, such as disks and backups. Patching the finalizers away would leave those behind.
:::

::::

::::question[Exercise 2: An Empty Namespace That Won't Go]{collapsed}

`kubectl get all -n old-team` prints "No resources found", and the namespace has been `Terminating` for an hour. Give two different explanations, and the one command that tells them apart.

:::tip[Solution]{collapsed}
`kubectl describe namespace old-team`.

- `NamespaceFinalizersRemaining: True` means there *is* something inside. `kubectl get all` covers only a few common kinds, and leaves out ConfigMaps, Secrets, volume claims and every custom resource.
- `NamespaceDeletionDiscoveryFailure: True` means it may well be empty, and an add-on's API isn't answering. `kubectl get apiservices` shows which.
:::

::::

::::question[Exercise 3: Force It?]{collapsed}

A Pod named `db-0`, from a StatefulSet, has been `Terminating` for 20 minutes. Its Node is `NotReady`. A teammate has typed `kubectl delete pod db-0 --force --grace-period=0` and is waiting for your word. What do you check?

:::tip[Solution]{collapsed}
Whether the Node is actually off. `NotReady` means the control plane can't hear from it, which is also what a network fault looks like, and in that case `db-0` is still running and writing.

Forcing the deletion lets the StatefulSet start a second `db-0` elsewhere. Confirm that the machine is powered off, or power it off, and then the force delete is safe.
:::

::::

## Quick Recap

| Stuck object | Where it says why | Usual cause |
|---|---|---|
| Namespace, content remaining | `kubectl describe namespace` | An object inside has a finalizer whose controller is gone or failing |
| Namespace, discovery failure | `kubectl get apiservices` | An add-on's API doesn't answer |
| Volume claim | `Used By` in `kubectl describe pvc` | A Pod still uses it, so it's protected |
| Pod | `kubectl get node` | The Node can't confirm that the containers stopped |

## What's Next

**[Pods](/k8s/essentials/pods/)**: the lifecycle this article kept returning to, from creation to the grace period.

## Further Reading

### Official Documentation

- [Finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) - How deletion waits, with the same two steps
- [Force Delete StatefulSet Pods](https://kubernetes.io/docs/tasks/run-application/force-delete-stateful-set-pod/) - Why two Pods with one identity is dangerous
- [Storage Object in Use Protection](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#storage-object-in-use-protection) - The finalizer on every volume claim

### Related Articles

- [Namespaces](/k8s/essentials/namespaces/) - What deleting one takes with it
- [Diagnosing Pod Failure States](/k8s/essentials/pod_failure_states/) - The failures that do show an error
- [A Service That Doesn't Answer](/k8s/essentials/service_connectivity/) - The other quiet one
