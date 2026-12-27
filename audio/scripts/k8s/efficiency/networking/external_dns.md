---
title: "Pointing Your Domain at the Cluster with external-dns"
---

Substrate. Kubernetes, Getting Traffic In. Pointing Your Domain at the Cluster with external-dns.

[pause 1]

On a platform where the load balancer provisions itself, routes attach themselves and certificates renew themselves, one piece is often still made by hand: the DNS record. An application team ships an HTTPRoute for pay dot example dot com, the route attaches, and then they wait for someone with access to the zone to type an address into a DNS console, for every hostname in every environment.

external-dns removes that step. It watches the cluster's routing resources and writes the matching records into the DNS zone, with the same reconcile loop as everything else here: HTTPRoutes declare hostnames, the Gateway knows its address, and a controller makes the zone agree. Because that controller holds credentials that can rewrite a company's DNS, most of this article is about limiting what it may touch.

What You'll Learn.

How external-dns computes records: hostnames from HTTPRoutes, targets from the Gateway's address. The TXT ownership registry: how it avoids destroying records it didn't create, and why every cluster needs its own owner ID. dash dash policy and dash dash domain filter: the blast-radius controls to set before trusting it, and what a filter can't protect.

The provider fork: managed DNS (Route 53, Cloudflare) or authoritative DNS you run yourself. The completed loop: a new HTTPRoute becoming a live, TLS-secured, resolvable application with no tickets.

In the figure: external-dns takes two facts from the cluster: the name pay dot example dot com from the HTTPRoute pay, and the address 203.0.113.42 from the Gateway web-gateway's status. It writes them into your DNS zone as an A record, plus a TXT record marking the owner as prod-cluster. A record it did not create, such as mail dot example dot coms MX record, has no TXT record of ours and is never touched. The TXT record is how external-dns knows which records it owns: dash dash txt owner id prod-cluster.

## How external-dns Computes a Record.

external-dns is a controller with one reconcile question: what records should exist, given what's running? With the Gateway API source enabled, it answers from resources that already exist:

The name comes from each attached HTTPRoute's spec dot hostnames, narrowed against the parent Gateway's listener hostnames, so a route can't create records outside what the platform's listeners serve. The target comes from the Gateway's status dot addresses: the external IP (or, on AWS, the load balancer's hostname) that the LoadBalancer machinery wrote there. An IP becomes an A record; a hostname becomes a CNAME. It's the A-or-CNAME decision made at a DNS console by hand, now made by a controller.

Configuration is a handful of flags on its Deployment: declarative manifests in the platform's config repo, delivered by GitOps like everything else.

Note one. Watch HTTPRoutes (companion sources exist for gateway-grpcroute, Services and legacy Ingress). Without it, external-dns ignores Gateway API resources entirely.

Note two. Where records are written; each provider takes credentials from a Secret. The list is long: Route 53, Cloudflare, Google Cloud DNS and, important later, rfc2136 for DNS servers you run yourself.

Note three. Scope guard: external-dns only considers zones under this suffix. Always set it, as an explicit allow-list, never everything minus exceptions. It's a filter inside the controller, though, not a permission: see the warning below.

Note four. This cluster's identity in the ownership registry (next section). The default is the literal string default, so leaving it unset is how two clusters end up with the same identity.

Note five. The blast-radius decision; read on before choosing. Current releases require it to be set explicitly.

A warning: The filter limits the controller, not the credential.

dash dash domain filter stops a correctly working external-dns from touching other zones. It does nothing about the API token in its Secret: anyone who can read that Secret, or run code in the external-dns Pod, can do whatever the token allows. Scope the credential at the DNS provider too: on Cloudflare, an API token limited to DNS edit on the one zone; on Route 53, an IAM policy limited to the one hosted zone; on BIND, a Transaction Signature (TSIG) key that an update-policy limits to the names external-dns manages. The filter and the credential scope should describe the same boundary.

## Ownership: Why It Won't Eat Your Zone.

A controller that writes to a DNS zone raises an obvious fear: what stops it from overwriting the MX (mail) records, or the marketing site? The answer is the registry. For every record external-dns creates, it also creates a companion TXT record, named after it with a type prefix (a-pay dot example dot com for the A record pay dot example dot com), whose value stamps it with heritage equals external-dnsexternal-dns slash owner equals txt-owner-id. On every reconcile, it modifies or deletes only records that carry its own stamp. Hand-made records, another cluster's records and mail configuration are invisible to it, by design.

That's why dash dash txt owner id must be unique per cluster. Give staging and production the same owner ID against a shared zone, by setting both to prod or by leaving both at default, and each treats the other's records as its own, deleting orphans that are the other environment's live entries. The registry also trusts what it finds: anyone who can create TXT records in the zone can forge a stamp, which is one more reason the zone's write access belongs to as few identities as possible.

## policy: The Deletion Question.

Ownership settles what external-dns may touch. The policy setting settles what it does when the source of truth changes underneath it, and specifically when an HTTPRoute disappears.

Here is how upsert-only and sync compare, point by point.

Route created: for upsert-only, Record created; for sync, Record created.

Route's hostname changed: for upsert-only, New record created; old one stays; for sync, Old record replaced.

Route deleted: for upsert-only, Record stays until someone removes it; for sync, Record deleted.

Failure mode: for upsert-only, The zone fills with stale records pointing at the Gateway; for sync, Deleting a route (or Flux pruning it) also removes its DNS record.

(A third policy, create-only, never updates or deletes anything.)

sync is the right default because of the ownership registry: it can delete only records this cluster stamped, and a stale record is its own hazard, a name that resolves to an address the organization might later release to someone else. Choose upsert-only for a transition, such as a cluster migration (below), and accept that cleanup becomes a human job again.

## The Fork: Whose DNS Server Is It?

Everything above assumed somewhere to write records. Here the road forks, the same way it does in the LoadBalancer article: who provides the infrastructure?

Path one, a managed DNS provider. Route 53, Cloudflare, Google Cloud DNS: you own the zone data; they run the authoritative servers. external-dns writes through their APIs, and the registrar delegation points at servers on somebody else's pager. This is the default for internet-facing applications, and for most teams the right one.

Path two, authoritative DNS you run yourself. On-prem estates, regulated environments that can't put zone data in a third party's systems, and small self-hosted clusters end up here, often on BIND9, the software behind much of the internet's DNS. There are two ways to automate against it:

external-dns with the rfc2136 provider. BIND9 accepts the standard dynamic-update protocol (RFC 2136), so external-dns can push records to a BIND server you already run, authenticated with a TSIG key. Two details matter: BIND must also allow that key a zone transfer (AXFR), or external-dns can't read the zone and behaves as if the policy were create-only; and the BIND deployment itself stays something you manage by other means.

An operator that manages the DNS servers too, the fully declarative shape: the servers, zones and records all become Kubernetes resources. Bindy is one example: an operator that deploys and configures BIND9 clusters through custom resources (Bind9 Cluster, zones, and records applied over RNDC, BIND's remote control channel), extending the desired-state pattern down into the DNS layer.

Disclosure.

I'm involved in the Bindy project and recommend it. I have no financial stake in it, so the recommendation isn't a paid placement.

The decision mirrors the LoadBalancer one: managed DNS for simplicity and global anycast reach; self-hosted when policy, network isolation or ownership requirements say the zone can't leave your infrastructure, at the price of running one more critical service.

## The Loop, Closed.

With all three controllers in place, shipping an application exercises the whole edge stack in one motion:

The payments team merges an HTTPRoute into their config repo, and Flux delivers it: pay dot example dot com, parent Ref web-gateway, backend pay-svc. (Their only action.) The Gateway accepts the attachment: the listener's allowed Routes already admits their namespace. external-dns sees the new hostname, sees the Gateway's address, and writes pay dot example dot com, then 203 dot 0 dot 113 dot 42 (plus its TXT stamp) into the zone.

cert-manager needs that record: its HTTP-01 challenge URL must resolve, and now it does, so the challenge passes, the certificate issues, and the Secret fills. Traffic flows: resolver, then load balancer, then Gateway, then TLS termination, then route, then Service, then Pods.

No tickets and no consoles: every piece declarative, reviewed in Git and reconciled by a controller, and every layer one you can name, debug and explain.

## Common Pitfalls.

There are three to cover here.

First: No records appear.

Check in order: is dash dash source gateway-httproute actually set? Does the hostname fall inside dash dash domain filter (a route for pay dot example dot io is silently ignored when the filter says example dot com)? Does the Gateway have an address in status dot addresses? No address means no target and no record; that's the L4 layer's problem, not external-dns's. The controller's logs narrate every decision, including what it skipped and why.

Next: It won't manage a record that already exists.

pay dot example dot com was created by hand months ago, and external-dns logs that it's skipping it. That's correct: the record carries no ownership stamp, so it isn't external-dns's to modify. To hand it over, delete the manual record and let the controller recreate it (mind the TTL window during the swap); don't hand-forge the registry record.

Last: Records vanished after a cluster migration.

The old and new clusters both ran external-dns with dash dash policy sync and the same dash dash txt owner id against the shared zone. When the old cluster's routes were deleted during teardown, its controller deleted its records, which the new cluster believed were its own. Unique owner IDs per cluster, always. During a migration, run the incoming cluster as upsert-only until the outgoing one is fully off, and to hand existing records to the new owner ID, use dash dash migrate from txt owner rather than editing the TXT records by hand.

## Quick Recap.

Here are eight concepts and, for each one, what to know.

external-dns: A reconcile loop for a DNS zone: HTTPRoute hostnames plus the Gateway's address, then records.

Record shape: The Gateway's address is an IP, then A record; an AWS-style hostname to CNAME.

TXT registry: Records are stamped with the dash dash txt owner id; the controller only touches what it stamped.

Unique owner IDs: Per cluster, always, and never the default default; shared IDs on a shared zone end in mutual deletion.

dash dash domain filter: The controller's scope guard; the credential needs the same scope at the provider.

dash dash policy: Required: sync keeps the zone truthful (safe because of ownership); upsert-only never deletes.

The fork: Managed provider APIs, or self-hosted BIND9 (rfc2136 with AXFR, or an operator like Bindy).

The closed loop: Route applied, then record written, then challenge passes, then certificate issued, then application live.
