---
title: "Encrypting Secrets at Rest"
---

Substrate. Kubernetes, Security Essentials. Encrypting Secrets at Rest.

[pause 1]

Every object in a Kubernetes cluster is stored in a database called etcd. This is what it holds for a Secret, on a cluster with the default settings:

The page shows it.

The password is there to read. It isn't even base64, which is only how the API shows it. Role-based access control (RBAC) guards the API, and nobody needed the API for this: a copy of the database was enough. A backup is a copy of the database.

This article checks whether your cluster does this, turns encryption on, and deals with the two steps that are easy to miss: the Secrets that were stored before, and what happens to the key.

What You'll Learn.

By the end of this article, you'll be able to:

Say what encryption at rest protects against, and what it doesn't. Check whether a cluster really encrypts its Secrets. Turn it on, and rewrite the Secrets that were stored before. Rotate a key without losing anything.

## What It Protects.

Encryption at rest happens inside the API server, on the way to the database and on the way back:

In the figure: A client asks the API server for a Secret. RBAC decides whether it may, and the API server returns the value readable. Between the API server and etcd the value is encrypted, so etcd, its disk and its backups hold only scrambled bytes. The key is held by the API server or by an outside key service.

It stops someone who has the stored data without the key: a backup in the wrong storage bucket, a disk that was thrown away, or direct access to etcd.

It does nothing about the other side. Anyone RBAC allows to read a Secret still gets it in the clear, and so does any Pod that mounts it. For those, see Understanding Your Access and Handling Secrets Safely.

## Does Yours Do It?

On a managed cluster, the provider decides, and has probably written it down. Amazon EKS encrypts all API data by default from Kubernetes 1.28. Google GKE encrypts the disks underneath by default, and encrypting Secrets separately with your own key is an option you turn on. Azure AKS has an option too. Your provider's page is linked at the end.

On a cluster you run, look for the API server flag dash dash encryption provider config. If it isn't there, nothing is encrypted. If it is, the file it names still has to be right, so look at the data itself. Create a Secret with a value you'll recognize, then read it from etcd on a control plane machine:

The code is on the page.

If you can see find-me, it isn't encrypted. An encrypted value starts with a label that says how:

The page shows it.

## Where Should the Key Live?

The choice that matters most is where the key is kept, because whoever has the key and the data has the Secrets.

Here are five providers and, for each one, the the key is and the use it.

kms (v2): the key is, In a separate key management service (KMS); use it, First choice, wherever you have one.

secretbox: the key is, In a file on each control plane machine; use it, When you don't have a key service.

aesgcm: the key is, In the same file; use it, No. It's only safe if the key changes every 200,000 writes.

aescbc: the key is, In the same file; use it, No. The Kubernetes documentation calls it weak.

identity: the key is, Nowhere: this one means don't encrypt; use it, Only while turning encryption on or off.

With a KMS, the machine asks an outside service to unlock the data. Access can be logged and cut off there, and a copy of the machine's disk isn't enough. With secretbox, the key sits in a file beside the API server. That still protects the backups, as long as the file isn't in them. It doesn't protect against someone who has taken over the control plane machine.

The rest of this article uses secretbox, because it needs nothing else and shows every step. With a KMS, only the provider block is different.

## Turn It On.

Generate a key of 32 random bytes:

The command is on the page.

Then write the configuration:

Note one. The first provider in the list encrypts everything that's written. The others are only tried when reading.

Note two. The name is stored with every Secret, so put a date in it. You'll see at a glance which key was used.

Note three. Lets the API server read the Secrets that were stored before today. If identity were first, nothing would be encrypted, and nothing would tell you.

This file is now one of the most sensitive in the cluster. Make it readable only by root (chmod 600), and keep it out of Git and out of the etcd backups. Store a copy where you keep your other recovery credentials.

Copy the same file to every control plane machine, and add the flag to the API server's configuration on each:

The page shows it.

With the second flag, the API server notices when the file changes, within about a minute, and doesn't need a restart next time.

## Rewrite What's Already There.

Turning it on changes only what's written from now on. Every Secret that already existed is still in the database exactly as it was. To encrypt those, read each one and write it back:

The command is on the page.

The API server decrypts or reads each one, and stores it with the first provider in the list. If something else updates a Secret while this runs, that one fails with a conflict. Run the command again.

Now check an old Secret in etcd, not a new one. When every Secret starts with k8s enc, remove the identity line, so that the API server refuses anything stored in the clear.

Backups from before today still hold the readable values. Delete them once you have good new ones. If any of them was ever somewhere it shouldn't have been, rotate those credentials.

## Rotate the Key.

Rotation follows from the same two rules: the first key writes, and all of them read.

In the figure: Rotating a key in four steps. One: add the new key second, on every control plane machine, so all of them can read it. Two: move it to first, so new writes use it. Three: rewrite every Secret. Four: remove the old key, after the last backup that needs it is gone.

Add the new key as the second entry, on every control plane machine. Nothing uses it yet, but all of them can read it. Move it to the top, on every machine. New writes use it. Rewrite every Secret with the command above. Remove the old key, once you've checked that no Secret still carries its name.

With a single control plane machine, steps 1 and 2 can be one change. With several, they can't. A machine that has the new key first would write Secrets that the others can't read yet.

## What Happens If You Remove It Too Soon.

If a key is gone while any Secret still needs it, that Secret is lost:

The page shows it.

It's worse than one Secret. In the same test, kubectl get secrets failed for the whole namespace because of the one it couldn't read, and the API server stopped reporting itself as ready. Putting the old key back fixes it, if you still have it.

The same applies to backups. An etcd backup needs the key that was in use when it was made. Keep each old key, stored safely away from the backups, for as long as you keep a backup that needs it. Then test a restore, since that's when you'd find out.

## Quick Recap.

Here are six questions and, for each one, the answer.

Are Secrets encrypted by default?: Not on a cluster you run yourself.

Who is stopped?: Someone with the database, its disk or a backup, and no key.

Who isn't?: Anyone RBAC lets read the Secret.

Which provider encrypts?: The first in the list.

What about existing Secrets?: Unchanged until you rewrite them.

When can an old key go?: After every Secret is rewritten and every backup that needs it is gone.
