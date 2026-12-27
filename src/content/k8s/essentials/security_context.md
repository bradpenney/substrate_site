---
title: "Kubernetes securityContext: Hardening a Container"
heading: "Securing Your Containers"
description: "Five securityContext settings that decide what an attacker can do from inside your container, how to apply them without breaking the app, and how to check."
date: "2026-12-26 21:37"
reviewed: "2026-12-26"
level: Essentials
---

Most container images run as root unless told otherwise, and Kubernetes doesn't tell them otherwise. The app works, ships and gets forgotten. Then a flaw in the app, or in one of its libraries, lets someone run commands inside the container, and everything the container was allowed to do now belongs to them.

`securityContext` decides how much that is. It's a block of fields in the Pod spec, about ten lines for a typical web app, and each field takes away one thing an attacker would reach for next. This article follows that order: what an intruder tries, which setting stops it, and what the setting breaks if your app was relying on it.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **What each setting takes away** from someone who gets into your container
- **Pod level or container level**: where each field goes, and which one wins
- **A complete hardened Deployment** you can adapt
- **What breaks**, and the fix for each case
- **How to confirm** the settings took effect
:::

<figure>
<img src="/images/k8s/security_context/what_each_stops.svg" alt="Five moves an intruder makes inside a container, each blocked by one setting. Act as root: runAsNonRoot true. Install a tool on the filesystem: readOnlyRootFilesystem true. Gain privileges through a setuid program: allowPrivilegeEscalation false. Use one of root's powers, such as forging packets: capabilities drop ALL. Call a rarely used part of the kernel: seccompProfile RuntimeDefault." loading="lazy">
<figcaption>Each setting removes one move. None of them stops the break-in itself; they decide what it's worth.</figcaption>
</figure>

## Why the Default Is a Problem

A container is a Linux process with a restricted view of the machine, and it shares the node's kernel with every other container there ([Namespaces and cgroups](/linux/efficiency/namespaces_cgroups/) covers how). Root inside the container is, by default, the same user ID as root on the node: UID 0. The container's walls stop it from acting like the node's root. If a kernel or runtime bug opens a hole in those walls, whoever comes through it as UID 0 arrives with far more than someone who comes through as UID 1000.

The app rarely needs any of this. A web server that listens on a high port and writes logs to standard output has no use for root, for a writable `/usr/bin`, or for the right to load a network driver. Removing what the app doesn't use costs it nothing.

## Five Settings, Five Moves

The settings are listed in the order they'd frustrate an intruder.

### Don't Run as Root

Root is where most attacks want to start, so take it away first:

```yaml title="Run as an ordinary user"
securityContext:
  runAsNonRoot: true  # (1)!
  runAsUser: 1000  # (2)!
  runAsGroup: 1000  # (3)!
```

1. A check, not a change: the `kubelet` refuses to start the container if it would run as UID 0.
2. The change: run as UID 1000, whatever the image says.
3. Set the group too. Leave it out and the process can end up in group 0, root's group, which owns a surprising number of files.

`runAsNonRoot` on its own is worth having even when the image already uses an ordinary user. If someone later swaps the base image for one that runs as root, the Pod fails to start instead of quietly getting more powerful.

### Make the Root Filesystem Read-Only

The next move is to bring in a tool or alter the app itself. Both need somewhere to write:

```yaml title="No writes outside the paths you grant"
securityContext:
  readOnlyRootFilesystem: true
```

The app's code, its libraries and the system's programs can't be changed while the container runs. Paths the app does need to write to are granted one at a time, by mounting a volume there; the complete example below does it for `/tmp`.

### Block Privilege Escalation

An ordinary user can still become root by running a program that has the set-user-ID bit, such as `sudo` or `su` ([File Permissions](/linux/essentials/file_permissions/) explains the bit). One field turns that off:

```yaml title="No gaining privileges after the start"
securityContext:
  allowPrivilegeEscalation: false
```

It sets the kernel's `no_new_privs` flag on the process, and every process it starts inherits the flag. Set-user-ID programs still run, but they no longer change who you are.

### Drop Every Capability

Linux splits root's powers into about 40 [capabilities](/linux/efficiency/capabilities/): changing file owners, sending raw packets, binding low ports and so on. Container runtimes grant about a dozen by default. An app that isn't managing the system needs none:

```yaml title="Start from nothing"
securityContext:
  capabilities:
    drop:
      - ALL  # (1)!
```

1. If the app does need one, add it back by name with `add:`. Then the exception is written down where a reviewer will see it.

### Filter System Calls

Every escape through the kernel begins with a system call, often an obscure one. A seccomp (secure computing mode) profile is an allow-list of the calls a process may make:

```yaml title="Use the runtime's filter"
securityContext:
  seccompProfile:
    type: RuntimeDefault  # (1)!
```

1. The container runtime's own profile. It blocks dozens of calls that ordinary programs never make.

Without this field, a Pod runs with no filter at all unless the node's administrator has turned one on for everybody. That surprises people used to Docker, which applies its profile automatically.

## Pod Level or Container Level

`securityContext` exists in two places, and some fields work in only one of them.

<figure>
<img src="/images/k8s/security_context/two_levels.svg" alt="Where each securityContext field can go. In the Pod's securityContext only: fsGroup. In either, with the container's value winning: runAsNonRoot, runAsUser, runAsGroup and seccompProfile. In the container's securityContext only: readOnlyRootFilesystem, allowPrivilegeEscalation and capabilities." loading="lazy">
<figcaption>Identity can be set once for the whole Pod. The rest has to be repeated for every container.</figcaption>
</figure>

Settings under `spec.securityContext` apply to every container in the Pod. Settings under `spec.containers[].securityContext` apply to that container, and win where both set the same field. The usual split is to put identity (`runAsNonRoot`, `runAsUser`, `seccompProfile`) on the Pod, and the rest on each container.

The container-only fields are the ones that get missed. Adding a sidecar or an init container means repeating them there: nothing is inherited from the container next door.

## Putting It Together

Here's a stateless web app with all five applied:

```yaml title="deployment.yaml"
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      securityContext:  # (1)!
        runAsNonRoot: true
        runAsUser: 1000
        runAsGroup: 1000
        fsGroup: 1000  # (2)!
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: web
          image: nginxinc/nginx-unprivileged:1.29  # (3)!
          ports:
            - containerPort: 8080  # (4)!
          securityContext:  # (5)!
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
            capabilities:
              drop:
                - ALL
          volumeMounts:
            - name: tmp
              mountPath: /tmp  # (6)!
      volumes:
        - name: tmp
          emptyDir: {}  # (7)!
```

1. The Pod level: identity and the system-call filter, for every container.
2. Volumes that support it are made writable by group 1000, so the non-root user can use them.
3. A build of NGINX made to run without root. It keeps its temporary files and PID file in `/tmp`.
4. A high port. The Service in front can still offer port 80 and send it to `targetPort: 8080`.
5. The container level: the three fields that only exist here.
6. The one place this container may write.
7. Scratch space that lasts as long as the Pod. It survives a container restart, and goes when the Pod is deleted.

As with any other manifest, this belongs in the config repository, and reaches the cluster the way the rest of your workloads do.

:::success[Check that it took effect]
Ask the running container who it is and what it holds. This needs permission to use `kubectl exec`, and changes nothing:

```bash title="Inside the container"
kubectl exec deploy/web -- id
# uid=1000 gid=1000 groups=1000

kubectl exec deploy/web -- grep -E 'CapEff|NoNewPrivs|Seccomp:' /proc/1/status
# CapEff:     0000000000000000
# NoNewPrivs: 1
# Seccomp:    2
```

`CapEff` is the set of capabilities in effect: all zeros means none. `Seccomp: 2` means a filter is active.
:::

## When It Breaks the App

Hardening breaks apps that were relying on what you removed. The failure usually names the setting, and four cases cover most of them.

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `Read-only file system` or a permission error at startup | The app writes somewhere on its root filesystem: a cache, a PID file, a temporary directory | Mount an `emptyDir` at exactly that path |
| `container has runAsNonRoot and image will run as root` | The image runs as root | Use an image built to run without root, or add a `USER` line to your own Dockerfile |
| `image has non-numeric user (app), cannot verify user is non-root` | The image names its user, and the `kubelet` can't tell what number that is | Set `runAsUser` to the number, or use a number in `USER` |
| `Permission denied` binding port 80 | Ports below 1024 can need a capability you dropped, depending on the container runtime's settings | Listen on a high port, and let the Service offer 80 |

The second and third stop the container before it starts, so its status is `CreateContainerConfigError`. `kubectl describe pod` shows the message under Events.

:::warning[Don't fix it by going back to root]
Setting `runAsUser: 0`, or `privileged: true`, makes every row of that table go away. `privileged` also hands the container every capability, no system-call filter, and the node's devices, which is close to being root on the node. If a vendor's image insists on it, treat that as a finding about the image.
:::

## Why This Matters for Platform Work

On a shared cluster, one team's compromised container sits on the same kernel as everyone else's. These settings are what keeps an incident in one Pod from becoming an incident on the node.

They're also moving from advice to requirement. Kubernetes has a built-in check that rejects Pods without them, namespace by namespace, and four of the five are mandatory at its strictest level. [Meeting Pod Security Standards](/k8s/essentials/pod_security_standards/) covers it.

There's a further step for workloads that need it. Setting `hostUsers: false` in the Pod spec gives the Pod its own range of user IDs, so that even root inside it is an unprivileged user on the node. It's a stable feature from Kubernetes 1.36, and depends on the node's kernel and runtime.

## Practice Exercises

::::question[Exercise 1: What did the intruder get?]{collapsed}
Someone finds a way to run commands in a container whose spec has `runAsNonRoot: true`, `runAsUser: 1000`, and nothing else from this article. Which of the five moves are still open to them?

:::tip[Solution]{collapsed}
Four of the five:

- They can write wherever UID 1000 can write, including any directory the image left open, and run what they put there.
- They can try set-user-ID programs in the image, because escalation is still allowed.
- If one works, they become root with the runtime's default capabilities.
- They can make any system call, unless the node applies a filter by default.

Running as an ordinary user is the most valuable single setting, and it depends on the others to hold.
:::

::::

::::question[Exercise 2: Fix the crash without undoing the setting]{collapsed}
After you set `readOnlyRootFilesystem: true`, an app fails with `open /var/cache/app/sessions.db: read-only file system`. Fix it, and keep the root filesystem read-only.

:::tip[Solution]{collapsed}
Mount a writable volume at that path only:

```yaml title="One writable path"
spec:
  containers:
    - name: app
      securityContext:
        readOnlyRootFilesystem: true
      volumeMounts:
        - name: cache
          mountPath: /var/cache/app
  volumes:
    - name: cache
      emptyDir: {}
```

If the sessions must survive the Pod being replaced, an `emptyDir` is the wrong home for them. They belong in a database or on persistent storage.
:::

::::

::::question[Exercise 3: Which container was missed?]{collapsed}
A Pod sets all five settings on its `web` container. A reviewer says the Pod still isn't hardened. What should you look for?

:::tip[Solution]{collapsed}
Other containers. `readOnlyRootFilesystem`, `allowPrivilegeEscalation` and `capabilities` exist only at container level, so an init container or a sidecar without them runs with the defaults, in the same Pod, sharing its network and volumes. List them all:

```bash title="Every container's settings"
kubectl get pod web-7d4b9 -o jsonpath='{range .spec.initContainers[*]}{.name}: {.securityContext}{"\n"}{end}{range .spec.containers[*]}{.name}: {.securityContext}{"\n"}{end}'
```
:::

::::

## Quick Recap

| Setting | What it takes away | Where it goes |
| :--- | :--- | :--- |
| `runAsNonRoot`, `runAsUser`, `runAsGroup` | Being root | Pod or container |
| `readOnlyRootFilesystem: true` | Writing tools or changing the app | Container only |
| `allowPrivilegeEscalation: false` | Becoming root through a set-user-ID program | Container only |
| `capabilities.drop: [ALL]` | Root's individual powers | Container only |
| `seccompProfile: RuntimeDefault` | Rarely used system calls | Pod or container |

## What's Next?

The container now holds as little power as it can. It usually still holds something valuable, though: the credentials the app needs to do its job.

**Next:** [Handling Secrets Safely](/k8s/essentials/handling_secrets/): where credentials escape from, and what to do when one does.

## Further Reading

### Official Documentation

- [Configure a Security Context for a Pod or Container](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) - Every field, with examples
- [Restrict a Container's Syscalls with seccomp](https://kubernetes.io/docs/tutorials/security/seccomp/) - What the profiles do, and how to write one
- [User Namespaces](https://kubernetes.io/docs/concepts/workloads/pods/user-namespaces/) - What `hostUsers: false` changes

### Deep Dives

- [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html) - What each capability grants
- [no_new_privs](https://docs.kernel.org/userspace-api/no_new_privs.html) - The kernel flag behind `allowPrivilegeEscalation`

### Related Articles

- [Pods: What Actually Runs Your Application](/k8s/essentials/pods/) - The spec these fields live in
- [Capabilities](/linux/efficiency/capabilities/) - Root's powers, one at a time
- [Namespaces and cgroups](/linux/efficiency/namespaces_cgroups/) - What a container is to the kernel
