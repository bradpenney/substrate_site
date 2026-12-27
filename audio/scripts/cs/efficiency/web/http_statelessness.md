---
title: "Why HTTP APIs Forget You: Statelessness Explained"
---

Substrate. Computer Science, Web, APIs and Security. Why HTTP APIs Forget You: Statelessness Explained.

[pause 1]

Every API request has to re-introduce itself, a cost so routine that most API work absorbs it without naming it. The token gets attached again. The user ID gets passed again. The filters get re-sent again. It looks redundant: surely the server remembers the request from two seconds ago?

It doesn't. By design, the server forgets the client the instant it answers. That property is called statelessness, and it's one of the load-bearing decisions behind how the web scales. It also settles a whole category of where does this data live? questions that make API design feel muddy.

This follows directly from the request or response lifecycle: if each request is an independent round trip, what, if anything, survives between them? This page defines statelessness, shows what it buys and what it costs, compares the two ways of rebuilding memory (sessions and tokens), and separates conversational state from stored data.

## What Stateless Actually Means.

A stateless protocol is one where each request contains everything the server needs to handle it, and the server keeps no memory of previous requests.

Every request starts from zero. The server reads it, does the work, sends a response, and discards all knowledge of the client. The next request, even from the same client one millisecond later, arrives at a server with total amnesia.

HTTP, the protocol almost every web API rides on, is stateless (RFC 9110 defines it that way), and that single property shapes everything built above it. Cookies, specified separately in RFC 6265, are the standard mechanism layered on top to carry state across requests.

## Where You Might Have Seen This.

API clients attach the same Authorization Bearer token header to every call to the same API. That isn't redundancy: it compensates for a server that genuinely doesn't remember the previous request.

## Why Would Anyone Design It to Forget?

Forgetting sounds like a downgrade, but it's what lets the modern web scale. Three payoffs:

It scales horizontally.

If the server remembers nothing, then any server can handle any request. You can run 50 identical copies behind a load balancer, and it doesn't matter which one a request lands on. No request belongs to a particular machine.

It survives restarts.

Because nothing important lives in a server's memory between requests, you can kill and replace a server mid-traffic. The next request just goes elsewhere. This is what makes rolling deploys and autoscaling safe.

It's simpler to reason about.

Each request is self-contained, so you can replay it, log it, cache it, or debug it in isolation. There's no hidden session memory silently changing the outcome.

A tip: The trade-off in one line.

Statelessness moves the burden of memory from the server to the request. The server forgets, so the request must remember: it has to carry its own context every time.

## The Cost: Every Request Re-Proves Itself.

If the server forgets who the client is, being logged in can't be something the server remembers. It has to be something the client proves again on every request, so authentication shows up on every call (the topic of authentication versus authorization).

Consider logging in:

The client sends POST slash login with a username and password. The server verifies them and responds 200 OK. The client then sends GET slash orders.

By step 3, the server has completely forgotten step 1. So how does it know you're allowed to see orders? Something from step 2 must travel with the request in step 3. That something is the heart of web sessions, and there are two classic ways to provide it.

## Rebuilding Memory: Sessions versus Tokens.

Both approaches solve the same problem, carrying proof of identity on every request, but they store the memory in opposite places. It's a genuine design fork, so it's worth seeing them side by side. (The security mechanics are covered in depth in authentication versus authorization; here we focus on where the state lives.)

There are two to cover here: Server-Side Sessions and Self-Contained Tokens.

First: Server-Side Sessions.

The server does keep memory after all, but in a shared store (a database or cache), not in the server process. On login it creates a session record and hands the client a small opaque session ID, usually in a cookie set with three attributes that matter: Http Only (page scripts can't read it), Secure (sent only over HTTPS), and Same Site equals Lax or Strict (not sent on most cross-site requests, which blunts cross-site request forgery).

The server remembers you, in a store every server can read.

The memory lives: server-side, in a shared store. The client carries: a meaningless ID, like a coat-check ticket. Trade-off: easy to revoke (delete the record), but every request costs a lookup in the shared store.

Second: Self-Contained Tokens.

The server keeps no per-user memory. On login it hands the client a signed token (often a JSON Web Token, JWT) that contains the user's identity and is cryptographically signed so it can't be forged. The signature is either a keyed hash with a shared secret (HMAC) or, as in the figure, a public-key signature that any server can check with the issuer's public key.

The client carries proof of who it is, and any server can check it without asking anyone.

The memory lives: in the token itself, held by the client. The client carries: the actual proof, like a signed passport. Trade-off: no lookup needed (fast, truly stateless), but hard to revoke before it expires.

Where a browser keeps the token matters. local Storage is readable by every script on the page, so a single cross-site scripting (XSS) bug can steal it; the OWASP HTML5 Security Cheat Sheet advises against storing session identifiers there. An Http Only cookie or the page's memory is safer. The usual answer to the revocation problem is to keep access tokens short-lived (minutes) and pair them with a longer-lived refresh token, which the client exchanges for a new access token and which the server can revoke centrally.

The deep symmetry: sessions keep the state on the server and give the client a pointer; tokens keep the state in the request and give the server a way to verify it. Statelessness is preserved either way, because the server process still starts each request from zero.

A tip: The fine print on stateless tokens.

Two practical caveats sit behind no lookup. First, to verify a public-key signature a server needs the issuer's public key, which it fetches once and caches from a standard JWKS (JSON Web Key Set) endpoint. Second, no lookup only covers verifying identity; revoking a token before it expires (a logout, a compromised account) requires either a central blocklist check, usually in something fast like Redis, or waiting out a short expiry. Both bring back a little of the state tokens were meant to avoid.

## A Note on Stateless versus Stateful Data.

A frequent confusion: If APIs are stateless, how does my bank remember my balance? Statelessness is about the protocol's memory of the conversation, not about whether data persists. The balance lives in a database: durable application state, supposed to persist. What's stateless is the request handling: the server doesn't remember that the same user asked about the balance 10 seconds ago. Every request re-establishes who you are, then reads the durable data fresh.

Here is how Conversational state and Application data compare, point by point.

Example: for Conversational state, This client is logged in as Alice; for Application data, Alice's account balance.

Where it lives: for Conversational state, In the request (token) or shared store (session); for Application data, In the database.

HTTP's stance: for Conversational state, Forgotten between requests (stateless); for Application data, Untouched by HTTP; persists normally.

## Why This Matters for Production Code.

Statelessness decides three things in production:

It dictates the scaling story. Stashing logged-in user in a single server's local memory breaks statelessness: that user is now stuck to that one server, and a restart logs them out. Keep session state in a shared store or in tokens, and any server can serve any request. It explains it works on one server but not behind the load balancer. A classic bug: login works in development (one server) but randomly fails in production (many servers) because session state was kept in local memory and the load balancer routed the next request to a different machine. Sticky sessions (session affinity, where the load balancer pins each client to one server) hide the bug and are a stopgap: a restart or scale-down still logs those users out, and load spreads unevenly. The fix is shared or self-contained state.

It frames the revocation problem. How do I log someone out immediately? is easy with sessions (delete the record) and genuinely hard with self-contained tokens (a signature can't be withdrawn before the token expires). Knowing this before choosing saves a painful retrofit.

A tip: Where this shows up: Kubernetes.

Statelessness is the assumption Kubernetes is built around for ordinary workloads. It treats app instances as disposable Pods it can kill and reschedule at will, with a Service load-balancing requests across the interchangeable replicas. That works because no request belongs to a particular instance: if a Pod vanishes mid-traffic, the next request simply lands on another.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

Stateless: Each request is self-contained; the server keeps no memory of prior requests.

Why: Any server can handle any request, then horizontal scaling and restart resilience.

The cost: Identity must be re-proven on every request (hence tokens or cookies everywhere).

Sessions: State on the server (shared store); client holds an opaque ID; easy to revoke.

Tokens: State in the request (signed token); no server lookup; hard to revoke early.

State is not data: Statelessness is about conversation memory, not durable database data.

Statelessness is the quiet decision that lets the web scale to billions of requests: forget everyone, and any server can serve anyone. The price is that remembering becomes the request's job, which is why every call carries its own proof of identity. Deciding early where that memory lives prevents a whole class of works on one server production mysteries.
