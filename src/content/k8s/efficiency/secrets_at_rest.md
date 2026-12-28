---
title: "Encrypt Kubernetes Secrets at Rest in etcd"
heading: "Encrypting Secrets at Rest"
description: "Kubernetes stores Secrets readable in etcd until you configure encryption. Check your cluster, turn it on, rewrite what's already there, and rotate the key."
date: "2026-12-28 07:31"
reviewed: "2026-12-28"
level: Efficiency
---

Every object in a Kubernetes cluster is stored in a database called `etcd`. This is what it holds for a Secret, on a cluster with the default settings:

```text title="A Secret, read straight from etcd (shortened)"
|k8s.....v1..Secr|
|et........db-cre|
|dentials....paym|
|ents".*$2e4eba97|
 ...
|B..!..password..|
|correct-horse-ba|
|ttery..Opaque.."|
```

The password is there to read. It isn't even base64, which is only how the API shows it. Role-based access control (RBAC) guards the API, and nobody needed the API for this: a copy of the database was enough. A backup is a copy of the database.

This article checks whether your cluster does this, turns encryption on, and deals with the two steps that are easy to miss: the Secrets that were stored before, and what happens to the key.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Say what encryption at rest protects against, and what it doesn't
- Check whether a cluster really encrypts its Secrets
- Turn it on, and rewrite the Secrets that were stored before
- Rotate a key without losing anything
:::

## What It Protects

Encryption at rest happens inside the API server, on the way to the database and on the way back:

<figure>
<img src="/images/k8s/secrets_at_rest/where_it_happens.svg" alt="A client asks the API server for a Secret. RBAC decides whether it may, and the API server returns the value readable. Between the API server and etcd the value is encrypted, so etcd, its disk and its backups hold only scrambled bytes. The key is held by the API server or by an outside key service." loading="lazy">
<figcaption>Everything to the right of the API server is scrambled. Everything to the left is as before.</figcaption>
</figure>

It stops someone who has the stored data without the key: a backup in the wrong storage bucket, a disk that was thrown away, or direct access to `etcd`.

It does nothing about the other side. Anyone RBAC allows to read a Secret still gets it in the clear, and so does any Pod that mounts it. For those, see [Understanding Your Access](/k8s/essentials/understanding_access/) and [Handling Secrets Safely](/k8s/essentials/handling_secrets/).

## Does Yours Do It?

**On a managed cluster,** the provider decides, and has probably written it down. Amazon EKS encrypts all API data by default from Kubernetes 1.28. Google GKE encrypts the disks underneath by default, and encrypting Secrets separately with your own key is an option you turn on. Azure AKS has an option too. Your provider's page is linked at the end.

**On a cluster you run,** look for the API server flag `--encryption-provider-config`. If it isn't there, nothing is encrypted. If it is, the file it names still has to be right, so look at the data itself. Create a Secret with a value you'll recognize, then read it from `etcd` on a control plane machine:

```bash title="Read a test Secret from the database (kubeadm paths)"
kubectl create secret generic probe -n default --from-literal=word=find-me

sudo ETCDCTL_API=3 etcdctl \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  get /registry/secrets/default/probe --print-value-only | hexdump -C | head
```

If you can see `find-me`, it isn't encrypted. An encrypted value starts with a label that says how:

```text title="An encrypted Secret"
k8s:enc:secretbox:v1:key-2026-12:.....]......MF.."z...'....J
```

## Where Should the Key Live?

The choice that matters most is where the key is kept, because whoever has the key and the data has the Secrets.

| Provider | The key is | Use it |
| :--- | :--- | :--- |
| `kms` (v2) | In a separate key management service (KMS) | **First choice**, wherever you have one |
| `secretbox` | In a file on each control plane machine | When you don't have a key service |
| `aesgcm` | In the same file | No. It's only safe if the key changes every 200,000 writes |
| `aescbc` | In the same file | No. The Kubernetes documentation calls it weak |
| `identity` | Nowhere: this one means "don't encrypt" | Only while turning encryption on or off |

With a KMS, the machine asks an outside service to unlock the data. Access can be logged and cut off there, and a copy of the machine's disk isn't enough. With `secretbox`, the key sits in a file beside the API server. That still protects the backups, as long as the file isn't in them. It doesn't protect against someone who has taken over the control plane machine.

The rest of this article uses `secretbox`, because it needs nothing else and shows every step. With a KMS, only the provider block is different.

## Turn It On

Generate a key of 32 random bytes:

```bash title="Make a key"
head -c 32 /dev/urandom | base64
```

Then write the configuration:

```yaml title="/etc/kubernetes/encryption.yaml"
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources: ["secrets"]
    providers:
      - secretbox:  # (1)!
          keys:
            - name: key-2026-12  # (2)!
              secret: <the key you generated>
      - identity: {}  # (3)!
```

1. **The first provider in the list encrypts everything that's written.** The others are only tried when reading.
2. The name is stored with every Secret, so put a date in it. You'll see at a glance which key was used.
3. Lets the API server read the Secrets that were stored before today. If `identity` were first, nothing would be encrypted, and nothing would tell you.

This file is now one of the most sensitive in the cluster. Make it readable only by root (`chmod 600`), and keep it out of Git and out of the `etcd` backups. Store a copy where you keep your other recovery credentials.

Copy the same file to every control plane machine, and add the flag to the API server's configuration on each:

```text title="Flags for kube-apiserver"
--encryption-provider-config=/etc/kubernetes/encryption.yaml
--encryption-provider-config-automatic-reload=true
```

With the second flag, the API server notices when the file changes, within about a minute, and doesn't need a restart next time.

## Rewrite What's Already There

Turning it on changes only what's written from now on. Every Secret that already existed is still in the database exactly as it was. To encrypt those, read each one and write it back:

```bash title="Caution: rewrites every Secret in the cluster, unchanged"
kubectl get secrets --all-namespaces -o json | kubectl replace -f -
```

The API server decrypts or reads each one, and stores it with the first provider in the list. If something else updates a Secret while this runs, that one fails with a conflict. Run the command again.

Now check an *old* Secret in `etcd`, not a new one. When every Secret starts with `k8s:enc:`, remove the `identity` line, so that the API server refuses anything stored in the clear.

Backups from before today still hold the readable values. Delete them once you have good new ones. If any of them was ever somewhere it shouldn't have been, [rotate those credentials](/k8s/essentials/handling_secrets/).

## Rotate the Key

Rotation follows from the same two rules: the first key writes, and all of them read.

<figure>
<img src="/images/k8s/secrets_at_rest/rotation.svg" alt="Rotating a key in four steps. One: add the new key second, on every control plane machine, so all of them can read it. Two: move it to first, so new writes use it. Three: rewrite every Secret. Four: remove the old key, after the last backup that needs it is gone." loading="lazy">
<figcaption>The old key goes last. Until step 3 is finished, most of your Secrets still need it.</figcaption>
</figure>

1. **Add the new key as the second entry,** on every control plane machine. Nothing uses it yet, but all of them can read it.
2. **Move it to the top,** on every machine. New writes use it.
3. **Rewrite every Secret** with the command above.
4. **Remove the old key,** once you've checked that no Secret still carries its name.

With a single control plane machine, steps 1 and 2 can be one change. With several, they can't. A machine that has the new key first would write Secrets that the others can't read yet.

### What Happens If You Remove It Too Soon

If a key is gone while any Secret still needs it, that Secret is lost:

```text title="kubectl get secret db-credentials"
Error from server (InternalError): Internal error occurred: StorageError: corrupt object, ...
no matching key was found for the provided Secretbox transformer
```

It's worse than one Secret. In the same test, `kubectl get secrets` failed for the whole namespace because of the one it couldn't read, and the API server stopped reporting itself as ready. Putting the old key back fixes it, if you still have it.

The same applies to backups. An `etcd` backup needs the key that was in use when it was made. Keep each old key, stored safely away from the backups, for as long as you keep a backup that needs it. Then test a restore, since that's when you'd find out.

## Practice Exercises

::::question[Exercise 1: Turned On, Still Readable]{collapsed}
A team added the flag and the file six months ago. An auditor opens last night's `etcd` backup and finds a database password in it. Give two possible reasons.

:::tip[Solution]{collapsed}
1. **It was never rewritten.** The Secret was created before encryption was turned on and hasn't changed since.
2. **`identity` is first in the list,** so nothing has been encrypted at all.

Look at a new Secret in `etcd` to tell them apart. If a new one is encrypted, it's the first reason.
:::
::::

::::question[Exercise 2: Is It Worth It?]{collapsed}
"The key is in a file on the same machine as the database, so this does nothing." Is that right?

:::tip[Solution]{collapsed}
Partly. Someone with root on that machine has both, so against them it does nothing.

Data leaves the machine more often than people break into it, though. Backups are copied to other storage, and disks are replaced. Those copies have the data and not the key, provided the key file was left out of the backup. A KMS closes the rest of the gap.
:::
::::

::::question[Exercise 3: The Restore]{collapsed}
You rotate the key in June and delete the old one. In July a mistake means restoring a backup from May. What happens?

:::tip[Solution]{collapsed}
The Secrets in it were encrypted with the old key, so none of them can be read. The API server fails on them as shown above.

Everything else in the backup is fine, since only Secrets were encrypted. If the Secrets come from an outside [secret manager](/k8s/essentials/config_and_secrets/), it can supply them again. If they existed only in the cluster, they're gone.
:::
::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **Are Secrets encrypted by default?** | Not on a cluster you run yourself |
| **Who is stopped?** | Someone with the database, its disk or a backup, and no key |
| **Who isn't?** | Anyone RBAC lets read the Secret |
| **Which provider encrypts?** | The first in the list |
| **What about existing Secrets?** | Unchanged until you rewrite them |
| **When can an old key go?** | After every Secret is rewritten and every backup that needs it is gone |

## What's Next

**[Who Did That? Reading the Audit Log](/k8s/efficiency/audit_log/)**: the database is covered, so what's left is the API. The audit log shows who has been reading Secrets through it.

## Further Reading

### Official Documentation

- [Encrypting Confidential Data at Rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/): every provider, and the full procedure for several control plane machines
- [Using a KMS provider](https://kubernetes.io/docs/tasks/administer-cluster/kms-provider/): keeping the key outside the cluster
- [Amazon EKS envelope encryption](https://docs.aws.amazon.com/eks/latest/userguide/envelope-encryption.html)
- [GKE application-layer secrets encryption](https://cloud.google.com/kubernetes-engine/docs/how-to/encrypting-secrets)
- [AKS KMS etcd encryption](https://learn.microsoft.com/en-us/azure/aks/use-kms-etcd-encryption)

### Related Articles

- [ConfigMaps and Secrets](/k8s/essentials/config_and_secrets/): what a Secret does and doesn't protect
- [Public-Key Cryptography](/cs/efficiency/security/public_key_cryptography/): the other kind of encryption, where the two sides don't share a key
