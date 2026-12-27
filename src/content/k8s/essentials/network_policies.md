---
title: "Kubernetes NetworkPolicy: Default-Deny, Then Allow"
heading: "Limiting Who Your Pods Can Reach"
description: "Every Pod can reach every other Pod until you say otherwise. Write a default-deny NetworkPolicy, allow DNS and each real connection, and prove it works."
date: "2026-12-26 22:00"
reviewed: "2026-12-26"
level: Essentials
---

A new Kubernetes cluster has a flat network. A Pod in one team's namespace can open a connection to a database in another's, and to most of the internet, without anyone having allowed it. Nothing in the YAML mentions this, because nothing had to be written to get it.

It rarely matters until something is broken into. Then it decides whether the intruder has one container or a view of everything: which databases answer, which internal tools have no login, and where to send what they find.

A **NetworkPolicy** is how you change the default. This article does it in the order that works in practice: refuse everything in the namespace, then list the connections the app really makes, one at a time. Each one you list is a sentence with the same three parts: *this Pod* may talk to *that Pod* on *this port*.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **The default**, and why one policy changes it for a whole namespace
- **Why DNS is the first thing to allow**
- **Both ends**: why a connection can need two policies
- **The one-character mistake** that opens a policy to a whole namespace
- **How to test it**, and why an app that still works proves nothing
:::

<figure>
<img src="/images/k8s/network_policies/before_after.svg" alt="The same three Pods twice. On the left, no policies: web, api and db can all reach each other, another team's Pod can reach db, and every Pod can reach the internet. On the right, a default-deny with allows: the ingress controller reaches web, web reaches api, api reaches db, and nothing else connects. The other team's Pod is refused, and so is the internet." loading="lazy">
<figcaption>The app works the same in both. What changes is what an intruder in <code>web</code> can reach.</figcaption>
</figure>

## Before You Start: Does Your Cluster Enforce It?

Kubernetes stores NetworkPolicies, but it doesn't act on them. The network plugin does that, and not every plugin does. Calico, Cilium, Antrea and kube-router enforce them. Flannel on its own doesn't, and some managed clusters leave enforcement off until you turn it on.

If nothing enforces them, `kubectl apply` still succeeds and the policy still shows up in `kubectl get networkpolicy`. It just has no effect. So ask whoever runs the cluster, and plan on running the test [further down](#prove-it-with-a-new-connection), which settles it either way.

## Refuse Everything

The first policy names every Pod in the namespace and allows nothing:

```yaml title="default-deny.yaml"
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: payments  # (1)!
spec:
  podSelector: {}  # (2)!
  policyTypes:  # (3)!
    - Ingress
    - Egress
```

1. A policy covers its own namespace and no other. Every namespace needs one.
2. An empty selector matches every Pod here, including those that don't exist yet.
3. Both directions, and no rules for either. The missing `ingress` and `egress` lists are what make it a deny.

The fields are defined by the [`NetworkPolicySpec`](https://github.com/kubernetes/api/blob/v0.36.2/networking/v1/types.go#L61) type in the Kubernetes API.

There's no "deny" keyword here, which looks odd at first. The rule behind it is that **a Pod is open in a direction until some policy selects it for that direction**. From then on, only what a policy lists is allowed. This policy selects every Pod, in both directions, and lists nothing.

Policies only ever add. There's no order and no priority, and no policy can take away what another allows. With this one in place, everything is already closed, so each policy you add can only open something. That makes them easy to review one by one.

**Ingress** here means traffic arriving at a Pod. It has nothing to do with the [Ingress](/k8s/essentials/ingress/) object that routes web traffic. **Egress** is traffic leaving one. Teams often deny ingress and stop there, but egress is the half that keeps an intruder from downloading tools and sending data out.

## Allow DNS First

With egress refused, the first thing to fail is every name lookup, so the app can't find anything it's allowed to reach. The errors talk about unknown hosts, not about policy, and that sends people looking in the wrong place.

```yaml title="allow-dns.yaml"
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: payments
spec:
  podSelector: {}
  policyTypes:
    - Egress
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system  # (1)!
          podSelector:
            matchLabels:
              k8s-app: kube-dns  # (2)!
      ports:  # (3)!
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

1. Kubernetes puts this label on every namespace, with the namespace's name as its value. It can't be changed, which makes it the right way to name one.
2. The usual label on the cluster's DNS Pods, whichever DNS server they run. Check yours with `kubectl -n kube-system get pods --show-labels`.
3. DNS uses UDP, and switches to TCP for long answers. Leave TCP out and a few lookups fail, some of the time.

Some clusters also run a DNS cache on every node. Its address isn't a Pod's, so this rule doesn't match it and your platform team will have a version that does.

## Allow Each Real Connection

Now the app itself. It has three parts: `web` serves pages, `api` does the work, and `db` holds the data. Traffic arrives through the cluster's ingress controller. That's three connections, and here is the one between `web` and `api`:

```yaml title="web-to-api.yaml"
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-to-api-egress
  namespace: payments
spec:
  podSelector:
    matchLabels:
      app: web  # (1)!
  policyTypes:
    - Egress
  egress:
    - to:
        - podSelector:
            matchLabels:
              app: api
      ports:
        - protocol: TCP
          port: 8080  # (2)!
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-to-api-ingress
  namespace: payments
spec:
  podSelector:
    matchLabels:
      app: api  # (3)!
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: web
      ports:
        - protocol: TCP
          port: 8080
```

1. The sender's side: `web` may leave for `api`.
2. The port the container listens on. If a Service offers port 80 and sends it to 8080, the number to write is 8080.
3. The receiver's side: `api` accepts `web`.

It takes two policies because each end is checked separately. The sender has to be allowed to send, and the receiver has to be allowed to receive. When both ends are denied by default, one half alone does nothing.

<figure>
<img src="/images/k8s/network_policies/both_ends.svg" alt="Three attempts at the connection from web to api. With only the egress policy on web, the traffic leaves web and is refused at api. With only the ingress policy on api, the traffic is refused as it leaves web. With both, it arrives." loading="lazy">
<figcaption>Two checks, one at each end. Replies need no rule: they're allowed along with the connection they belong to.</figcaption>
</figure>

`api` to `db` is the same pair with different labels and port 5432. The way in from outside is an ingress policy on `web` that names the ingress controller's namespace:

```yaml title="allow-ingress-controller.yaml"
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-ingress-controller
  namespace: payments
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes:
    - Ingress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: traefik  # (1)!
      ports:
        - protocol: TCP
          port: 8080
```

1. Use the namespace your ingress controller runs in.

If that namespace is locked down too, it needs the matching egress policy on its side.

This policy is worth more than it looks. Once every namespace denies by default, policies like this one are the complete list of what the outside world can reach through that controller, and each has an author and a review.

### When the Other End Isn't a Pod

Labels only match Pods. For a database outside the cluster, or a payment provider's servers, name the addresses with an `ipBlock`:

```yaml title="An address range outside the cluster"
egress:
  - to:
      - ipBlock:
          cidr: 203.0.113.0/24
    ports:
      - protocol: TCP
        port: 443
```

NetworkPolicy works with addresses and ports, and can't be given a hostname. For services whose addresses change, some plugins add a policy type of their own that takes names, and many teams send outbound traffic through a proxy that keeps the list.

The Kubernetes API often needs this treatment as well. On many clusters the API server isn't a Pod, so no label matches it, and an app that calls the API needs an `ipBlock` for its address. Most apps never call it and need nothing.

## The Dash That Changes the Meaning

The easiest mistake to make in a NetworkPolicy is a single character. These two rules differ by one dash:

```yaml title="Two conditions, both required"
ingress:
  - from:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: reporting
        podSelector:
          matchLabels:
            app: exporter
```

```yaml title="Two separate sources, either will do"
ingress:
  - from:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: reporting
      - podSelector:
          matchLabels:
            app: exporter
```

<figure>
<img src="/images/k8s/network_policies/one_dash.svg" alt="Two versions of a rule and who each lets in. Without the second dash, only the exporter Pod in the reporting namespace is allowed. With it, every Pod in reporting is allowed, and so is any Pod labelled exporter in this namespace." loading="lazy">
<figcaption>Both are valid, both let the exporter in, and only one of them is what was meant.</figcaption>
</figure>

The first allows Pods labelled `exporter` in the `reporting` namespace. The second allows **every** Pod in `reporting`, and also any Pod labelled `exporter` in your own namespace. The exporter works in both cases, so testing that it works won't find the mistake. `kubectl describe` shows how Kubernetes read it:

```bash title="How was it understood? (read-only)"
kubectl -n payments describe networkpolicy allow-exporter
# From:
#   NamespaceSelector: kubernetes.io/metadata.name=reporting
#   PodSelector: app=exporter
```

Two selectors listed together under one `From:` are both required. If each has a `From:` of its own, they're alternatives.

## Prove It With a New Connection

An app that keeps working after you apply a policy proves nothing yet. Policies are about opening connections. What happens to one that's already open is up to the network plugin, and it may be left alone.

<figure>
<img src="/images/k8s/network_policies/old_connection.svg" alt="A timeline. On Monday, api opens a connection to db. On Tuesday a policy that forgets this connection is applied, and the app still works because the connection was already open. On Thursday a node is drained, api restarts and needs a new connection, which is refused. The outage appears two days after its cause." loading="lazy">
<figcaption>The policy was wrong on Tuesday. Nobody finds out until something restarts.</figcaption>
</figure>

A database pool can hold its connections for days, so a missing rule shows up at the next restart, with nothing pointing back to the change. Make the new connection yourself, from inside the Pod that needs it:

```bash title="Open a fresh connection from a web Pod"
kubectl -n payments debug -it web-7d4b9 --profile=restricted \
  --image=busybox:1.37 -- nc -zv -w 3 api 8080  # (1)!
# api (10.96.14.7:8080) open
```

1. This adds a temporary container to the running Pod. It shares the Pod's network, so the same policies apply to it. The command needs permission to debug Pods, and the container stays listed in the Pod until the Pod is replaced.

Then try something that must be refused, which is the half people skip:

```bash title="And one that has to fail"
kubectl -n payments debug -it web-7d4b9 --profile=restricted \
  --image=busybox:1.37 -- nc -zv -w 3 db 5432
# nc: db (10.96.22.40:5432): Connection timed out
```

A timeout is the usual sign of a policy at work, because most plugins drop the traffic without answering. If this connection opens, the policy isn't being enforced, or something allows more than you meant.

Finally, restart the workloads while you're still watching, with a normal rollout. That replaces every old connection with a new one, and turns a surprise on Thursday into a finding on Tuesday.

## Turning It On in a Namespace That's Already Busy

In a new namespace, commit the default-deny along with the Namespace itself, so nothing ever runs without it. In one that's already in use, the order matters:

1. **List the connections.** Use the app's configuration, its Services and the people who run it. Some plugins can show the live traffic, which finds the ones nobody remembers.
2. **Write all the allows,** in Git, next to the app's manifests.
3. **Apply them with the deny, together, somewhere that isn't production.** An allow on its own isn't harmless: the first policy that selects a Pod closes everything it doesn't list, in that direction.
4. **Restart and test** as above, including what must fail.
5. **Then do the same in production,** at a time when someone is watching.

:::warning[Don't fix an outage by deleting the deny]
Removing `default-deny` brings the app back and opens the whole namespace again, usually for good. Add the missing allow instead. If you can't find it in time, roll back the change that broke things, and keep the rest.
:::

## What It Doesn't Cover

A NetworkPolicy has edges, and it's better to know them than to find them:

- **Pods on the node's own network** (`hostNetwork: true`) are ignored by most plugins. Few apps need that setting, and [Pod Security Standards](/k8s/essentials/pod_security_standards/) can refuse it.
- **The node a Pod runs on** can always reach it. Health probes depend on that.
- **What's said over an allowed connection.** If `api` may reach `db`, an intruder in `api` may too. What limits them there is the database login they find, which is why [narrow credentials](/k8s/essentials/handling_secrets/) matter.

## Why This Matters for Platform Work

On a shared cluster, a flat network means every team depends on every other team's patching. A forgotten test app in one namespace is a way into the rest. A default-deny in each namespace cuts that link, and it costs one short file.

The teams that keep it are the ones where it arrives by default. Whatever creates a namespace creates the deny and the DNS rule with it, and a check in the pipeline refuses a namespace without them. App teams then ask for an allow in a reviewed change, and nobody edits the deny.

To see where a cluster stands today, list the namespaces that have one:

```bash title="Which namespaces deny by default? (read-only)"
kubectl get networkpolicy -A -o json | jq -r '.items[]
  | select(.spec.podSelector == {})
  | select((.spec.ingress // []) == [] and (.spec.egress // []) == [])
  | "\(.metadata.namespace)  \(.spec.policyTypes | join(","))"'
# payments  Ingress,Egress
```

Compare it with `kubectl get namespaces`. Any namespace that's missing is open, and one that shows only `Ingress` is half done.

## Practice Exercises

::::question[Exercise 1: Nothing resolves]{collapsed}
You apply a default-deny and a correct pair of policies for `web` to `api`. Now `web` logs `could not resolve host: api`. What's missing, and why isn't the error about a refused connection?

:::tip[Solution]{collapsed}
The DNS rule. `web` may reach `api`, but it has to look up the name first, and that lookup is egress to the DNS Pods in `kube-system`, which nothing allows.

The connection to `api` was never attempted, so it couldn't be refused. Add `allow-dns` for every Pod in the namespace, on both UDP and TCP port 53.
:::

::::

::::question[Exercise 2: Who can get in?]{collapsed}
This policy protects `db`. The author wanted to let in the backup job from the `ops` namespace. Who can connect?

```yaml
ingress:
  - from:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: ops
      - podSelector:
          matchLabels:
            app: backup
```

:::tip[Solution]{collapsed}
Every Pod in `ops`, and every Pod labelled `app: backup` in the database's own namespace. There are two entries in the list, and either one is enough.

There's no `ports` list either, so they can connect on any port. Remove the second dash so both conditions apply to one entry, and add port 5432:

```yaml
ingress:
  - from:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: ops
        podSelector:
          matchLabels:
            app: backup
    ports:
      - protocol: TCP
        port: 5432
```
:::

::::

::::question[Exercise 3: Fine until Thursday]{collapsed}
On Tuesday a team added a default-deny and its allows, and checked that the site still loaded. On Thursday a node was drained, and the API couldn't reach its database. Nobody had changed anything since. What happened, and how would you have caught it on Tuesday?

:::tip[Solution]{collapsed}
The rule for `api` to `db` was missing, or covered only one end. The API already had open connections to the database, and the plugin left them alone. The drain replaced the Pod, the new one had to connect again, and that was refused.

On Tuesday, a fresh connection from an `api` Pod to `db` on 5432 would have timed out. Restarting the workloads right after the change would have shown it too.
:::

::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **What's the default?** | Every Pod can reach every other, and be reached |
| **How do I change it?** | One policy per namespace: empty `podSelector`, both directions, no rules |
| **What do I allow first?** | DNS, on UDP and TCP port 53 |
| **What does one connection need?** | Egress from the sender and ingress at the receiver |
| **How do I name another namespace?** | The `kubernetes.io/metadata.name` label |
| **How do I test it?** | A new connection that should work, and one that should be refused |

## What's Next?

A container with little power, credentials that are worth little, an identity that can do one job, a namespace that checks each Pod, and now a network where a foothold leads nowhere. Each of the five took a few lines of YAML, and each leaves an intruder less to work with.

**Next:** [Diagnosing Pod Failure States](/k8s/essentials/pod_failure_states/): the other reasons a Pod doesn't run, and how to tell them apart.

## Further Reading

### Official Documentation

- [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) - The full rules, and what they can't do
- [Declare Network Policy](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/) - A short walkthrough to try on a scratch cluster
- [Debug Running Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/) - Temporary containers, used here for testing

### Deep Dives

- [Kubernetes Network Policy Recipes](https://github.com/ahmetb/kubernetes-network-policy-recipes) - Common cases, each with a test

### Related Articles

- [Namespaces](/k8s/essentials/namespaces/) - The boundary each policy belongs to
- [Labels and Selectors](/k8s/essentials/labels_selectors/) - How a policy finds its Pods
- [Services](/k8s/essentials/services/) - What a name like `api` resolves to
