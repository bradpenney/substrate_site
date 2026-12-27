---
title: "Kubernetes RBAC: Reading and Granting Access"
heading: "Understanding Your Access"
description: "How Kubernetes decides what you may do: read a Forbidden error, check with kubectl auth can-i, and give a workload the few permissions it needs."
date: "2026-12-26 21:37"
reviewed: "2026-12-26"
level: Essentials
---

On a shared cluster, sooner or later a command comes back like this:

```text title="Refused"
Error from server (Forbidden): pods is forbidden: User "dana" cannot list
resource "pods" in API group "" in the namespace "payments"
```

Nothing is broken. The cluster checked whether Dana may do this, found no rule that says so, and refused. Kubernetes checks requests from people, pipelines and Pods alike, using **role-based access control (RBAC)**. One group skips the check, and it's [covered below](#the-identity-rbac-never-checks).

Every RBAC rule answers one question: *who* may do *what*, *where*. The error above is that question with the answer "no", and granting access is writing the same sentence with the answer "yes". This article reads the sentence first, then writes one.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **How to read a `Forbidden` error**, and ask for exactly what's missing
- **`kubectl auth can-i`**: checking before you're refused
- **Service accounts**: the identity your Pods use, and why it isn't yours
- **How to write** a Role and a RoleBinding that grant only what's needed
- **Permissions that are bigger than they look**
:::

## Who, What and Where

Three pieces make up a rule, and each is its own part of the picture:

<figure>
<img src="/images/k8s/understanding_access/who_what_where.svg" alt="How a RoleBinding joins two things. On the left, who: a subject, which is a user, a group or a service account. On the right, what: a Role listing verbs on resources, here get, list and watch on pods. In the middle the RoleBinding joins them. All of it sits inside one namespace, payments, which is where. Underneath: no binding means no access." loading="lazy">
<figcaption>Neither side does anything alone. A Role nobody is bound to grants nothing.</figcaption>
</figure>

- A **Role** says *what*: a list of verbs (`get`, `list`, `create`, `delete`) on resources (`pods`, `services`, `secrets`).
- A **subject** says *who*: a user, a group, or a service account.
- A **RoleBinding** joins the two, inside one namespace, which is *where*.

Two properties explain most of how RBAC behaves. It's an **allow-list**: anything not granted is refused. And it only adds: no rule can say "except". If two bindings apply to you, you get everything in both, and the only way to take something away is to stop granting it.

Some things don't live in a namespace, such as nodes and namespaces themselves. For those, and for access that should cover every namespace, there are cluster-wide versions: **ClusterRole** and **ClusterRoleBinding**. A RoleBinding can also point at a ClusterRole. That grants its rules in the one namespace, and lets a team write a set of permissions once and reuse it.

## Reading the Refusal

The message contains the whole sentence. Taken apart, Dana's says:

| Part | In the message | Meaning |
| :--- | :--- | :--- |
| **Who** | `User "dana"` | The identity the cluster saw, which may not be the one you expected |
| **What** | `list` ... `"pods"` | The verb and the resource |
| **API group** | `""` | The core group: Pods, Services, Secrets, ConfigMaps. Deployments are in `apps` |
| **Where** | `"payments"` | The namespace |

Check the first and last before asking for anything. A wrong context or a missing `-n` produces the same error as missing permission, and only you can fix those. This shows who the cluster thinks you are:

```bash title="Which identity am I using? (read-only)"
kubectl auth whoami
# ATTRIBUTE   VALUE
# Username    dana
# Groups      [payments-dev system:authenticated]
```

If the identity and namespace are right, you have a precise request: "Please grant `payments-dev` the `list` verb on `pods` in `payments`." It can be approved as written. "I need more access" can't.

## Checking Before You're Refused

`kubectl auth can-i` asks the same question without attempting the action:

```bash title="Ask first (read-only)"
kubectl auth can-i create deployments -n payments
# yes

kubectl auth can-i get secrets -n payments
# no

kubectl auth can-i --list -n payments  # (1)!
```

1. Everything you may do in that namespace. The list starts with a few entries that every signed-in user has.

It exits with an error status when the answer is no, so a pipeline can check its own permissions and stop before it's half finished.

## Your Pods Have Their Own Identity

You reach the cluster as a user. A Pod reaches it as a **service account**, and what you may do has no bearing on what your Pod may do.

Every namespace has a service account called `default`, and a Pod that doesn't name one gets it. Kubernetes then places a token for that identity in the container, under `/var/run/secrets/kubernetes.io/serviceaccount/`. The token is short-lived and renewed automatically. Whoever gets into the container can use it.

`default` can do almost nothing until someone grants it something. That's the trap: binding a Role to `default` fixes one app and quietly gives the same access to every other Pod in the namespace that didn't name a service account. So:

- **The app never calls the Kubernetes API** (most don't): set `automountServiceAccountToken: false` in the Pod spec, and there's no token to steal.
- **The app does call it:** give it a service account of its own.

## Granting Access

Now to write the sentence. A dashboard needs to show the Pods in `payments` and their logs. *Who* is the dashboard, *what* is reading Pods and logs, *where* is `payments`:

```yaml title="dashboard-access.yaml"
apiVersion: v1
kind: ServiceAccount
metadata:
  name: dashboard  # (1)!
  namespace: payments
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: payments  # (2)!
rules:
  - apiGroups: [""]  # (3)!
    resources: ["pods", "pods/log"]  # (4)!
    verbs: ["get", "list", "watch"]  # (5)!
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: dashboard-reads-pods
  namespace: payments
subjects:
  - kind: ServiceAccount
    name: dashboard
    namespace: payments
roleRef:  # (6)!
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
```

1. An identity for this app alone. The Pod uses it by setting `serviceAccountName: dashboard`.
2. A Role applies only in its own namespace.
3. The core group, written as an empty string. For Deployments it would be `apps`.
4. Logs are a separate resource, `pods/log`. Being allowed to read Pods doesn't include them.
5. The three verbs that make up reading. Nothing here can change anything.
6. This can't be edited later. To point a binding at another Role, you delete it and create a new one.

This goes in the config repository with the app's other manifests. That gives every permission in the cluster an author, a reviewer and a date.

Once it's applied, check it from the other side, including something that should be refused:

```bash title="Ask on the service account's behalf (read-only)"
kubectl auth can-i list pods -n payments \
  --as=system:serviceaccount:payments:dashboard  # (1)!
# yes

kubectl auth can-i delete pods -n payments \
  --as=system:serviceaccount:payments:dashboard
# no
```

1. `--as` needs permission to impersonate, which administrators have and most people don't. If you're refused here, ask whoever runs the cluster to check.

For people rather than apps, look at the built-in ClusterRoles before writing your own. `view` reads most things in a namespace and leaves out Secrets, `edit` changes them, and `admin` also manages access. Bind them to groups rather than to individuals, so that joining or leaving a team is a change in one place.

## Permissions That Are Bigger Than They Look

A few grants give away much more than their names suggest. These deserve a second reviewer:

| Grant | What it really allows |
| :--- | :--- |
| `create` on Pods, Deployments or Jobs | Running a Pod as **any** service account in the namespace, and mounting any Secret in it |
| `list` or `watch` on Secrets | Reading every value: a list returns the contents, not just the names |
| `create` on `pods/exec` | A shell in any Pod there, with whatever that Pod can reach |
| `bind`, `escalate` or `impersonate` | Giving yourself permissions you were never granted |
| `*` in verbs or resources | Everything that exists today, and everything installed later |
| `cluster-admin` | All of it, everywhere |

The first row is why a namespace is the real boundary. Two apps that must not read each other's credentials belong in different namespaces, however carefully the Roles inside one are written.

:::danger[Never give a workload `cluster-admin`]
It's a common line in install instructions, because it makes every permission error disappear. It also means that a flaw in that one app hands over the whole cluster. If a tool asks for it, look for the list of what it really uses; if there isn't one, start from nothing and add what the errors name.
:::

## The Identity RBAC Never Checks

Everything so far has one exception. A member of the group `system:masters` is allowed to do anything, and RBAC isn't consulted. No Role can limit it and no binding needs to exist. Many clusters hand out exactly that identity as the first admin kubeconfig, in the form of a client certificate, and Kubernetes can't revoke a certificate before it expires.

So a copy of that file is the whole cluster, for as long as the certificate lasts. `kubectl auth whoami` tells you whether you're using it: `system:masters` shouldn't appear among your groups.

What to use instead:

- **For every day:** an identity of your own, bound to read access that leaves out Secrets.
- **For changes that need more:** elevated access that you ask for, with a reason, and that ends by itself after a few hours. An expiry built into the credential is the safest kind, because the API server enforces it even when nothing else is running.
- **For emergencies:** the `system:masters` file, locked away and used for nothing else.

## Why This Matters for Platform Work

Access tends to grow. Each grant is made to unblock somebody, and nobody is ever blocked by having too much, so nobody asks for it to be removed. Keeping the rules in Git gives you something to review: a list of who can do what, with the reason in the commit that added it.

When you're the one being asked, grant the verb and the resource in the request, and nothing next to them. "Just give them `edit`" saves five minutes, and becomes the reason a stolen laptop can change production.

## Practice Exercises

::::question[Exercise 1: Write the request]{collapsed}
A pipeline fails with this. What exactly do you ask for?

```text
Error from server (Forbidden): deployments.apps "web" is forbidden: User
"system:serviceaccount:ci:deployer" cannot patch resource "deployments"
in API group "apps" in the namespace "staging"
```

:::tip[Solution]{collapsed}
"Please allow the service account `deployer` in namespace `ci` to `patch` `deployments` (API group `apps`) in the namespace `staging`."

The service account and the target are in different namespaces. That works: the Role and RoleBinding go in `staging`, where the access applies, and the binding's subject names `ci` as the service account's namespace.

There's a better question behind it. A pipeline that can change Deployments is a credential worth stealing. In a GitOps setup the pipeline publishes an artifact, the cluster pulls it, and `deployer` needs no access at all.
:::

::::

::::question[Exercise 2: It works for me]{collapsed}
An app lists Pods in its own namespace. You can run `kubectl get pods` there. The app gets `Forbidden`. Why, and what's the fix?

:::tip[Solution]{collapsed}
The app isn't you. Its Pod has no `serviceAccountName`, so it runs as `default`, which hasn't been granted anything. The error names the identity: `system:serviceaccount:payments:default`.

Create a service account for the app, bind it to a Role with `list` on `pods`, and set `serviceAccountName` in the Pod spec. Don't bind the Role to `default`: every other Pod in the namespace would get it too.
:::

::::

::::question[Exercise 3: Who can read this Secret?]{collapsed}
In `payments`, only the group `payments-leads` has `get` on Secrets. The group `payments-dev` has `create` on Deployments and nothing on Secrets. Can a developer read the database password?

:::tip[Solution]{collapsed}
Yes. They can create a Deployment whose Pod mounts the Secret and prints it, or runs as a service account that may read it. If they can also read logs, they have the password.

A Role can't fix this from inside the namespace. Your options are to keep that credential in a namespace where developers can't create workloads, or to accept that whoever deploys an app can read its credentials, and make those credentials narrow.
:::

::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **What's a rule?** | Who may do what, where: a subject and a Role, joined by a RoleBinding, in a namespace |
| **What's the default?** | Refused. RBAC only ever adds |
| **Why was I refused?** | The error names all of it. Check identity and namespace first |
| **Can I do this?** | `kubectl auth can-i <verb> <resource> -n <namespace>` |
| **Who is my Pod?** | Its service account: `default`, unless you name another |
| **What does RBAC not cover?** | `system:masters`, which is allowed everything. Keep it for emergencies |
| **What should I grant?** | The verb and resource in the request, to an identity used for nothing else |

## What's Next?

RBAC decides whether you may create a Pod. It has no opinion on what's in it: a Pod that runs as root with every privilege gets through as easily as a hardened one.

**Next:** [Meeting Pod Security Standards](/k8s/essentials/pod_security_standards/): the check that looks inside.

## Further Reading

### Official Documentation

- [Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) - The full reference, with the built-in roles
- [RBAC Good Practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) - More on the permissions that escalate
- [Configure Service Accounts for Pods](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) - Tokens, and opting out of them

### Related Articles

- [Handling Secrets Safely](/k8s/essentials/handling_secrets/) - What's at stake when too many people can read them
- [Namespaces](/k8s/essentials/namespaces/) - The boundary that Roles work within
- [Authentication vs Authorization](/cs/efficiency/web/authentication_vs_authorization/) - The two questions, and why RBAC only answers the second
