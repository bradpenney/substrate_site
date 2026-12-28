---
title: "Resources Stuck in Terminating"
---

Substrate. Kubernetes, Troubleshooting. Resources Stuck in Terminating.

[pause 1]

kubectl delete namespace team-a-dev prints that the namespace was deleted, then sits there. Ten minutes later it's still listed, with the status Terminating. There's no error, and running the delete again changes nothing.

Deletion in Kubernetes is a request, and an object can hold a list of parties that must sign off before it goes. An object that won't leave is waiting for one of those signatures. Before you force anything, find out who hasn't signed, and why. This article shows how deletion works, how to read the missing signature for a namespace, a volume claim and a Pod, and what's lost when you sign on someone else's behalf.

What You'll Learn.

By the end of this article, you'll be able to:

Explain what a finalizer is and which part of the system removes it. Find what a stuck namespace is waiting for with one command. Tell a finalizer that's protecting your data from one that's been abandoned. Decide when removing a finalizer by hand is safe, and what to check first.

## Deleting Is a Two-Step Process.

When an object has no finalizers, the API server removes it at once. When it has some, the API server only stamps it with a deletion Timestamp and waits:

In the figure: kubectl delete reaches the API server, which checks for finalizers. With none, the object is gone. With one or more, the object is stamped with a deletion time and shows Terminating. The controller that owns the finalizer cleans up, then removes its name from the list; when the list is empty the object is gone. If that controller is missing or failing, the list never empties and the object stays.

A finalizer is a name in the object's metadata dot finalizers list, put there by a controller that has something to clean up first. A controller that created a cloud load balancer adds one so that the load balancer is removed before Kubernetes forgets it ever existed. Once the cleanup is done, that same controller deletes its name from the list. When the list is empty, the object goes.

Note one. Deletion was requested at this time. It can't be undone: from here the object can only finish leaving.

Note two. Whoever owns example dot com slash cleanup hasn't finished, or isn't running. The part before the slash usually says which product to look for.

Almost every stuck deletion is this picture with a different object in it.

## A Stuck Namespace.

Namespaces get stuck most often because deleting one means deleting everything inside it, and any one object can hold up the rest. You don't have to search for it. The namespace reports what it's waiting for:

Kubectl describe namespace team-a-dev.

Read the rows that say True. They lead to one of two causes.

## Something Inside Still Has a Finalizer.

Namespace Finalizers Remaining names both the kind of object and the finalizer. List that kind with its finalizers to find the object itself:

The command is on the page.

Then find the controller that owns the finalizer and ask why it hasn't acted. The usual reasons:

It was uninstalled first. Removing an operator before the objects it manages leaves finalizers that nobody will ever clear. This is the most common cause, so delete the objects first, then the operator. It's running and failing. Its logs say why: expired cloud credentials, a missing permission, an external system that's down.

It was running in the same namespace. The namespace's deletion removed the controller along with the objects that were waiting for it.

## An API That No Longer Answers.

Namespace Deletion Discovery Failure set to True is a different fault, and a confusing one, because the namespace may be completely empty:

The page shows it.

To be sure a namespace is empty, Kubernetes asks every API it knows about. Some of those are served by add-ons rather than by Kubernetes, and when one doesn't answer, empty can't be proven. Find the API that's down:

The command is on the page.

Bring the add-on's Pods back, or, if it was uninstalled for good, have its leftover API Service removed. The namespace finishes deleting by itself shortly afterwards. This one is worth fixing quickly even if nobody needs the namespace gone, because it blocks every namespace deletion in the cluster.

## A Stuck Volume Claim.

A PersistentVolumeClaim (PVC) in Terminating is usually being protected on purpose:

Kubectl describe pvc data dash N shop.

Kubernetes puts kubernetes dot io slash pvc-protection on every claim and removes it when no Pod uses the claim any more. Here the Pod db still does. Nothing is broken: delete the Pod, or whatever manages it, and the claim follows. Removing this finalizer by hand takes the claim away from under a running database.

## A Stuck Pod.

Pods are the exception, because a Pod usually sticks for a reason that isn't a finalizer. After a delete, the Node's kubelet stops the containers, waits up to the grace period (30 seconds by default), and reports back. The Pod stays until that report arrives:

Up to the grace period is normal. The application may be finishing its open requests. Long after it, check the Node: kubectl get node. A Node that's Not Ready can't report that the containers stopped, so Kubernetes doesn't know whether they have. With a healthy Node, look for a finalizer on the Pod, and at the Pod's Events for a volume that won't unmount.

kubectl delete pod dash dash force dash dash grace period 0 removes the record without waiting for the Node, and kubectl warns that the container may continue to run on the cluster indefinitely. For a stateless web Pod that's tolerable. For a member of a StatefulSet it can put two copies of the same database member on the same data, so be certain that the Node is really off before using it.

## Removing a Finalizer by Hand.

Sometimes the owner is gone for good and somebody has to sign in its place. That's a decision about the thing being guarded, so answer three questions first:

What was it going to clean up? A load balancer, a DNS record, a disk, a database user. The finalizer's name and the controller's documentation say. Has that been cleaned up some other way? If not, do it now. After the object is gone, nothing in the cluster remembers that the thing existed, and the first reminder may be a bill.

Can the controller be brought back instead? Reinstalling an operator for five minutes clears its finalizers correctly, for every object at once.

When all three have answers, edit the one object that's stuck:

Removes every finalizer on this object. If the list held more than one and only one is abandoned, use kubectl edit and take out that line only.

A warning: Leave the Namespace's Own Finalizer Alone.

A popular shortcut removes the finalizer from the namespace, through its slash finalize endpoint. It makes the namespace vanish from the list while the objects inside stay in the cluster's database, unreachable. Create a namespace with the same name later and they reappear in it. Fix the object inside instead.

## Quick Recap.

Here are four stuck objects and, for each one, where it says why and the usual cause.

Namespace, content remaining: where it says why, kubectl describe namespace; usual cause, An object inside has a finalizer whose controller is gone or failing.

Namespace, discovery failure: where it says why, kubectl get apiservices; usual cause, An add-on's API doesn't answer.

Volume claim: where it says why, Used By in kubectl describe pvc; usual cause, A Pod still uses it, so it's protected.

Pod: where it says why, kubectl get node; usual cause, The Node can't confirm that the containers stopped.
