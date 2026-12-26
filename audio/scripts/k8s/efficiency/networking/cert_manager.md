---
title: "cert-manager: Certificates as Cluster Resources"
---

Substrate. Kubernetes, Getting Traffic In. cert-manager: Certificates as Cluster Resources.

[pause 1]

The Gateway article ends with a promise: its HTTPS listener references a Secret called example-com-tls, and something has to put a valid certificate in it and keep replacing it before it expires, for as long as the site runs. Done by hand, that's the calendar-driven outage the ACME protocol exists to end, and it gets more frequent every year: public certificate lifetimes are shrinking from 90 days toward 45.

cert-manager is how a cluster keeps that promise. It applies the move Kubernetes applies to everything: a certificate stops being a file someone fetches and becomes desired state (a resource declaring which names, issued by whom, stored where), with a controller reconciling reality to match through every issuance and renewal. This article wires it up: the two resources that model issuance, the one Gateway annotation that automates the whole front door, and the debug chain for the day a certificate won't issue.

What You'll Learn.

The two-resource model: Issuers as platform policy, Certificates as requests. The Gateway integration: one annotation, and listener Secrets fill and renew themselves. The debug chain: Certificate to Certificate Request, then Order, then Challenge, and where failures actually live.

Staging discipline in cluster terms: two ClusterIssuers, and which environments may touch production. What still needs watching: renewal timing that survives shorter lifetimes, expiry alerts, and the reach of DNS credentials. Internal PKI: the same resources with your own certificate authority as the signer.

In the figure: A Gateway listener references the Secret example-com-tls and carries the cert-manager annotation. cert-manager watches it, reads how to issue from the Cluster Issuer letsencrypt-prod, which is platform policy, and proves control of the name to Let's Encrypt over ACME to receive a certificate. It writes the certificate into the kubernetes dot io slash tls Secret, and refills it at every renewal. The listener serves whatever is in the Secret, so renewals need no one.

## Two Resources: Policy and Request.

cert-manager adds its own custom resources to the cluster, and the two that matter first divide the same way Gateway API's resources do, into platform policy and request:

The Issuer (platform-owned) says where certificates come from and how to prove control of a name. Cluster Issuer, the cluster-wide variant, is the usual choice:

Note one. Let's Encrypt's production endpoint. A letsencrypt-staging twin of this resource, pointed at the staging endpoint, belongs beside it in the platform config; see the discipline note below.

Note two. The ACME account's contact address: a team inbox, not a person. Don't count on it for expiry warnings; Let's Encrypt stopped sending them in June 2025, which is why expiry alerting (below) belongs to the platform.

Note three. The ACME account key, which cert-manager creates: not a certificate, but the cluster's standing identity with the certificate authority (CA).

Note four. How HTTP-01 challenges get answered: cert-manager briefly attaches a temporary HTTPRoute to the existing Gateway's port-80 listener to serve the token, then removes it. That route is created in the Certificate's namespace, so the listener has to admit it (here both live in infra). A dns01 solver block, with DNS provider credentials, goes here instead for wildcards or internal names.

The Certificate (the request) says which names, stored where:

Note one. The output: a standard kubernetes dot io slash tls Secret, the exact shape every TLS consumer mounts, chain included. cert-manager rewrites it at every renewal.

Note two. A wildcard means this Certificate needs a DNS-01 solver on its issuer; HTTP-01 can't prove control of a wildcard, by the ACME rules. The wildcard covers one label (shop dot example dot com, not a dot b dot example dot com).

Like everything on the platform, these are manifests in the config repo, delivered by GitOps: the platform slash cert-manager directory of the edge-stack artifact.

## The Payoff: Annotate the Gateway, Delete the Chore.

This is the part that closes the loop with the front door. Usually nobody writes the Certificate resource at all: cert-manager can generate it from the Gateway itself. The integration is enabled the same way Traefik's Gateway API support was, with a flag on the controller Deployment.

Tells cert-manager to watch Gateways for the annotation below: the same declarative-flag pattern as Traefik's --providers dot kubernetesgateway equals true, and both live in the vendored manifest. cert-manager checks for the Gateway API CRDs when it starts, so they must be installed first (under Flux, the cert-manager Kustomization depends On the CRDs' one).

With the flag set:

Note one. The whole integration. cert-manager watches Gateways carrying this annotation.

Note two. cert-manager reads each listener's hostname to know which names the certificate must cover.

Note three. cert-manager creates a Certificate for this Secret name, runs the ACME exchange, and fills it: the Secret the Gateway article left unexplained now creates and renews itself. It must be in the Gateway's own namespace; cert-manager skips listeners that reference a Secret elsewhere. The platform annotates once, and every future listener on this Gateway gets the same treatment.

That's the end state worth naming: renewal stops being a chore on anyone's calendar. What's left is making sure a failed renewal is loud.

A warning: Two ClusterIssuers, one discipline.

Let's Encrypt's production endpoint has rate limits that can lock a domain out for days. In cluster terms the discipline is structural: the platform config carries both a letsencrypt-staging and a letsencrypt-prod ClusterIssuer, ephemeral and test environments annotate their Gateways with staging (untrusted certificates, far higher limits), and only long-lived environments reference prod. The annotation is the control point.

## What Automation Doesn't Cover.

Three things stay the platform's job, and each has bitten teams that assumed automation covered it.

Renewal timing. Don't build anything around 90 days. Let's Encrypt's default lifetime drops to 64 days in February 2027 and 45 days in February 2028, and every public CA faces the same shrinking maximum under the CA or Browser Forum's rules, reaching 47 days in 2029. cert-manager copes without configuration: unless renew Before (or renew Before Percentage) says otherwise, it renews when a third of the certificate's lifetime remains, whatever that lifetime is. A hard-coded renew Before 720h (30 days) would be fine today and renew constantly against a 45-day certificate, so leave the default unless there's a reason.

Expiry alerts. Automation removes the routine work, not the failure mode: a renewal can fail for weeks (a closed port, a revoked credential) while the old certificate keeps serving. cert-manager exports certmanager certificate expiration timestamp seconds and certmanager certificate ready status as Prometheus metrics; an alert on any certificate expiring within, say, a fifth of its lifetime, or not ready for an hour, is the one that matters. No CA will send that warning for you.

DNS-01 credentials. A DNS-01 solver needs a credential that can write TXT records, and most DNS providers' tokens can write any record in the zone: whoever holds it can point example dot com anywhere. Scope it as tightly as the provider allows (TXT records only, one zone), keep it in the namespace cert-manager reads ClusterIssuer secrets from (cert-manager by default) and nowhere else, and consider delegating acme-challenge with a CNAME to a small zone used only for challenges, so the credential can't touch the real one.

## When It Doesn't Issue: Follow the Chain.

cert-manager breaks every issuance into a chain of resources (Certificate to Certificate Request, then Order, then Challenge), and debugging means walking it, outermost first, until the story changes. Here's the walk as it typically goes, twelve minutes after a new listener shipped:

09:14, the report. stats dot example dot com is serving Traefik's default certificate. Start at the outermost resource:

09:15, one link down. Twelve minutes is too long. kubectl describe certificate points at a Certificate Request, which is waiting on an ACME Order:

09:16, the Challenge names it. The innermost resource holds the real story, as it almost always does:

09:18, the actual cause. no such host: the listener shipped, but nobody created the DNS record, and the CA can't fetch a token from a name that doesn't resolve. The fix isn't in cert-manager at all: it's a missing record (or, as the next article argues, a missing controller that would have created it).

09:31, resolved without intervention. Record created. With no further human input, the Challenge retries on its own schedule and passes, and the chain unwinds: Order valid, Certificate Request issued, READY True, real certificate served. Nobody had to tell cert-manager to try again; reconcilers don't wait to be asked twice.

That walk is every cert won't issue incident: outermost resource in, until a Reason names the cause; and the cause is almost never cert-manager itself. Port 80 blocked at the load balancer, DNS credentials rejected, a record that doesn't exist yet: the Challenge tells you which.

## Internal Names: The CA Issuer.

ACME with a public CA assumes the CA can reach the domain, but names under a private domain like internal dot example dot com, and service-to-service certificates, will never be public. cert-manager handles them with other issuer types: a CA issuer signs with a private CA key pair stored in a Secret, and the Vault and Venafi issuers delegate to an enterprise public key infrastructure (PKI). Same Certificate resources, same Secrets, same renewal loop; only the signer changes. That key pair is now the most sensitive Secret in the cluster, since it can sign for any name its clients trust, so many teams keep the root offline and give cert-manager only an intermediate. On-prem platforms get the familiar lesson: the machinery doesn't change, only who fulfills the request.

## Common Pitfalls.

The Challenge is stuck on DNS-01.

The Challenge sits pending with TXT-record errors. Check, in order: the DNS provider credentials Secret the solver references (a wrong key, or a token scoped too narrowly, shows as Forbidden in the challenge's events); split-horizon DNS, where the record landed in an internal zone but the public zone the CA queries never saw it; or propagation lag to a slow secondary server. The Challenge's describe output says which.

Renewed, but clients still get the old cert.

The Secret holds a fresh certificate, but openssl s client against the live endpoint shows the old one. Something isn't reloading: Traefik watches Secret changes, but a content delivery network (CDN) or external load balancer in front may hold its own copy that isn't cert-manager's to update. Compare what's served with what's in the Secret, then find the layer holding the stale copy. Also check for two Certificates writing one Secret: contents that keep flipping are the tell.

READY True but the Gateway serves a default cert.

The Certificate issued fine, into a Secret the listener isn't referencing. Compare the listener's certificate Refs name with the Certificate's secret Name character by character, and namespace by namespace. Traefik serving its built-in default certificate is the classic symptom of a reference mismatch, not an issuance failure.

## Quick Recap.

Desired state: A Certificate declares names, issuer and Secret; the controller reconciles issuance and every renewal.

Issuer and Certificate: Platform policy (how certificates are issued) and request (which names, stored where).

Gateway annotation: cert-manager dot io slash cluster-issuer on the Gateway, then Certificates generated from its listeners.

Renewal: Default: when a third of the lifetime remains; survives the move to 45-day certificates.

Still the platform's job: Expiry alerts from cert-manager's metrics, and tightly scoped DNS-01 credentials.

Two ClusterIssuers: letsencrypt-staging for ephemeral or test, letsencrypt-prod for long-lived; the annotation is the control point.

Debug chain: Certificate to Certificate Request, then Order, then Challenge; the Challenge names the real failure.

Reference mismatch: READY True plus default cert served equals listener certificate Refs is not Certificate secret Name.

CA issuer: Same resources, your own signer: internal PKI without new machinery.
