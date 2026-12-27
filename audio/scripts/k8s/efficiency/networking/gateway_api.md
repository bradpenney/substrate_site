---
title: "Gateway API with Traefik: The Standard Front Door"
---

Substrate. Kubernetes, Getting Traffic In. Gateway API with Traefik: The Standard Front Door.

[pause 1]

On a shared cluster, a dozen application teams typically want hostnames, paths and Transport Layer Security (TLS) behind one public address, the one that costs money or a scarce IP. If the edge configuration is a single shared object, every routing change from every team lands in the platform team's queue, because only the platform team can safely touch it.

That bottleneck comes from one resource having to describe infrastructure and application routing at once. Gateway API, the successor to Ingress and the current Kubernetes standard for L7 traffic, is designed around that fault line: it splits the front door into resources that match who owns what. The platform team defines the door once, and application teams attach their own routes to it, declaratively, in their own namespaces. This article builds that front door with Traefik.

What You'll Learn.

The three-resource model (GatewayClass, Gateway, HTTPRoute) and why the split maps to teams. How to wire it up with Traefik: the custom resource definitions (CRDs), the provider flag and the GatewayClass, as declarative manifests delivered by GitOps. Listeners and TLS: where certificates live, and who may attach routes to which listener.

Cross-namespace references: why a route can attach to another namespace's Gateway, but needs a Reference Grant to send traffic to another namespace's Service. What HTTPRoutes can express: hostname, path and header matching, traffic splits, redirects. How to debug attachment: the status conditions that say why a route isn't live.

In the figure: Three ownership bands. The platform team owns the cluster-scoped Gateway Class traefik, which says which implementation runs, and the Gateway web-gateway in the infra namespace, which holds the listeners, hostnames and TLS and allows routes only from namespaces labeled gateway-access: granted. App teams own HTTPRoutes in their own namespaces: shop in team-shop and api in team-api carry the label and attach to the Gateway by parent Ref, sending traffic to shop-svc and api-svc. A route in team-sandbox has no label, so it never attaches.

## Three Resources, Three Owners.

Gateway API's core design decision is that exposing an application at L7 involves three jobs, done by three roles, so it uses three resources instead of Ingress's one:

The page has a table here of three resources. For each one, it gives the scope, what it declares, and who owns it.

The connection between them is deliberate: an HTTPRoute names its Gateway in parent Refs, from the application team's own namespace, and the Gateway declares which namespaces may attach. That control is an allow-list: nothing from another namespace attaches by default, and there's no block the bad ones mode to get wrong. It's a zero-trust posture applied to routing. Routing changes stop flowing through the platform queue, and the platform's control moves to policy (who may attach, on which listener, for which hostnames) instead of every change.

That's also the blast-radius story, which is why the split holds up operationally: a Gateway change (a listener, a certificate) affects every app behind it and belongs with the team that owns that risk; an HTTPRoute change affects exactly one app and can safely live with the people who ship it.

Why not Ingress?

Ingress standardized only the basics (host and path to Service), so every real-world need (redirects, traffic splits, header rules) escaped into controller-specific annotations, unportable and untyped, in one flat resource with no ownership boundary. Gateway API absorbs those needs into the typed spec used below. Ingress is still everywhere in existing clusters, so reading it fluently matters, but new builds start here.

## Wiring It Up with Traefik.

Like everything else on the platform, Traefik rolls out through GitOps: a Kustomize directory of plain Kubernetes manifests, packaged as a versioned OCI artifact (an image in a container registry that carries manifests instead of an application) and reconciled into the cluster by Flux. Nobody applies it by hand. (The full pipeline of artifact, registry and reconciler is its own article; here's the directory it delivers.)

Note one. The Gateway API CRDs, versioned and released separately from Kubernetes, vendored from the Standard channel's version 1 point 7 point 0 standard-install dot yaml, the version Traefik v3.8 implements. The artifact is self-contained by design: nothing is fetched from the internet at deploy time, and a spec upgrade is a reviewable diff.

Note two. Traefik itself is ordinary Kubernetes objects: a ServiceAccount with role-based access control (RBAC) permissions, a Deployment, and its own type Load Balancer Service, which is where the door gets its address.

Two of those manifests carry the actual decisions. The Deployment's args enable the Gateway API provider:

Note one. Pinned to an exact release, like every image on the platform (production pins go further, to the image digest). Upgrading Traefik and upgrading the CRDs are one reviewed change, because each Traefik release implements one Gateway API version.

Note two. Turns on Traefik's Gateway API support. Traefik v3.8 implements the Standard channel of Gateway API v1.7.0, which includes HTTPRoute, GRPCRoute and TLSRoute.

And the GatewayClass, the cluster-wide which implementation answer, is a manifest the platform team writes, not something an installer creates behind the scenes:

The controller identifier Traefik announces. From now on, any Gateway with gateway Class Name traefik belongs to this Traefik.

Merge the directory into the platform's config repo, let the pipeline package and the reconciler deliver it, and verify the claim:

The code is on the page.

ACCEPTED True means the controller has claimed the class: the which implementation question is answered once, cluster-wide.

The door's address comes from the LoadBalancer machinery: a cloud controller on a managed service, MetalLB on your own hardware. Everything from here on is identical in both worlds. The Gateway API layer doesn't know what answers for the IP in front of it, so you can swap that part without changing your routes.

A tip: Where should the Traefik Pods themselves run?

On the general worker pool, as a small Deployment (2 or 3 replicas) with a hard topology spread constraint so no two share a node. That's the right default, and the load balancer's health checks follow wherever they land. Clusters with stricter requirements move to dedicated edge nodes: a labeled, tainted pool that only edge traffic touches, for predictable capacity and a tighter firewall boundary. What the front door should not run on in production is the control plane: an internet-facing proxy doesn't belong on the machines running etcd and the API server, for isolation and for contention. (Small clusters where every node is both control plane and worker are the pragmatic exception.)

## The Gateway: The Platform Team's Door.

The Gateway declares the listeners: what ports and hostnames the door serves, where TLS terminates, and who may attach.

Note one. Binds this Gateway to the Traefik-controlled class declared in the platform config.

Note two. The plaintext listener exists for one purpose: redirecting to HTTPS (shown below). Nothing should serve real traffic here. With no allowed Routes, it accepts routes only from the Gateway's own namespace, so the platform team owns the redirect.

Note three. This listener only serves names under example dot com; a route claiming evil dot other dot com can't attach to it. The listener's wildcard is a suffix match (shop dot example dot com and a dot b dot example dot com, but not example dot com itself), unlike a certificate's wildcard, which covers exactly one label: a route for a dot b dot example dot com would attach here and then fail the TLS handshake. Server Name Indication (SNI), the hostname a client sends at the start of the TLS handshake, decides which certificate it sees.

Note four. A standard kubernetes dot io slash tls Secret in this namespace. TLS terminates here, at the platform's door; applications behind it never handle certificates. (Making that Secret issue and renew itself is cert-manager's job.)

Note five. The governance Ingress never had, and zero trust in miniature: only what's explicitly allowed attaches. Namespaces attach because the platform labeled them, never because nothing blocked them. Namespace labels are the control here, so only the platform team should be able to set them. from Same (the default) is the tightest posture; treat from All as a deliberate, documented exception.

PROGRAMMED True is the controller reporting that the configuration is live in its data plane (the proxies that carry the traffic). The ADDRESS is what the DNS record points at.

## The HTTPRoute: The App Team's Claim.

Now the part that scales: each team declares its own routing, in its own namespace.

Note one. Attaching across namespaces is the intended pattern: the route lives with the application, the Gateway with the platform. It works only because the listener's allowed Routes admits this namespace.

Note two. Attach to the HTTPS listener specifically. Without section Name, the route attaches to every listener that admits it.

Note three. Must fit inside the listener's star.example dot com: what serves is the intersection of the listener's and the route's hostnames.

Note four. Path Prefix and Exact are core match types; every match is a typed field, not an annotation string.

Note five. A plain ClusterIP Service in the route's own namespace. With a real front door, nothing else in the cluster needs type Load Balancer.

Merge that manifest, and once it reconciles, shop dot example dot com reaches the shop team's Pods, with no ticket to the platform team and no shared file edited. The next team ships api-route dot yaml in team-api, and the same door serves both.

## Crossing Namespaces the Other Way: ReferenceGrant.

Attaching a route to a Gateway in another namespace is governed by the Gateway's allowed Routes. The opposite direction, a route in team-shop sending traffic to a Service in team-inventory, or a Gateway using a certificate Secret from another namespace, is governed by the target's owner: the reference is invalid unless the target namespace contains a ReferenceGrant that permits it.

Note one. Lives in the namespace being referred to, so only its owner can grant access to it.

Note two. Who may refer in: HTTPRoutes from team-shop, and nothing else.

Note three. Optional, and worth setting: without name, the grant covers every Service in the namespace.

Without the grant, the route stays attached but that backend is refused: its Resolved Refs condition reads False with reason Ref Not Permitted. The rule exists because the alternative, any route able to point at any Service, would let one team publish another team's internal Service to the internet. Grants are the exception rather than the design: a Service usually lives beside the route that exposes it.

## What Routes Can Express.

The features that used to live in a pile of annotations are typed rules now. Three come up first:

There are three to cover here: Canary by weight, Route on a header, and Redirect HTTP to HTTPS.

First: Canary by weight.

Split traffic between two versions of a backend, the primitive under progressive delivery:

Weights are proportions, not percentages: 9 and 1 behave identically. Shift the ratio in Git, let it reconcile, watch the canary's error rate, repeat.

Next: Route on a header.

Send matching requests (a debug flag, a beta cohort) to a different backend from everyone else's:

Note one. Exact header match, the core type (regular-expression matching is implementation-specific). An L4 load balancer can't do this: reading headers is what an L7 door is for.

Note two. A rule with no matches matches every request. Precedence is by specificity, not by order in the file, so the header rule wins for matching requests either way; listing the specific rule first just makes that easier to read.

Last: Redirect HTTP to HTTPS.

The port-80 listener's only legitimate job, expressed as a filter on a route attached to it:

Every plaintext request is redirected to HTTPS before it reaches a backend. This used to be a per-controller annotation; now it's part of the spec.

## Debugging Attachment: Read the Status.

Gateway API also reports back, which makes it practical to split ownership between teams. A shared front door only works if, when a route doesn't serve, the status says whose move it is. Every Gateway and HTTPRoute carries conditions explaining what the controller decided, which turns my route isn't working into a lookup:

Check the route's status first, the Gateway's second (kubectl describe gateway dash N infra shows each listener's attached Routes count).

This reason means the listener's allowed Routes doesn't admit the route's namespace: the namespace label or the selector needs fixing, by the platform team. No Matching Listener Hostname means the route's hostname falls outside the listener's. Resolved Refs False concerns backends: Backend Not Found for a Service that doesn't exist, Ref Not Permitted for one in another namespace with no ReferenceGrant.

## Common Pitfalls.

There are three to cover here.

First: Nothing recognizes kind Gateway.

the expression on the page: the CRDs aren't installed. They ship separately from Kubernetes and from Traefik, so the vendored CRD manifest is missing from the platform kustomization (Flux applies the CRDs in a Kustomization before the objects that use them; when the CRDs come from a different Kustomization, the one that uses them needs a depends On). If the GatewayClass exists but ACCEPTED stays Unknown, nothing has claimed it: --providers dot kubernetesgateway equals true is missing from Traefik's args, or its controller Name doesn't match.

Next: Route exists, traffic 404s.

First, is the route attached? describe it and read Accepted and Resolved Refs (above). If it's accepted and the test was curl dash K 203 dot 0 dot 113 dot 42, the 404 is the hostname: routing matches on shop dot example dot com, and the request carried the raw IP as its Host and SNI. Test the way real traffic arrives, before DNS exists: curl dash dash resolve shop dot example dot com port 443 port 203 dot 0 dot 113 dot 42 shop dot example dot com.

Last: Gateway PROGRAMMED but no ADDRESS.

The door is configured, but nothing answers for it from outside. This is the LoadBalancer article's problem in a new place: Traefik's own LoadBalancer Service is pending. On a cloud, check the cloud controller; on bare metal, MetalLB isn't installed or its pool is exhausted. The Gateway API layer is fine; the L4 layer under it isn't.

## Quick Recap.

The page has a table here of ten concepts. For each one, it gives what to know.
