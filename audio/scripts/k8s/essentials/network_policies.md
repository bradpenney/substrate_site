---
title: "Limiting Who Your Pods Can Reach"
---

Substrate. Kubernetes, Security Essentials. Limiting Who Your Pods Can Reach.

[pause 1]

A new Kubernetes cluster has a flat network. A Pod in one team's namespace can open a connection to a database in another's, and to most of the internet, without anyone having allowed it. Nothing in the YAML mentions this, because nothing had to be written to get it.

It rarely matters until something is broken into. Then it decides whether the intruder has one container or a view of everything: which databases answer, which internal tools have no login, and where to send what they find.

A NetworkPolicy is how you change the default. This article does it in the order that works in practice: refuse everything in the namespace, then list the connections the app really makes, one at a time. Each one you list is a sentence with the same three parts: this Pod may talk to that Pod on this port.

What You'll Learn.

By the end of this article, you'll understand:

The default, and why one policy changes it for a whole namespace. Why DNS is the first thing to allow. Both ends: why a connection can need two policies. The one-character mistake that opens a policy to a whole namespace. How to test it, and why an app that still works proves nothing.

In the figure: The same three Pods twice. On the left, no policies: web, api and db can all reach each other, another team's Pod can reach db, and every Pod can reach the internet. On the right, a default-deny with allows: the ingress controller reaches web, web reaches api, api reaches db, and nothing else connects. The other team's Pod is refused, and so is the internet.

## Before You Start: Does Your Cluster Enforce It?

Kubernetes stores NetworkPolicies, but it doesn't act on them. The network plugin does that, and not every plugin does. Calico, Cilium, Antrea and kube-router enforce them. Flannel on its own doesn't, and some managed clusters leave enforcement off until you turn it on.

If nothing enforces them, kubectl apply still succeeds and the policy still shows up in kubectl get networkpolicy. It just has no effect. So ask whoever runs the cluster, and plan on running the test further down, which settles it either way.

## Refuse Everything.

The first policy names every Pod in the namespace and allows nothing:

Note one. A policy covers its own namespace and no other. Every namespace needs one.

Note two. An empty selector matches every Pod here, including those that don't exist yet.

Note three. Both directions, and no rules for either. The missing ingress and egress lists are what make it a deny.

The fields are defined by the Network Policy Spec type in the Kubernetes API.

There's no deny keyword here, which looks odd at first. The rule behind it is that a Pod is open in a direction until some policy selects it for that direction. From then on, only what a policy lists is allowed. This policy selects every Pod, in both directions, and lists nothing.

Policies only ever add. There's no order and no priority, and no policy can take away what another allows. With this one in place, everything is already closed, so each policy you add can only open something. That makes them easy to review one by one.

Ingress here means traffic arriving at a Pod. It has nothing to do with the Ingress object that routes web traffic. Egress is traffic leaving one. Teams often deny ingress and stop there, but egress is the half that keeps an intruder from downloading tools and sending data out.

## Allow DNS First.

With egress refused, the first thing to fail is every name lookup, so the app can't find anything it's allowed to reach. The errors talk about unknown hosts, not about policy, and that sends people looking in the wrong place.

Note one. Kubernetes puts this label on every namespace, with the namespace's name as its value. It can't be changed, which makes it the right way to name one.

Note two. The usual label on the cluster's DNS Pods, whichever DNS server they run. Check yours with kubectl dash N kube-system get pods dash dash show labels.

Note three. DNS uses UDP, and switches to TCP for long answers. Leave TCP out and a few lookups fail, some of the time.

Some clusters also run a DNS cache on every node. Its address isn't a Pod's, so this rule doesn't match it and your platform team will have a version that does.

## Allow Each Real Connection.

Now the app itself. It has three parts: web serves pages, api does the work, and db holds the data. Traffic arrives through the cluster's ingress controller. That's three connections, and here is the one between web and api:

Note one. The sender's side: web may leave for api.

Note two. The port the container listens on. If a Service offers port 80 and sends it to 8080, the number to write is 8080.

Note three. The receiver's side: api accepts web.

It takes two policies because each end is checked separately. The sender has to be allowed to send, and the receiver has to be allowed to receive. When both ends are denied by default, one half alone does nothing.

In the figure: Three attempts at the connection from web to api. With only the egress policy on web, the traffic leaves web and is refused at api. With only the ingress policy on api, the traffic is refused as it leaves web. With both, it arrives.

api to db is the same pair with different labels and port 5432. The way in from outside is an ingress policy on web that names the ingress controller's namespace:

Use the namespace your ingress controller runs in.

If that namespace is locked down too, it needs the matching egress policy on its side.

This policy is worth more than it looks. Once every namespace denies by default, policies like this one are the complete list of what the outside world can reach through that controller, and each has an author and a review.

## When the Other End Isn't a Pod.

Labels only match Pods. For a database outside the cluster, or a payment provider's servers, name the addresses with an ip Block:

The code is on the page.

NetworkPolicy works with addresses and ports, and can't be given a hostname. For services whose addresses change, some plugins add a policy type of their own that takes names, and many teams send outbound traffic through a proxy that keeps the list.

The Kubernetes API often needs this treatment as well. On many clusters the API server isn't a Pod, so no label matches it, and an app that calls the API needs an ip Block for its address. Most apps never call it and need nothing.

## The Dash That Changes the Meaning.

The easiest mistake to make in a NetworkPolicy is a single character. These two rules differ by one dash:

The code is on the page.

In the figure: Two versions of a rule and who each lets in. Without the second dash, only the exporter Pod in the reporting namespace is allowed. With it, every Pod in reporting is allowed, and so is any Pod labelled exporter in this namespace.

The first allows Pods labelled exporter in the reporting namespace. The second allows every Pod in reporting, and also any Pod labelled exporter in your own namespace. The exporter works in both cases, so testing that it works won't find the mistake. kubectl describe shows how Kubernetes read it:

The code is on the page.

Two selectors listed together under one From are both required. If each has a From of its own, they're alternatives.

## Prove It With a New Connection.

An app that keeps working after you apply a policy proves nothing yet. Policies are about opening connections. What happens to one that's already open is up to the network plugin, and it may be left alone.

In the figure: A timeline. On Monday, api opens a connection to db. On Tuesday a policy that forgets this connection is applied, and the app still works because the connection was already open. On Thursday a node is drained, api restarts and needs a new connection, which is refused. The outage appears two days after its cause.

A database pool can hold its connections for days, so a missing rule shows up at the next restart, with nothing pointing back to the change. Make the new connection yourself, from inside the Pod that needs it:

This adds a temporary container to the running Pod. It shares the Pod's network, so the same policies apply to it. The command needs permission to debug Pods, and the container stays listed in the Pod until the Pod is replaced.

Then try something that must be refused, which is the half people skip:

The code is on the page.

A timeout is the usual sign of a policy at work, because most plugins drop the traffic without answering. If this connection opens, the policy isn't being enforced, or something allows more than you meant.

Finally, restart the workloads while you're still watching, with a normal rollout. That replaces every old connection with a new one, and turns a surprise on Thursday into a finding on Tuesday.

## Turning It On in a Namespace That's Already Busy.

In a new namespace, commit the default-deny along with the Namespace itself, so nothing ever runs without it. In one that's already in use, the order matters:

List the connections. Use the app's configuration, its Services and the people who run it. Some plugins can show the live traffic, which finds the ones nobody remembers. Write all the allows, in Git, next to the app's manifests. Apply them with the deny, together, somewhere that isn't production. An allow on its own isn't harmless: the first policy that selects a Pod closes everything it doesn't list, in that direction.

Restart and test as above, including what must fail. Then do the same in production, at a time when someone is watching.

A warning: Don't fix an outage by deleting the deny.

Removing default-deny brings the app back and opens the whole namespace again, usually for good. Add the missing allow instead. If you can't find it in time, roll back the change that broke things, and keep the rest.

## What It Doesn't Cover.

A NetworkPolicy has edges, and it's better to know them than to find them:

Pods on the node's own network (host Network true) are ignored by most plugins. Few apps need that setting, and Pod Security Standards can refuse it. The node a Pod runs on can always reach it. Health probes depend on that. What's said over an allowed connection. If api may reach db, an intruder in api may too. What limits them there is the database login they find, which is why narrow credentials matter.

## Why This Matters for Platform Work.

On a shared cluster, a flat network means every team depends on every other team's patching. A forgotten test app in one namespace is a way into the rest. A default-deny in each namespace cuts that link, and it costs one short file.

The teams that keep it are the ones where it arrives by default. Whatever creates a namespace creates the deny and the DNS rule with it, and a check in the pipeline refuses a namespace without them. App teams then ask for an allow in a reviewed change, and nobody edits the deny.

To see where a cluster stands today, list the namespaces that have one:

The code is on the page.

Compare it with kubectl get namespaces. Any namespace that's missing is open, and one that shows only Ingress is half done.

## Quick Recap.

Here are six questions and, for each one, the answer.

What's the default?: Every Pod can reach every other, and be reached.

How do I change it?: One policy per namespace: empty pod Selector, both directions, no rules.

What do I allow first?: DNS, on UDP and TCP port 53.

What does one connection need?: Egress from the sender and ingress at the receiver.

How do I name another namespace?: The kubernetes dot io slash metadata dot name label.

How do I test it?: A new connection that should work, and one that should be refused.
