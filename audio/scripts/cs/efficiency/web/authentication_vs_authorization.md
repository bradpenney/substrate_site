---
title: "Authentication vs Authorization in APIs, Clearly"
---

Substrate. Computer Science, Web, APIs and Security. Authentication versus Authorization in APIs, Clearly.

[pause 1]

Configuring auth is routine work: pasting API keys, generating bearer tokens, wiring up OAuth in a client. What stays muddy is the layer underneath: where in the flow each check happens, why two different things both get called auth, and what secure an endpoint is actually deciding.

It comes apart cleanly as two distinct questions, asked in order, on every request:

Authentication: who is this? (Can the caller prove an identity?) Authorization: what may they do? (Given that identity, is this request allowed?)

They sound similar and get abbreviated to the same auth, which is exactly why they blur. Kept separate, securing an API becomes a clear two-step decision. This page builds the distinction with an analogy, covers the credentials that answer the first question and the models that answer the second, shows where each check physically runs, and ends with the failure mode behind the most common API breach.

This rests on two earlier ideas: statelessness (why identity must travel on every request) and the request anatomy (the Authorization header it travels in).

## The Distinction in One Analogy.

An office building makes the split concrete:

Authentication is the badge scan at the front door. It proves the visitor is who they claim to be. Either the badge is valid or it isn't. Authorization is which doors the badge opens once inside. A verified employee still can't open the server room or the finance office.

Authentication happens first and is about identity. Authorization happens second and is about permission. A caller can pass one and fail the other: a valid badge (authenticated) that won't open the server room (not authorized).

These two outcomes map onto two status codes:

401 Unauthorized to authentication failed: the server doesn't know who this is. (Misnamed; it really means unauthenticated.) 403 Forbidden to authentication succeeded, authorization failed: the server knows exactly who this is, and the answer is no.

## Where You Might Have Seen This.

When an API returns 401, a fresh token usually fixes it: that's an authentication problem. When it returns 403 however valid the token is, the caller lacks permission, a different problem entirely, and a new token won't help.

## Authentication: Three Ways to Prove Identity.

Because HTTP is stateless, the proof of identity must ride on every request, usually in the Authorization header or a cookie. Three common credentials, from simplest to richest:

API Keys.

A single long secret string identifying the caller (usually an app or service, not a human).

Authorization Bearer sk live a1b2c3.

Simple to issue and use. But it's a static password: if it leaks, it's fully usable until rotated, and by itself it carries no expiry or fine-grained identity. (Some APIs take keys in their own header, such as X-API-Key, instead of Authorization.)

Session IDs.

An opaque ID in a cookie pointing to a session record the server stored at login.

Cookie session equals 9f2b.

The server looks it up to learn who the caller is. Easy to revoke (delete the record); the classic choice for browser-based apps. Because browsers attach cookies automatically, cookie-based sessions need protection against cross-site request forgery (CSRF), where another site triggers a request that carries the user's cookie: Same Site cookies plus an anti-CSRF token, per the OWASP CSRF Prevention Cheat Sheet.

Signed Tokens (JWT).

A self-contained, cryptographically signed JSON Web Token that carries the identity (and often permissions) inside it, plus an expiry time (exp).

Authorization Bearer ey Jhb Gc.

No server lookup needed: the signature proves authenticity. Fast and scalable, but hard to revoke before expiry, which is why access tokens are kept short-lived (minutes to an hour) and renewed with a refresh token.

The session-versus-token trade-off (where the state lives, how revocation works) is the same one from statelessness; here the point is that each is, at its core, a way to answer who is this? on a stateless protocol.

All three are what the client presents after logging in. The login itself is where a human proves identity, and a password alone is the weakest form of that proof. Multi-factor authentication (MFA) adds a second factor, such as a one-time code or a hardware key, and passkeys replace the password with a public-key credential stored on the user's device: the server holds only the public key, and the private key never leaves the device, so there is nothing to phish or leak from a database. The OWASP Authentication Cheat Sheet covers the login side in depth.

A tip: OAuth 2.0 and OpenID Connect sit on top of these.

OAuth 2.0 and OpenID Connect are orchestration layers that decide how a client safely obtains one of these credentials (typically a signed token) from an identity provider. Worth keeping straight: OAuth 2.0 is about authorization, obtaining an access token to call an API on a user's behalf, while OpenID Connect (OIDC) layers authentication on top, adding an ID token that proves who the user is. (They're constantly conflated; naming which is which is a reliable interview signal.) Either way, they're machinery for getting the credential, not a fourth kind of proof. However the token was obtained, the API receiving it still has to answer both questions: who is this, and may they do this?

## Authorization: The Check That Decides Yes or No.

Once the server knows who is calling, authorization decides whether this specific request is allowed. This is almost always the application's own logic, because only the application knows its rules:

Does this user own order 88, or are they trying to read someone else's? Is this user an admin, so they may delete other users? Has this account's plan paid for the feature being requested?

Two common models come up by name:

RBAC (Role-Based Access Control): permissions attach to roles (admin, editor, viewer), and users get roles. Admins may delete. Simple, and the default for most systems. ABAC (Attribute-Based Access Control): decisions use attributes of the user, resource, and context. A user may edit a document if they're in the same department and it's during business hours. More flexible, more complex.

The detail that prevents real breaches: authorization must check the relationship between this user and this resource, not just a generic role. Is the user logged in? is not authorization. Does this logged-in user own the order they're requesting? is.

## The Two Checks in Sequence.

Every protected request passes the two gates in order, and fails fast at whichever one stops it.

In the figure: A request with a credential passes two gates in order. Authentication asks who are you: with no or a bad credential it stops with 401 Unauthorized. Authorization asks may you do this: a known caller who is not allowed stops with 403 Forbidden. Past both gates, the server does the work and answers 200 or 201.

## Where Each Check Physically Happens.

This is the part that resolves the muddiness, and it's a real design decision:

Authentication is often offloaded to the edge. A reverse proxy or API gateway sitting in front of the app can verify a token's signature and reject bad credentials with 401 before traffic ever reaches application code. This centralizes credential checking and keeps invalid traffic out.

Authorization almost always stays in the application. The gateway can confirm this is a valid token for user 42, but only the application knows whether user 42 owns order 88. Business-rule permission checks live with the business logic.

So a typical request is authenticated at the gateway and authorized in the service. The split says where to put which check, and it prevents the worse mistake: assuming the gateway handled authorization when it only handled authentication.

A related form of offloading is a sidecar auth proxy, a small proxy deployed alongside a service that runs the credential checks (and sometimes coarse checks such as group membership) before requests reach the code; forevd is one example (the author contributes to it). Gateways, service meshes, and sidecars all overlap here, and in every variant the per-object, business-rule authorization still lives in the service.

## Sending and Checking a Credential.

The client side is uniform across languages: attach the credential to every request, and treat 401 and 403 differently.

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. The proof of identity rides on every call (statelessness demands it).

Note two. 401 to the who are you check failed.

Note three. 403 to identity was fine; the may you check failed.

## Why This Matters for Production Code.

The two-question model prevents three common production mistakes:

The top API risk is broken authorization, not authentication. The OWASP API Security Top 10 ranks Broken Object Level Authorization first: an authenticated user requests someone else's resource (GET slash orders slash 89 when they own 88), and the server returns it because it only checked logged in, not owns this. Authentication without per-object authorization is a wide-open door.

Never authorize on the client. A front end that hides admin buttons is UX, not security; the user controls the client and can forge the request. Authorization is a server decision, every time. (This is the untrusted-client principle from the lifecycle.) Right status code, right diagnosis. Returning 403 for a missing or expired token (it should be 401) sends clients to fix permissions when they need a new credential. The one deliberate exception: returning 404 instead of 403 for a resource the caller may not see is legitimate when even confirming that the resource exists would leak information (HTTP's own specification allows it, and code hosts do it for private repositories).

## Key Takeaways.

Authentication: Who is this? Proving identity; fails with 401.

Authorization: What may they do? Checking permission; fails with 403.

Order: Authenticate first, then authorize.

Credentials: API keys, session IDs, signed tokens: all answer who is this?

Stronger login: MFA and passkeys protect the moment a credential is issued.

Where checks live: AuthN can be offloaded to a gateway; authZ belongs in your app.

Top breach: Authenticated user accessing another user's object (missing per-object authZ).

Securing an endpoint is two questions, never one: who is this and what may they do. Authentication scans the badge; authorization decides which doors it opens, and the doors are checked by the service that owns them, on the server, on every request. Kept distinct and in order, the two questions turn how do I secure this? into a checklist.
