---
title: "HTTPS for APIs: Where the Connection Gets Secured"
---

Substrate. Networking, TLS and Certificates. HTTPS for APIs: Where the Connection Gets Secured.

[pause 1]

Putting HTTPS in front of an application programming interface (API) is usually where the security conversation ends. Mostly that's fair, but secured hides a question that matters the moment you design the system: where, physically, does the encryption stop? It rarely stops where people assume, and that gap is the difference between an API that's actually private and one that quietly ships sensitive data in the clear inside your own network.

This article answers it in three steps: what HTTPS protects, where it terminates, and the mutual TLS (mTLS) handshake that has become the standard for every hop behind the edge. It builds on how an endpoint gets exposed and the base handshake in TLS Basics, and adds the lock to the door.

## What HTTPS Actually Protects (and What It Doesn't).

HTTPS (HTTP Secure) is HTTP (Hypertext Transfer Protocol) carried inside a connection encrypted with TLS (Transport Layer Security). It gives you three guarantees while data is in transit:

Confidentiality, eavesdroppers on the network can't read the request or response. Integrity, the data can't be tampered with en route without detection. Authenticity, the certificate proves you're talking to the real server, not an impostor (the chain of trust).

What HTTPS does not do is just as important to internalize:

It does not authenticate the caller. HTTPS proves the server's identity to the client, not the other way around. Knowing who is calling is authentication, a separate layer that rides inside the encrypted channel. It does not protect data at rest or after the connection terminates. The instant TLS is decrypted, the data is plaintext again, and that instant is the whole story of this article.

A warning: HTTPS secures the pipe, not the payload's whole life.

A common and dangerous assumption is we use HTTPS, so the data is encrypted end to end. HTTPS encrypts data between two endpoints of a connection. If there are multiple hops (and in production there always are), each hop is its own connection that may or may not be encrypted. The lock on the address bar says nothing about what happens after the first hop.

## TLS Termination: The Concept That Changes Everything.

TLS termination is the point where the encrypted connection is decrypted back into plain HTTP. Whatever component does the decryption is said to terminate TLS. In a real system that's rarely your application, by design.

Consider the most common production setup. The client opens an HTTPS connection, but it doesn't reach your app directly. It reaches a reverse proxy or load balancer at the edge, which terminates TLS and forwards the now-decrypted request onward.

In the figure: TLS termination. The client connects over HTTPS to a load balancer or proxy, which terminates TLS: it decrypts, inspects and routes. From there, mutual TLS to the backend, the 2026 standard, carries the request to your API server, which talks to the database. Without a second TLS leg, everything behind the proxy travels in plaintext.

Why terminate at the edge instead of in the app?

Certificate management in one place. The proxy holds and renews the public certificate; your dozen backend services don't each need one. (Automated renewal is its own discipline.) Performance. The encryption or decryption work is handled by infrastructure built for it, freeing your app.

Routing and inspection. The proxy can read the (now plaintext) request to route, rate-limit, and log it, which it can't do while the request is encrypted.

The catch: after termination, that forwarded request is plaintext unless you secure the hop behind it, and there is now a clear standard for how.

## The Backend Hop: mTLS Is the Standard.

Edge termination handles the client leg. It says nothing about the hop after it (proxy to backend, service to service), and that hop is where production practice has moved decisively. Zero-trust is the baseline now: no network is assumed safe, internal or not, so every hop is encrypted and every caller is authenticated. That is mutual TLS. The older patterns still turn up in the wild, but they're debt, not designs.

Mutual TLS (mTLS), the standard.

This is the pattern to design for. Both ends present certificates: the client verifies the server and the server verifies the client. Every hop is encrypted, and every caller is cryptographically identified.

This is the production default. Zero-trust assumes the internal network is hostile, so a service proves who it is on every call. Service meshes (Istio, Linkerd) and SPIFFE (Secure Production Identity Framework for Everyone) implementations such as SPIRE issue and rotate per-workload certificates automatically, which makes mTLS the path of least resistance rather than the hard road.

The connection itself becomes identity. A stolen bearer token is far less useful to a caller without a valid client certificate, and a compromised host can't impersonate a service whose key it doesn't hold. Identity is not permission. mTLS proves who is calling; it doesn't decide whether that caller may call this service. Pair it with an allow-list of the identities each service accepts (a mesh authorization policy, or a check in the receiving proxy), so a compromised but legitimately identified workload still can't reach everything.

The cost is operational, not architectural: issuance and rotation, and a mesh absorbs most of it. mTLS is too heavy was a fair objection a decade ago; the tooling closed that gap.

One-way re-encryption, legacy.

You will meet this in older estates. The proxy terminates the client's TLS, then opens a new, server-authenticated TLS connection to the backend. Both legs are encrypted, but the backend still can't verify who is calling.

Where you'll meet it: estates that encrypted the wire before caller identity became table stakes. It protects the data but not the identity, so it stops half-way. Treat it as a migration source, not a destination. You're already running TLS on the internal hop; adding client certificates to reach mTLS is a short step. Take it.

Edge termination to plaintext, insecure.

This is the anti-pattern behind most internal data leaks. TLS is decrypted at the proxy and traffic to the backend is plain HTTP. Tokens, payloads, everything travels readable on the internal network.

Why it persists: it's the quickest to stand up, and the internal network is trusted once felt true. It isn't: one compromised host, a misconfigured port mirror, or a malicious insider reads all of it. Not production-ready. Isolated internal network is an assumption, not a security control, and it fails the first time it's tested. If you find this, it's a finding to remediate, not a design to defend.

There is no neutral pick what fits your situation here anymore. mTLS is the bar; one-way re-encryption is a way-station on the road to it; plaintext behind the edge is an item in your next audit. Design for mTLS and treat anything less as something you're actively migrating away from.

## How mTLS Actually Works.

Ordinary (one-way) TLS authenticates one side: the server. mTLS adds a second, symmetric step so both ends prove their identity with certificates. It's the same handshake you already rely on, plus one exchange.

## The one addition: the client proves itself too.

In ordinary HTTPS the server holds a certificate, the client verifies it against the chain of trust, and identity stops there: the server never learns who the client is. mTLS closes that gap: the server also demands a certificate from the client and verifies it against a CA it trusts.

In the figure: The mutual TLS handshake between a client and a server, or their sidecars. Client Hello; Server Hello with the server certificate; then the m TLS difference, a Certificate Request from the server. The client sends its certificate and a signature proving it holds the private key; the server verifies that the client certificate chains to a trusted CA; Finished completes the handshake. The result is an encrypted channel with both identities proven.

Walking the steps:

ClientHello or ServerHello: the two agree on a TLS version and cipher. The ClientHello carries the Server Name Indication (SNI) hostname, so a gateway fronting many domains knows which certificate to present. Server certificate: the server presents its cert; the client verifies it against its trusted certificate authorities (CAs). (This is all one-way TLS does.)

CertificateRequest: the mTLS part. The server asks the client for a certificate, naming the CA(s) it will accept. Client certificate plus proof: the client sends its cert and signs part of the handshake with its private key, proving it actually holds the key rather than replaying a copied cert.

Server verifies the client: the server confirms the client cert chains to a CA it trusts and that the signature is valid. Only then does the handshake finish. Mutually authenticated channel: both sides now know exactly who they're talking to, and everything after is encrypted. Whether each may talk to the other is a separate authorization decision.

The load-bearing idea: a certificate alone isn't proof; the private-key signature in step 4 is. A leaked public certificate is useless without the matching private key, and that key never leaves the workload.

## Who issues the certificates: the internal PKI.

mTLS only works if both ends trust a common issuer: an internal CA dedicated to your services, the core of an internal public key infrastructure (PKI), not the public web CAs your browser relies on. Each workload gets its own certificate identifying it (often a SPIFFE ID like spiffe slash slash cluster dot local slash ns slash payments slash sa slash api), and those certs are deliberately short-lived: hours or a day, not years. Short lifetimes mean a stolen key expires almost immediately and you sidestep the whole certificate-revocation-list problem.

## Why a service mesh makes this practical.

Hand-managing a cert per service (issuing, distributing, rotating before expiry) is the reason mTLS used to be too much work. A service mesh removes that work entirely:

A proxy beside each service performs the mTLS handshake on its behalf: Envoy in Istio, linkerd2-proxy in Linkerd. Your application speaks plain HTTP to its own proxy over the loopback interface and never sees a certificate. (Istio's ambient mode moves that proxy into a per-node component instead of a sidecar per Pod; the principle is the same.)

A control plane (Istio's istiod, Linkerd's identity service, or SPIRE for plain SPIFFE) is the internal CA: it mints per-workload certs, pushes them to the proxies, and rotates them automatically, every 24 hours by default in both Istio and Linkerd.

The result is mTLS on every hop with no certificates in your application code and no manual rotation. That automation is precisely why mTLS moved from advanced to default.

A full mesh isn't the only way to get there. For a single service, or anywhere you don't want to run a mesh, a sidecar auth proxy can terminate mTLS in front of your app and hand it plain HTTP, the same separation a mesh provides at smaller scale. forevd is one such proxy: it terminates mTLS (and can add OpenID Connect (OIDC) login and group or user authorization on top), so the application never touches a certificate.

Disclosure.

I contribute to forevd and I recommend it, I have no financial stake in it, so the recommendation isn't a paid placement, just a genuine one.

The server sends a Certificate Request; offering no client cert aborts the handshake with an alert like tlsv13 alert certificate required. That rejection is mTLS doing its job. Look for the alert itself: in TLS 1.3 it arrives after the client's half has finished, so Verify return code 0 ok is printed either way, and speaks only for the server's certificate.

dash cert or dash K E Y present the client's identity (and prove possession of the key); -C Afile is the internal CA used to verify the server. No alert means both directions checked out.

## Quick Start: See Where TLS Terminates.

The encrypted side can be inspected from any client with read-only commands. The trickier question, what happens after termination, has to be confirmed from inside the network.

Shows the subject (who the cert is for), issuer (the CA), and validity dates. Often it's the load balancer's cert, not the app's: your first clue that the edge terminates TLS.

Curl dash V api dot example dot com slash health. The verbose handshake shows the negotiated TLS version and cipher before any HTTP is sent.

A well-configured API redirects plain HTTP to HTTPS, and its HTTPS responses carry a Strict-Transport-Security (HSTS) header so browsers stop trying HTTP at all. A redirect alone still lets the first request go out unencrypted.

## Why This Matters for Platform Work.

The termination point decides where both the risk and the fix live:

We use HTTPS is an incomplete answer to is the API secure in transit? The real answer depends on where TLS terminates and what happens on the hops after it. If a token travels plaintext from the load balancer to the app across a shared network, an attacker on that network has it. Certificates usually live at the termination point. When TLS breaks (certificate expired, hostname mismatch), the fix is almost always at the proxy or load balancer that terminates it, not in your application. Knowing this saves debugging the wrong layer.

Behind the edge, mTLS is the baseline, not an upgrade. Zero-trust assumes the internal network is hostile, so the production standard is mutual TLS on every hop: encrypted and caller-authenticated. A plaintext internal hop is debt that surfaces as an audit finding; one-way re-encryption is only a stop on the way to mTLS.

## Common Scenarios.

Each of these traces back to the termination point:

'Certificate expired' but the app is fine.

The app server is healthy, but clients get TLS errors. The certificate lives at the termination point (load balancer, proxy, or content delivery network (CDN)), and that's what expired. Renewing it on the app server does nothing. Identify what terminates TLS (the openssl s client issuer or subject is a hint), and fix the cert there. Automate renewal so it never recurs.

A token leaked on the internal network.

Traffic was sniffed inside the virtual private cloud (VPC) and bearer tokens were visible. The edge terminated TLS and forwarded plaintext over a network that was never as isolated as assumed. First, rotate every token that crossed that hop: a token that was readable must be treated as stolen. Then apply the standard: mTLS on the backend hop, so every internal call is encrypted and the caller is authenticated, and a token on its own no longer gets a caller through. One-way re-encryption removes the plaintext but not the impersonation risk, so it's a stopgap at best. Treat every internal network as hostile.

Redirect loop after adding a proxy.

After putting a TLS-terminating proxy in front, the app keeps redirecting http, then https in a loop. The proxy speaks plain HTTP to the app, so the app thinks the request is insecure and redirects, forever. The fix is the X-Forwarded-Proto header: the proxy tells the app the original request was HTTPS, so the app stops redirecting. Configure the app to trust that header only from the proxy's own address, or any client can send it. The header exists at all because termination happens upstream.

## Key Takeaways.

HTTPS equals HTTP over TLS: Confidentiality, integrity, server authenticity, in transit only.

Not caller auth: HTTPS proves the server; identifying the client is a separate layer.

TLS termination: The point where the client's encryption is decrypted: usually the edge, not your app.

mTLS is the standard: The baseline behind the edge: every hop encrypted and every caller authenticated (zero-trust; a mesh automates it); authorization still decides who may call what.

One-way re-encryption: Encrypts the internal hop but doesn't authenticate the caller: a stopgap on the way to mTLS.

Edge-to-plaintext: Legacy and insecure: readable tokens on the internal network, a finding to remediate.

Certs live at termination: TLS errors are fixed at the proxy or LB, not the application.

Put it behind HTTPS is the start of securing an API in transit, not the end. The question that actually matters is where the lock comes off, and then what guards every hop after it. The answer is no longer trust the internal network: it's mTLS on every hop, encrypted and mutually authenticated, so no leg is readable and no caller is anonymous. Know your termination point, hold mTLS as the baseline behind it, and is this secure in transit? becomes a question you can answer precisely instead of hopefully.
