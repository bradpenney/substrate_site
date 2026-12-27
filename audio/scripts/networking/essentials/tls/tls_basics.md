---
title: "TLS Basics: Certificates, Handshakes, and the Chain of Trust"
---

Substrate. Networking, TLS and Certificates. TLS Basics: Certificates, Handshakes, and the Chain of Trust.

[pause 1]

The site works in the Chrome browser. The same URL (uniform resource locator) in your deploy script throws SSL CERTIFICATE VERIFY FAILED, and a teammate's curl agrees with the script. Same server, same certificate, same everything, except one client trusts it and the others don't. Nothing about that sentence makes sense until you know what actually happens in the first hundred milliseconds of an HTTPS (HTTP Secure) connection.

That's this article: the TLS handshake, what a certificate really asserts, and the chain of trust that decides, independently on every client, whether to believe it. Once you can see those three pieces, every TLS error message turns from scary to specific: each one is a single, nameable verification step failing.

## The Handshake: Agreeing to Speak in Secret.

TLS (Transport Layer Security, the protocol behind the s in https) has one job at connection time: let two machines that have never met agree on encryption keys, over a network where anyone might be listening. Everything below happens before the first byte of your actual request:

In the figure: The TLS handshake between a client and a server. The client sends Client Hello with the TLS versions and ciphers it supports. The server replies with Server Hello, what they will use, and its certificate. The client verifies the certificate: trusted issuer, hostname match, valid dates. A key exchange establishes a shared secret, and both sides derive the same symmetric session keys. Each side sends an encrypted Finished, and everything after that uses fast symmetric encryption. TLS 1.3 sends the key shares inside the two Hello messages, so it completes in one round trip.

Four things in that diagram carry most of the weight:

The certificate is the server's opening claim: I am api dot example dot com, and here is my public key. The client doesn't take that on faith. The verification step in the middle is where trust is earned, and it's where almost every TLS failure lives. The key exchange produces a shared secret an eavesdropper can't derive, even though they watched every message. That this is possible at all is the work of public-key cryptography, which explains why it works.

The expensive asymmetric crypto is only the introduction. Once session keys exist, the connection switches to symmetric encryption, which is fast enough that TLS is slow hasn't been true for years. TLS 1.3 completes all of this in a single round trip; TLS 1.2 takes two. The ClientHello also names the site the client wants. This field, Server Name Indication (SNI), lets one IP address serve many hostnames and pick the right certificate for each. A client that connects by raw IP sends no name, and many servers then fail the handshake or hand back a default certificate.

Require TLS 1.3 wherever both ends support it, with TLS 1.2 as the floor: TLS 1.0 and 1.1 are formally deprecated (RFC 8996), and current browsers refuse them.

This article covers the base handshake, where only the server proves its identity. Production systems increasingly run the mutual version (mutual TLS, or mTLS: both sides presenting certificates), which is covered in depth in HTTPS for APIs.

## The Certificate: An Identity Card With Fields That Matter.

The handshake's middle step, verify the certificate, is where the rest of this article lives: first the document being verified, then the chain that decides whether to believe it.

A certificate is a structured document binding a name to a public key, signed by someone whose job is to have checked the binding. Four fields do almost all the work:

Subject or SAN: What it says, The hostnames this cert is valid for; Where it bites, Hostname verification checks the SAN (Subject Alternative Name) list; modern browsers ignore the legacy Common Name (CN) field, and the libraries that still fall back to it do so only when a certificate has no SAN hostnames.

Issuer: What it says, The Certificate Authority (CA) that signed it; Where it bites, This is the link into the chain of trust below.

Validity: What it says, Not-before and not-after dates; Where it bites, Expiry is the most common TLS outage; clients also reject certs from the future. Public certificates have been capped at 200 days since March 2026, falling to 47 days by 2029.

Public key: What it says, The key the handshake will use; Where it bites, The server must hold the matching private key, the cert alone is public information.

Two SAN details worth knowing before you buy or issue anything:

Wildcards cover exactly one label. star.example dot com matches api dot example dot com but not example dot com (no label) and not api dot v2 dot example dot com (two labels). Certs routinely carry multiple SAN entries precisely because of this. The match is against the name the client asked for. Reach the same server via a different hostname (an internal DNS alias, a raw IP) and the handshake fails with a hostname mismatch even though the server and cert are perfectly healthy.

## The Chain of Trust: Why Any of This Is Believable.

Anyone can generate a certificate claiming to be api dot example dot com: the format proves nothing. What makes a certificate mean something is who signed it, and whether the client can follow signatures back to someone it already trusts.

In the figure: The chain of trust. The root CA certificate, already in the client's trust store, signs the intermediate CA certificate, which signs the leaf certificate for api dot example dot com. The server sends the leaf and the intermediate; the client verifies each signature upward until it reaches a root it already trusts. A missing intermediate breaks the chain even when every certificate is valid.

Every client ships a trust store: a bundle of more than a hundred root CA certificates it trusts unconditionally. Your operating system has one, browsers may carry their own, and language runtimes often bundle theirs. Roots don't sign server certificates directly; they're kept offline and sign intermediates, which do the day-to-day signing. So your certificate's trust path is leaf, then intermediate, then root.

During the handshake, the client verifies each signature up the chain until it reaches a root in its own trust store. Reach one: trusted. Run out of links: rejected.

The operational catch: the server is responsible for sending the intermediates. The client only holds roots, so a server that sends just its leaf certificate leaves a gap in the chain. This is exactly the works in the Chrome browser, fails in curl mystery from the opening, browsers cache intermediates from other sites and can even fetch missing ones, while curl, Python, and most libraries verify strictly with what they're given. Same certificate, different verifiers, different verdicts. The fix is always configuration: serve the full chain (the fullchain dot pem that Let's Encrypt tooling generates, never just cert dot pem).

A warning: Different clients, different trust stores.

Trust isn't a property of the certificate, it's a property of each client's trust store. A minimal container image with no ca-certificates package trusts nothing and fails every TLS connection; an old base image may be missing newer roots. When one environment rejects a cert that others accept, compare trust stores before blaming the server.

## Self-Signed Certificates: Trust Without a Chain.

A self-signed certificate is its own issuer: a chain of length one, anchored nowhere. The crypto is exactly as strong as a CA-signed cert; what's missing is any reason for a stranger to believe it. Clients reject it because there's no path into their trust store.

Treat self-signed certificates as a historical artifact, not an option. The old advice (self-signed is fine internally) hasn't survived the modern threat landscape, where attackers, increasingly automated ones, win by chaining small weaknesses together: a fleet that tolerates unverifiable certificates is a fleet that can't tell an impostor from a service, and one that trains its scripts and people to skip verification. Internal infrastructure that needs TLS deserves a private CA: certificates signed by a root you control and distribute to trust stores, giving you real chains, short lifetimes, and automated issuance. That's how internal mTLS works at scale, and the tooling has made it nearly free.

The reflexive curl dash K or verify equals False deserves the same verdict, harder: it doesn't work around the trust problem, it turns off the only check standing between you and connecting to an impostor. In scripts that ship to production, treat dash K as a bug.

For a public app, a chain-anchored certificate is free: Let's Encrypt issues one after verifying you control the domain (over HTTP, or with a DNS TXT record), and automated renewal means no human ever tracks the dates.

## Revocation, Transparency, and CAA.

Three more mechanisms surround the public chain, and each one surfaces in production:

Revocation lets a CA withdraw a certificate before it expires, for example after a private key leaks. Clients learn about it from a certificate revocation list (CRL) the CA publishes, or from the older Online Certificate Status Protocol (OCSP). Let's Encrypt shut its OCSP service down on 6 August 2025 and publishes CRLs only. Clients check revocation unevenly, which is one reason the industry is shrinking certificate lifetimes instead: a certificate that expires within weeks rarely needs revoking.

Certificate Transparency (CT) records every publicly trusted certificate in append-only public logs, and the major browsers reject a certificate that carries no proof of logging. The logs are searchable, so a domain owner can list every certificate ever issued for their names (crt.sh is a common search front end). An entry you didn't request is a security incident.

CAA records (Certification Authority Authorization) are DNS records naming the CAs allowed to issue for a domain, and every CA must check them before issuing. example dot com. CAA 0 issue letsencrypt dot org stops any other CA from issuing for it.

## Seeing the Chain Yourself.

openssl s client shows the handshake from the client's chair: what the server presented, and whether verification passed. These commands are read-only and safe to run against any endpoint:

-showcerts prints every certificate the server sent; the s or i lines are each one's subject and issuer. Read the chain here: cert 0 (the leaf) is issued by the same name that cert 1 carries as its subject, link by link toward a root. This chain has a third link: Root YR is a newer Let's Encrypt root, sent here cross-signed by the older ISRG Root X1, so a client whose trust store predates Root YR still reaches a root it holds. (This is Let's Encrypt's default chain as of late 2026; its certificates page lists the current hierarchy.) If the list stops before a trust-store root, the server isn't sending its intermediates.

The verdict after openssl verifies the chain against the local trust store. 0 ok means trusted; anything else names the failing step: unable to verify the first certificate (the server sent its leaf without the intermediate), unable to get local issuer certificate (a chain that doesn't reach any root in the trust store), certificate has expired, self-signed certificate.

Connecting by IP sends no hostname, so -servername supplies the SNI name by hand. openssl sends SNI automatically when -connect names a host, but testing one backend behind a load balancer by its IP needs the flag, or the server may answer with the wrong certificate or none.

For a public endpoint, SSL Labs runs this analysis exhaustively (chain completeness included), and badssl.com hosts deliberately broken examples of everything in this article, so you can see each failure mode on demand.

## Why This Matters for Platform Work.

Each piece of the verification maps to a habit worth keeping on call:

TLS errors name their failing step, once you know the steps. Expired, hostname mismatch, unknown issuer, incomplete chain: each maps to one check in the handshake's verification. Read the error as a pointer into the chain, not as generic breakage. Works here, fails there is a verifier difference, not a server flake. Different trust stores, different strictness about intermediates. Compare what each client trusts before restarting anything.

Certificates are public; private keys are the secret. The handshake only proves identity because the server demonstrates possession of the private key matching the cert. Guard keys accordingly: a leaked cert is a shrug, a leaked key is an incident, and the response is to revoke the certificate and issue a new one under a new key.

## Common Scenarios.

Three failures account for most TLS tickets, and each has a one-command diagnosis:

Works in the browser, fails in curl.

The server is sending only its leaf certificate. Browsers paper over the missing intermediate (cached or fetched on the fly); strict clients verify only what arrives and fail with unable to get local issuer certificate (openssl adds unable to verify the first certificate). Confirm with openssl s client -showcerts (the chain stops short), and configure the server to serve the full chain.

Hostname mismatch on a healthy cert.

SSL no alternative certificate subject name matches means the name the client used isn't in the SAN list, often a wildcard surprise (star.example dot com doesn't cover the apex or a second level) or a client reaching the server by an alias or IP the cert never claimed. Fix the SAN list or the name the client uses; nothing is broken.

Valid cert rejected on one machine only.

One host reports certificate is not yet valid or expired while everyone else connects fine. Check that machine's clock: certificate validity is compared against local time, and a drifted virtual machine (VM), container, or embedded device rejects perfectly good certs. A freshly issued certificate is only minutes old, so a clock running behind rejects it as not yet valid, and short lifetimes mean fresh certificates arrive more often.

## Key Takeaways.

Handshake: Negotiate, then present certificate, then verify, then exchange keys, then switch to fast symmetric encryption.

Certificate: A signed binding of hostnames (SAN) to a public key; public by design.

Private key: The actual secret; possession of it is what the handshake proves.

Chain of trust: Leaf to intermediate to root, verified against the client's trust store.

Full chain serving: Servers must send intermediates; omitting them breaks strict clients only.

Wildcard SANs: star.example dot com covers one label: not the apex, not deeper subdomains.

dash K or verify equals False: Disables the impostor check entirely; a bug in anything bound for production.

The handshake earns encryption; the chain of trust earns belief. Every TLS failure is one of a half-dozen verification steps saying no, and each one has a name, a command that reveals it, and a fix that isn't dash K. That's the opening puzzle solved: the browser held an intermediate the script never received.
