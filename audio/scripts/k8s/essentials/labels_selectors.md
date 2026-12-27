---
title: "Labels and Selectors: How Kubernetes Wires Itself Together"
---

Substrate. Kubernetes, Core Objects. Labels and Selectors: How Kubernetes Wires Itself Together.

[pause 1]

A Service doesn't hold a list of Pod names, and it doesn't know any Pod's IP address. It holds a query, every Pod with app backend, and sends traffic to whatever matches right now. That's how a Service keeps working while its Pods are replaced.

The mechanism is labels and selectors, and most of Kubernetes uses it. Services find their Pods this way, ReplicaSets decide which Pods they own this way, NetworkPolicies pick their targets this way, and kubectl get dash L filters its output this way. A lot of Kubernetes behavior is easier to predict once you think of selectors as queries.

What You'll Learn.

By the end of this article, you'll understand:

Labels and selectors: tags on objects, and queries over those tags. Why this design exists: loose coupling between controllers and the objects they act on. Equality-based and set-based selectors, where each is allowed, and the negative match that surprises people. The recommended app dot kubernetes dot io slash star labels, and why tools depend on them.

How a Service selector finds its Pods, and why its type limits what it can express.

In the figure: Three readers of the same labels. A Service with selector app equals backend sends traffic to the matching Pods. A Replica Set with selector app equals backend counts them toward its replicas. kubectl get pods dash L app equals backend filters what you see. All three find the same two Pods labeled app equals backend; no selector matches the Pod labeled app equals frontend.

## Labels Are the Loose-Coupling Primitive.

A label is a key or value pair in an object's metadata. A selector is a query that returns the objects whose labels match.

The design decision behind this: a Service, a ReplicaSet or a NetworkPolicy doesn't store Pod abc123, Pod def456. It stores a selector, and the set of matching Pods is worked out again whenever Pods change. That indirection is what makes replacement painless: when a Pod is replaced, the new one carries the same labels, so every Service and policy that matched the old Pod matches the new one. Nothing has to be rewired, because nothing was wired by name.

It's the same idea as a database query compared with a hardcoded list of row IDs: the query keeps working as rows come and go.

Keys and values have rules: a value is at most 63 characters of letters, digits, dash, underscore and dot, and a key may start with a DNS-style prefix and a slash, such as example dot com slash team. Prefixes under kubernetes dot io and k8s dot io are reserved for Kubernetes, which defines a few for everyone to use, such as the app dot kubernetes dot io labels described below.

A tip: Labels versus annotations.

Both are key or value metadata, but labels are for selecting and annotations are for storing. Anything you'll query on is a label. Descriptive data that no selector uses (a build URL, a Git commit, a checksum) is an annotation, which has no 63-character limit and can hold free-form text.

## Adding Labels.

Labels go in the manifest, next to the object's name, so they're part of the desired state that gets applied and reviewed like everything else. In a Deployment, the labels that matter are the ones in the Pod template, since those are stamped onto every Pod it creates; this standalone Pod keeps the example short.

Services, controllers and policies find this Pod through these labels, so changing one changes what selects it.

## Querying with Selectors.

Kubernetes has two selector grammars, and they aren't interchangeable everywhere: kubectl accepts both, but some API objects, a Service's spec dot selector among them, only understand the simpler one.

## Equality-based.

Equality selectors compare a key with one value:

Safe (Read-Only):

Exact match.

Not equal, which includes Pods that have no app label at all.

A comma means AND: both must match.

Also print each Pod's labels.

## Set-based.

Set-based selectors test a key against a set of values, or test whether the key exists at all:

Safe (Read-Only):

The value is one of these.

The value isn't prod, or the Pod has no environment label. To exclude unlabeled Pods too, add environment in front: environmentenvironment notin prod.

Kubectl get pods dash L tier. The label exists, with any value.

Kubectl get pods dash L tier. The label is absent.

The negative matches (not equal and notin) catching unlabeled objects is the one to remember. A cleanup script that deletes environment notin prod also deletes every Pod someone forgot to label.

The four set-based forms correspond to In, Not In, Exists and Does Not Exist, the allowed values of Operator in Label Selector, pkg or apis or meta or v1/types.go in the apimachinery repository (not api, since a selector is shared plumbing rather than a resource of its own). This is the structured selector that ReplicaSets, Deployments, Jobs and most controllers use in their spec dot selector.

## The Recommended Labels.

Kubernetes documents a set of shared labels under the app dot kubernetes dot io prefix. They aren't required, but dashboards, cost reports, observability tools and many charts and operators read them, so using them means those tools group your objects correctly without extra configuration:

Note one. The name of the application.

Note two. The component's role within the larger application.

Note three. The larger application this belongs to, so tools can group everything in one system.

Your own organizational labels (environment, team, tier) need to be short, consistent and agreed across teams: a cost report or a cluster-wide query is only as good as the labeling.

Choose the labels a controller selects on carefully, because some can't be changed later. A Deployment's spec dot selector is immutable: changing it means deleting and recreating the Deployment. Labels used only for reporting can change freely; the ones in a selector should be the small, stable core, such as app dot kubernetes dot io slash name and app dot kubernetes dot io slash instance.

## A Selector Inside a Service.

The most common selector is a Service's spec dot selector: equality-based, an AND of exact matches:

Matches Pods that have both labels. A Pod with extra labels still matches; a Pod missing either one does not.

The limit is visible in the type: Service Spec dot Selector, core or v1/types.go is a plain map string string, not the structured Label Selector above. A Service can't express set-based matching, because the field has nowhere to put an operator. A ReplicaSet's or Deployment's spec dot selector is the full Label Selector, so it supports both forms.

When a Service's selector matches no Pods, its EndpointSlice is empty and traffic goes nowhere; Exercise 3 in Services works through finding the mismatch.

## Quick Recap.

Here are seven concepts and, for each one, what to know.

Label: Key or value metadata you select on; an annotation is metadata you don't.

Selector: A query over labels; how controllers and policies find their objects.

Equality-based: app equals web, app equals web; a comma means AND.

Set-based: in, notin, exists, doesn't exist; Services can't use it.

Negative matches: not equal and notin also match objects without the key.

Recommended labels: app dot kubernetes dot io slash star; tools group objects by them.

Selector labels: Few and stable: a Deployment's selector can't be changed.
