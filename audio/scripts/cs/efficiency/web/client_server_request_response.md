---
title: "Client and Server: The Request/Response Lifecycle"
---

Substrate. Computer Science, Web, APIs and Security. Client and Server: The Request or Response Lifecycle.

[pause 1]

Your code sends a request and, a few milliseconds later, JSON comes back. You can ignore what happened in between until you have to design it. Then you need to know what runs where, and whether the front end or the back end is responsible for each part.

The easiest way to see it is to follow one request from start to finish and name everything it touches. This article defines the two roles, traces one request end to end, covers three cases where the split isn't obvious, and shows the same request in six languages.

This builds on the idea that an API is a contract. Here you see that contract in use.

## The Only Two Roles That Exist.

Every web interaction, no matter how complex, is built from two roles:

The client: whoever initiates the request. It asks for something. The server: whoever listens for requests and responds. It answers.

That's the whole model. The subtlety is that client and server are roles, not machines, and a single program can play both at different moments.

A tip: Client and server are roles.

Front end and back end are not the same axis as client and server. The front end is almost always a client. But your back end is also a client whenever it calls another service. The role is defined by who initiates this particular request, not by where the code lives.

## Where You Might Have Seen This.

A browser is a client when it loads a page; a back-end service becomes a client the moment it calls a payments API. Same code, different role, depending on who started the conversation.

## A Single Request, Traced End to End.

Follow one real interaction: a user clicks View Order in a web app. Here's every actor the request touches.

In the figure: One request traced across four actors: the browser, your API, the database and a payments service. 1, the browser sends GET slash orders slash 88 to your API, which authenticates and authorizes it: your API is the server to the browser. 2 and 3, your API queries the database for order 88 and gets the row. 4 and 5, your API calls GET slash charges slash xyz on the payments service and gets the charge status: now your API is the client. 6, your API answers the browser with 200 OK and JSON, and the browser renders the order.

Walk through it:

The browser (a client) initiates. It sends GET slash orders slash 88 across the network. From this moment that request just waits for its answer. Your API (a server) receives. It checks who is asking (authentication) and whether they're allowed (authorization), then does the work, starting with a query for order 88. That query is itself a client server exchange: the API is the database's client, speaking the database's own protocol.

Your API becomes a client again. To enrich the response it calls the payments service. For that request, your back end is the client and payments is the server. Your API (server again) responds to the browser with 200 OK and a JSON body. The browser renders. The round trip is over, though the connection usually stays open for the next request (HTTP/1.1 keep-alive; HTTP/2 and HTTP/3 also carry many requests at once over one connection).

Before step 1 can even start, the browser does setup work the first time it talks to a server: a DNS lookup to find the IP address, a TCP handshake to open a connection, and a TLS handshake to encrypt it (HTTP/3 replaces TCP with QUIC, which combines the transport and TLS handshakes). That setup is why the first request to a new host is slower than the rest; From URL to Endpoint covers it.

Each arrow is one request or response pair, and the labels client and server apply per arrow, not per box.

## Why the Front-End or Back-End Split Feels Muddy.

The confusion almost always comes from three real overlaps, and naming them dissolves them.

There are three to cover here.

First: 'The front end has logic too'.

Modern front ends (React, Vue) run real code in the browser: validation, routing, state. So it feels like a back end. But that code is still running on the client, on the user's machine, where the user can read and modify all of it. That single fact is why front-end checks are never security: anything the client enforces, the client can bypass. The server must re-check everything. The front end's job is experience; the back end's job is truth.

Next: 'The back end calls other back ends'.

Your service calls payments, which calls a bank, which calls a fraud system. Each hop is a fresh client server pair. The back end is really a chain of servers, each acting as a client to the next, so trace it one arrow at a time.

Last: 'Who holds the data?'.

The muddiness peaks around state. Where does the logged-in user live? Where does the shopping cart live? The answer drives the whole design, and it's subtle enough that statelessness gets its own article. By default the server remembers nothing between requests, so the client must re-send whatever context the server needs.

## The Same Request in Code.

The lifecycle is identical whatever language the client is written in, because they all speak the same contract over the same protocol. Here's the client side of one request:

The page has this in Python, JavaScript, Go, Rust, Java, and C plus plus. Here is the Python version.

Note one. This line initiates: the program is now the client, and blocks until the server answers or the 10-second timeout expires (without timeout, requests would wait forever).

Note two. The token is how the server will know who's asking: context the client must supply.

Note three. The status code is the contract's headline: did it work?

Note four. The body is the payload the contract promised.

What's identical across every one of them: initiate, wait, read the status, read the body. That sameness is the contract doing its job.

Danger: Here be dragons: never commit secrets.

The Bearer abc123 above is a placeholder. Never hardcode a real token, API key, password, or secret into source you commit: once it lands in Git history it should be treated as public, and rewriting history won't save it after a push, because clones, forks, and caches keep copies. A secret that was ever committed must be rotated: revoked and replaced with a new one. The prevention is the same in every language: read credentials from environment variables or a secrets manager at runtime, and keep them out of the repo entirely.

The secret is supplied by the runtime, never written in code or checked into Git.

For the full treatment (dot env files, environment variables, and secrets stores in real Python code), see Managing Credentials in Python Automation Scripts.

## Why This Matters for Production Code.

Tracing requests this way answers three production questions:

It tells you where to put security. Truth lives on the server because the client is untrusted. Validation, authorization, price calculation: server side, every time. The front end may also validate for a nicer experience, but it is never the gate. It tells you where latency comes from. Each arrow is a network round trip. A page that feels slow is often a back end acting as a client to five other services in series. Seeing the chain tells you what to parallelize or cache.

It tells you what can fail. Every arrow can time out or error independently. The order service is down might really mean the payments service your order service depends on is down. Tracing the lifecycle is the first step of every incident.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

Client: Whoever initiates a request, defined per request rather than per machine.

Server: Whoever listens and responds.

Roles flip: Your back end becomes a client whenever it calls another service.

Front end equals client: Runs on the user's machine; fully visible and modifiable by the user.

Server holds truth: The client is untrusted, so the server must re-verify everything.

Each arrow equals one round trip: Latency and failure accumulate per hop in the chain.

The front-end or back-end boundary is the point where the client stops and the server starts, redrawn for every single request. Learn to trace one request, name each actor as it initiates or responds, and remember that the client is never trusted. Do that, and the muddiest part of API design becomes the clearest.
