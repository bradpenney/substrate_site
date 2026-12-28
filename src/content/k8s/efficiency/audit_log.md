---
title: "Kubernetes Audit Logs: Find Out Who Did What"
heading: "Who Did That? Reading the Audit Log"
description: "The audit log records who asked the Kubernetes API for what, and whether it was allowed. Write a policy that keeps Secrets out of it, and query it with jq."
date: "2026-12-28 07:34"
reviewed: "2026-12-28"
level: Efficiency
---

A ConfigMap that production depends on is gone. Nobody remembers deleting it, and `kubectl get events` has nothing to say. The cluster can tell you who removed it, when, and from which address, but only if it was keeping an **audit log** at the time.

Every change to a cluster goes through the API server, and the audit log is the API server's record of those requests. A cluster you run yourself doesn't keep one until you ask it to. This article turns it on, decides what it should record, and then uses it to answer the questions that come up after something has gone wrong. It assumes you know [how access is granted](/k8s/essentials/understanding_access/).

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Read an audit event: who asked, for what, and what the answer was
- Write a policy that records enough to investigate, without recording your Secrets
- Find who deleted an object, who read a Secret, and who was granted more access
- Say what the audit log can't show you
:::

<figure>
<img src="/images/k8s/audit_log/one_request.svg" alt="A person, a program in a Pod and a controller each send requests to the API server. The API server answers each one and writes one line to the audit log for it, saying who asked, what for, from where, and whether it was allowed. The log is then shipped to storage outside the cluster." loading="lazy">
<figcaption>Every request passes through one place, so one log can cover them all.</figcaption>
</figure>

## One Event

The log is a file of JavaScript Object Notation (JSON), with one event on each line. This is what the API server wrote when a user named `alice` tried to read a Secret she has no access to, with a few fields left out:

```json title="One audit event (shortened)"
{
  "level": "Metadata",
  "stage": "ResponseComplete",
  "verb": "get",
  "user": { "username": "alice", "groups": ["payments-team", "system:authenticated"] },
  "sourceIPs": ["10.20.4.17"],
  "userAgent": "kubectl/v1.37.1 (linux/amd64) kubernetes/f78e722",
  "objectRef": { "resource": "secrets", "namespace": "payments", "name": "db-credentials" },
  "responseStatus": { "status": "Failure", "reason": "Forbidden", "code": 403 },
  "stageTimestamp": "2026-12-28T01:51:23.127447Z",
  "annotations": { "authorization.k8s.io/decision": "forbid" }
}
```

Most investigations need four of those fields: `user`, `verb`, `objectRef` and `responseStatus.code`. A refused request is recorded as well as a successful one, so the log shows what somebody tried to do.

The `annotations` are worth a look too. When a request is allowed, `authorization.k8s.io/reason` names the exact binding that allowed it:

```text title="Why was this allowed?"
RBAC: allowed by ClusterRoleBinding "temp-fix" of ClusterRole "cluster-admin" to ServiceAccount "web/payments"
```

## Decide What to Record

A **policy** file tells the API server how much to keep about each request. There are four levels:

| Level | Records |
| :--- | :--- |
| `None` | Nothing |
| `Metadata` | Who, what, when, from where, and the answer |
| `Request` | The same, and the object that was sent |
| `RequestResponse` | The same, and the object that came back |

It's tempting to record everything at the highest level. Don't: the body of a request to create a Secret *is* the Secret. Here is part of an event from a policy that used `Request` for everything:

```json title="A password, in the log"
{ "stage": "ResponseComplete", "data": { "password": "Y29ycmVjdC1ob3JzZS1iYXR0ZXJ5" } }
```

That's base64, which [hides nothing](/k8s/essentials/config_and_secrets/). Everyone who can read the logs could now read the password. This policy keeps Secrets at `Metadata`, and saves full bodies for the changes where you'll want them:

```yaml title="audit-policy.yaml"
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages: ["RequestReceived"]  # (1)!
rules:
  - level: None  # (2)!
    verbs: ["get", "list", "watch", "update", "patch"]
    resources:
      - group: coordination.k8s.io
        resources: ["leases"]
  - level: Metadata  # (3)!
    resources:
      - group: ""
        resources: ["secrets", "configmaps", "serviceaccounts/token"]
  - level: RequestResponse  # (4)!
    verbs: ["create", "update", "patch", "delete"]
    resources:
      - group: rbac.authorization.k8s.io
  - level: Metadata  # (5)!
```

1. Each request can be logged when it arrives and again when it's answered. The second has everything the first has, so skip the first.
2. Controllers renew their leases every few seconds, all day. These lines would bury the others.
3. Who touched a credential, and never what was in it. ConfigMaps are here because people put passwords in them by mistake, and `serviceaccounts/token` because its response is a working token.
4. Changes to who may do what. Here you want the whole object, to see exactly what was granted.
5. Everything else. Without this last rule, a request that matches nothing above isn't logged at all.

**The first rule that matches wins.** Put the exceptions at the top and the general rule at the bottom. If rule 5 came first, the other four would never be used.

:::warning[A new kind of object can hold credentials too]
A custom resource with a password in its spec isn't a Secret, so the third rule doesn't cover it. The last rule keeps it safe here because `Metadata` never records a body. If you raise that rule to `Request`, first list every resource in the cluster that might carry a credential.
:::

## Turn It On

How you do this depends on who runs the control plane.

**You run it.** Give the API server the policy and somewhere to write. These flags belong in the same configuration, kept in Git, that sets its other flags:

```text title="Flags for kube-apiserver"
--audit-policy-file=/etc/kubernetes/audit-policy.yaml
--audit-log-path=/var/log/kubernetes/audit.log
--audit-log-maxage=7
--audit-log-maxbackup=10
--audit-log-maxsize=100
```

The last three delete old logs, by age in days, by number of files, and by size in megabytes, so that the log can't fill the disk. The policy is read when the API server starts, so a change to it needs a restart. If the API server runs as a Pod, both paths must also be mounted into it. Do this on every control plane machine: each one logs only the requests it answered.

**A cloud provider runs it.** You choose from what the provider offers, and the defaults differ:

- **Amazon EKS** sends nothing until you turn on the `audit` log type, which then goes to CloudWatch.
- **Google GKE** always records changes. Reads, including reads of Secrets, are in the Data Access logs, which are off until you enable them.
- **Azure AKS** needs a diagnostic setting that collects the `kube-audit` category.

### Get It Off the Machine

A log that stays on the control plane can be deleted by anyone who takes over the control plane, and that's the day you'd need it. Send it somewhere else as it's written, to storage that the cluster can add to and can't erase. Whatever already collects your [application logs](/linux/day_one/reading_logs/) can usually read this file too. Restrict who can read it: even without Secret values, it's a map of everything in the cluster and who uses it.

## Ask It Questions

These use [`jq`](/tools/essentials/jq_parsing_json/) on the file itself. In a log system the query language changes, but the fields are the same.

**Who deleted it?**

```bash title="Every ConfigMap deletion (read-only)"
jq -r 'select(.verb == "delete" and .objectRef.resource == "configmaps")
  | [.stageTimestamp, .user.username, .sourceIPs[0], .objectRef.name, .responseStatus.code]
  | @tsv' audit.log
# 2026-12-28T01:53:59.251621Z  alice  10.20.4.17  settings  200
```

**Who has been reading Secrets?**

```bash title="Reads of Secrets, counted (read-only)"
jq -r 'select(.objectRef.resource == "secrets" and (.verb == "get" or .verb == "list"))
  | [.user.username, .verb, (.objectRef.namespace // "(all)"), .responseStatus.code]
  | @tsv' audit.log | sort | uniq -c
#  1 alice                              get   payments  403
#  1 alice                              list  payments  403
#  1 system:anonymous                   list  (all)     403
#  1 system:serviceaccount:payments:web list  (all)     200
```

Look at the last line. A web application's service account listed every Secret in the cluster, and was allowed to. `list` returns the values, not just the names, so treat all of them as exposed.

**Who gave it that access?**

```bash title="New bindings, and what they granted (read-only)"
jq -c 'select(.objectRef.resource == "clusterrolebindings" and .verb == "create")
  | {when: .stageTimestamp, by: .user.username,
     role: .requestObject.roleRef.name, to: .requestObject.subjects}' audit.log
# {"when":"...","by":"admin","role":"cluster-admin",
#  "to":[{"kind":"ServiceAccount","name":"web","namespace":"payments"}]}
```

Someone fixed a permission problem by making the application a cluster administrator. The role and the subject are in the log because the policy keeps full bodies for this group.

<figure>
<img src="/images/k8s/audit_log/follow_back.svg" alt="Three audit events read backwards. The latest: the service account payments/web listed every Secret and got 200. Its reason field names a binding called temp-fix. The earlier event: a user named admin created temp-fix, which granted cluster-admin to payments/web." loading="lazy">
<figcaption>Start from what happened. The reason field names the binding, and the binding has an author.</figcaption>
</figure>

## Worth an Alert

Most of the log is only read after an incident. A few events are rare enough, and serious enough, to tell someone about at once:

- **A new ClusterRoleBinding to `cluster-admin`.** It should come from your [GitOps](/gitops/day_one/what_is_gitops/) controller. Anyone else is a surprise.
- **An allowed request from `system:anonymous`**, other than for health checks. Nobody logged in, and it worked.
- **A service account listing Secrets across all namespaces**, unless it's one you know does that, such as External Secrets Operator.
- **A run of 403s from one service account.** Applications ask for the same few things every day. One that starts asking for everything may have somebody else at the keyboard.
- **`exec` into a production Pod.** Match on `objectRef.subresource` being `exec`.

## What It Can't Show You

**What happened inside a container.** The log shows that somebody ran `kubectl exec`, and the command they started it with. What they typed after that never went through the API as separate requests. For that you need a tool that watches the Node itself.

**Who was behind a shared credential.** If five people use one administrator kubeconfig, all five are `admin`. The log is only as good as the [identities you hand out](/k8s/day_one/kubectl/access/).

**Who really asked, when a controller did the work.** A person creates a Deployment, and a controller creates the Pods. The Pods' events name the controller. Follow the owner back to the Deployment, and look for who changed that. With GitOps the answer is one step further on: the log names Flux, and the commit names the person.

## Practice Exercises

::::question[Exercise 1: The Empty Answer]{collapsed}
You search for who deleted a Deployment last month. The log starts nine days ago. What went wrong, and what two changes would prevent it?

:::tip[Solution]{collapsed}
The log was rotated away: `--audit-log-maxage`, `--audit-log-maxbackup` or `--audit-log-maxsize` removed the older files, as they're meant to.

Send the log off the machine as it's written, and set how long to keep it there. Decide that from how long an intruder could go unnoticed, which is usually months and not days.
:::
::::

::::question[Exercise 2: Order Matters]{collapsed}
A colleague adds a rule at the bottom of the policy: `level: None` for user `monitoring`. The log still fills with that user's requests. Why?

:::tip[Solution]{collapsed}
The rule above it, `level: Metadata` with no conditions, matches every request, and the first match wins. Move the new rule above it.

Then ask whether to have it at all. A user whose requests are never logged is a good one to steal. Limiting the rule to `get`, `list` and `watch` on the resources it reads all day keeps the noise down and still records anything unusual.
:::
::::

::::question[Exercise 3: Was the Secret Read?]{collapsed}
A service account's token leaked on Friday and was replaced on Monday. How do you find out what was done with it?

:::tip[Solution]{collapsed}
Select every event where `.user.username` is `system:serviceaccount:<namespace>:<name>` between those dates, and look at two things:

1. **Addresses.** `sourceIPs` that aren't your Nodes mean the token was used from somewhere else.
2. **Requests it doesn't normally make.** Compare with the week before.

Any Secret it read successfully needs [rotating](/k8s/essentials/handling_secrets/) too.
:::
::::

## Quick Recap

| Question | Where to look |
| :--- | :--- |
| **Who?** | `user.username`, and `impersonatedUser` if someone acted as another user |
| **Did what, to what?** | `verb` and `objectRef` |
| **Was it allowed?** | `responseStatus.code`, and the `authorization.k8s.io/reason` annotation |
| **What did it grant?** | `requestObject`, if the policy records bodies for that resource |
| **Which rule applies?** | The first one that matches |
| **What level for Secrets?** | `Metadata`, never higher |

## What's Next

**[Encrypting Secrets at Rest](/k8s/efficiency/secrets_at_rest/)**: the audit log shows who read a Secret through the API. A copy of the cluster's database gives them all up without a single request.

## Further Reading

### Official Documentation

- [Auditing](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/): the policy, the stages and the log settings
- [Audit API reference](https://kubernetes.io/docs/reference/config-api/apiserver-audit.v1/): every field in an event and in a policy
- [Amazon EKS control plane logs](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html)
- [GKE audit logging](https://cloud.google.com/kubernetes-engine/docs/how-to/audit-logging)
- [AKS monitoring reference](https://learn.microsoft.com/en-us/azure/aks/monitor-aks-reference)

### Related Articles

- [Understanding Your Access](/k8s/essentials/understanding_access/): the roles and bindings behind each decision
- [Handling Secrets Safely](/k8s/essentials/handling_secrets/): what to do when the log says one was read
