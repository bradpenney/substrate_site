---
title: "Kubernetes Ingress: Reading the Front Door You Inherit"
---

Substrate. Kubernetes, Getting Traffic In. Kubernetes Ingress: Reading the Front Door You Inherit.

[pause 1]

New exposure work belongs on Gateway API. Existing clusters are another matter: on a cluster that's been running for a few years, kubectl get ingress dash capital eh commonly returns dozens of objects, all serving production traffic, none of them going away this quarter. Ingress ran the front door of nearly every Kubernetes cluster built between 2016 and the mid-2020s, so reading it fluently is a current skill, needed on any cluster older than Gateway API.

There's a deadline, too. The most widely deployed controller behind those objects, ingress-nginx, was retired in March 2026: no more releases, no more security fixes. A cluster running it needs a migration plan, not just someone who can read its configuration. This article covers both: the resource as you'll find it, and the way off.

One idea organizes all of it: an Ingress is only data, and every hard question about it is answered by its controller, not by Kubernetes. What does this path match? What does that annotation do? Why doesn't it route at all, and is it safe to keep running? Each answer depends on which controller reads this.

What You'll Learn.

By the end of this article, you'll understand:

What an Ingress declares: host and path rules mapping to Services, plus TLS. Why an Ingress alone does nothing: controllers, ingress Class Name, and the legacy annotation. The path Type subtleties that decide whether slash app matches slash application. How to read annotation soup, and why it only means something to one controller.

The ingress-nginx retirement: what it means, and the two migration paths.

In the figure: On the left, a stack of Ingress objects, the 40 you inherited, each holding only rules such as host shop dot example dot com to shop-svc. The Ingress controller reads them and programs itself from the rules. Traffic reaches the controller through its own Load Balancer Service, and the controller routes shop dot example dot com to the shop-svc Service and api dot example dot com to api-svc. In inherited clusters the controller is often ingress-nginx, retired in March 2026: plan the move to Gateway API.

## Anatomy of the Ingress You'll Actually Find.

Here's a representative specimen: not a tidy tutorial example, but the shape that turns up in real namespaces, annotations and all.

Note one. Controller-specific behavior lives in annotations; these two belong to ingress-nginx. More on this below, because it's the resource's defining flaw.

Note two. Which controller should act on this object. nginx here: the retired one, which is exactly what you'll inherit most often.

Note three. TLS termination: the certificate is a standard kubernetes dot io slash tls Secret in this namespace, the same Secret shape a Gateway listener references. Certificates outlive the resource kind that mounts them.

Note four. Host-based routing: this rule only applies to requests whose Host header says shop dot example dot com. A rule with no host matches everything; worth noticing when auditing.

Note five. The match semantics (see the path Type section); this field causes real incidents.

Note six. The target is a plain ClusterIP Service, exactly as with an HTTPRoute's backend Ref.

Read top to bottom, an Ingress answers three questions by itself: which hostnames (rules plus tls), which paths (paths plus pathType), which Service (backend). Everything else (redirects, body limits, timeouts, auth) hides in the annotations. That's the article's organizing idea in miniature: three questions the data answers, and a fourth it can't: what machinery acts on it?

## Data, Not Machinery.

The most important fact about Ingress, and the source of the classic I created it and nothing happened: an Ingress object does nothing by itself. It's routing data waiting for an Ingress controller to read it and configure itself. With no controller installed, or the wrong ingress Class Name, the API server accepts the object and nothing else happens. Kubernetes has never shipped a controller by default.

Which controller acts on which object is decided by ingress Class Name, which names a cluster-scoped Ingress Class object. Older manifests use the deprecated annotation kubernetes dot io slash ingress dot class nginx, which predates the field and still works in most controllers. Both may coexist in an inherited estate; when routing randomly works for some apps and not others, class mismatch is the first thing to check:

Safe (Read-Only):

Kubectl get ingressclass. The controllers this cluster has. Several can run side by side, each serving its own class; the AGE column shows which one is the newcomer.

The audit: every Ingress and which class it claims. Objects whose class matches no installed controller are the inert ones.

If the controller layer sounds familiar, it should: a controller like Traefik sits behind its own LoadBalancer Service and does L7 routing: architecturally it's the same front door as the Gateway article's, consuming a different config format. Traefik in fact consumes both at once, which is load-bearing for migration later.

## path Type: Three Words That Cause Incidents.

Every path rule carries a path Type, and the differences are sharp enough to page you:

The page has a table here, comparing pathType, path slash app matches, doesn't match, and notes.

The two that bite: Prefix is element-wise: slash app does not match slash application, which surprises everyone who reads prefix as a string operation. And Implementation Specific is a portability landmine: the match semantics belong to the controller, so a migration that just swaps the controller can silently change which requests route where. When auditing an inherited estate for migration, grep for it first.

## Annotation Soup: The Flaw That Ended Ingress.

The Ingress spec standardized only host or path or Service or TLS. Everything else a real front door needs (redirects, rewrites, timeouts, body-size limits, rate limits, authentication) was left to controller-specific annotations. Two consequences define the reading experience:

You can't read the annotations without knowing the controller. nginx dot ingress dot kubernetes dot io slash rewrite-target means something to ingress-nginx and nothing to Traefik's standard Ingress provider, which won't error or warn; it just won't do it. (Traefik also has a separate provider that does read these annotations, built for the migration below.) An annotation is a string to Kubernetes; only its controller gives it meaning.

The config isn't portable. Swap controllers and the rules or tls sections carry over, but every annotation must be translated into the new controller's dialect, or into typed Gateway API fields, which is the actual fix.

This is precisely the gap Gateway API closed with typed rules: the redirect that's an annotation string here is a Request Redirect filter there, spec'd, validated, and portable. When you meet an annotation you don't recognize, the controller's docs, not the Kubernetes docs, are where its meaning lives.

## The ingress-nginx Retirement: Your Inherited Clock.

Every section so far ends at the same answer: ask the controller. In many existing clusters, the controller is a project that's no longer maintained.

Danger: ingress-nginx is dead software. Never use it for new work, and migrate off it now.

After years of chronic under-maintainership, Kubernetes SIG Network announced ingress-nginx's retirement in November 2025 and halted all maintenance in March 2026: no further releases, no bug fixes, and, the part that matters at a security boundary, no fixes for newly discovered CVEs, ever. Deployments keep running and the artifacts remain downloadable, which is exactly what makes it dangerous: nothing forces the issue while an unpatchable L7 proxy holds your TLS keys and faces the internet.

So let there be zero ambiguity:

Never deploy ingress-nginx for a new project. Not prefer something else: it is retired software with a growing, permanent backlog of unfixed vulnerabilities. If you're running it, migrating is an active security task, not backlog. Every day it fronts production is a day you're one CVE disclosure away from an unpatchable internet-facing hole. Treat it with the urgency of a failing disk, not a deprecation notice.

(Scope note: this is the community controller k8s dot io slash ingress-nginx, not NGINX-the-webserver, and not F5's separately-maintained commercial controllers.)

If your inherited estate runs k8s dot io slash ingress-nginx (check kubectl get ingressclass), you have two honest paths:

Swap the controller, keep the resources: roll out a maintained controller that consumes Ingress objects, like Traefik. Its ingress-nginx provider picks up the existing nginx class and understands many of the nginx dot ingress dot kubernetes dot io annotations, so most objects need no edits; check yours against its list of unsupported ones. With any other controller, move each Ingress to the new class (an Ingress Class's controller can't be changed once created) and translate the annotations to its dialect. Least change, fastest off the unpatched proxy, and a legitimate first move. But you've migrated onto the format that's in maintenance mode, so you'll do a second migration eventually.

Migrate to Gateway API: the destination the Kubernetes project itself recommends, covered in Gateway API with Traefik. One move instead of two, and the annotations become typed spec instead of a new dialect.

For path 2, you don't start from a blank page. ingress2gateway, the official SIG tool, translates existing Ingress resources (annotations included, per-provider) into Gateway API equivalents:

Reads the Ingresses from your current kubeconfig context and prints the Gateway API translation: a reviewed starting point, not a blind apply. Providers exist for ingress-nginx, Traefik, Istio, Kong, and others.

The conceptual mapping you'll be reviewing:

ingress Class Name to IngressClass: gateway Class Name to GatewayClass (via the Gateway).

The whole object, per app, incl. TLS: Split: platform's Gateway (listeners, TLS) plus app's HTTPRoute (rules).

rules dot host: Listener hostname ∩ route hostnames.

paths plus path Type: Typed matches (Path Prefix or Exact).

tls dot secret Name: Listener tls dot certificate Refs: same Secret, new place.

Annotations: Typed fields and filters, or they don't survive, on purpose.

## Common Pitfalls.

Created it, nothing happened.

The Ingress applies cleanly, gets no ADDRESS, routes nothing. It's data with no reader: either no controller is installed, or ingress Class Name names a class no controller serves (or the manifest relies on the legacy annotation while the controller only honors the field). kubectl get ingressclass tells you what machinery exists; kubectl describe ingress shows whether anything is emitting events about it. No events equals nobody's reading it.

The annotation that does nothing.

Someone copies an nginx dot ingress dot kubernetes dot io slash, annotation onto an Ingress served by Traefik's standard Ingress provider. No error, no warning, no effect: annotations are inert strings to a controller that doesn't look for them. When a behavior worked in the old cluster but not here, compare the annotation prefixes against the controller actually serving the class.

Works at slash app slash cart, 404s at slash application.

Someone assumed Prefix means string-prefix. It matches whole path elements: slash app covers slash app and everything under slash app, and nothing else. The inverse bite: an Exact rule for slash app 404s on slash app. When a sometimes 404 correlates with URL shape, read the path Type before the backend logs.

## Quick Recap.

Ingress: Host or path to Service routing data; ran the K8s front door for a decade.

Data, not machinery: Does nothing without an installed controller matching its class.

ingress Class Name: Binds object to controller; legacy annotation kubernetes dot io slash ingress dot class still lurks.

path Type: Prefix is element-wise; Implementation Specific changes meaning across controllers.

Annotations: Controller-specific, silently ignored by everyone else; the flaw Gateway API fixed with typed fields.

ingress-nginx: Dead as of March 2026: never for new work; migrating off it is an active security task.

Two ways off: Swap to a maintained controller (fast, but same aging format) or migrate to Gateway API (the destination).

ingress2gateway: Official SIG tool that drafts the Gateway API translation for review.
