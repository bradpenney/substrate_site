---
title: "Load Balancer Basics: One Address, Many Healthy Servers"
---

Substrate. Networking, Reaching a Server. Load Balancer Basics: One Address, Many Healthy Servers.

[pause 1]

One request in three fails. Refresh, fine. Refresh, fine. Refresh, error page. Your app runs on three servers behind a load balancer, one of them is quietly broken, and the load balancer is still cheerfully sending it every third request. Nothing in your logs explains it, because the failing server isn't writing logs at all.

This article is about the machine in front of your machines, and it's organized around the one idea that makes every load balancer legible: a load balancer is two decisions, repeated forever: who's healthy, and who's next. We'll establish what the machine is and which of two very different kinds you're looking at, then take each decision apart. Hold onto the broken-server incident above; by the end, you'll know exactly which decision failed and why.

## One Address, Many Servers.

DNS hands out one answer: a name resolves to an IP address. But a single server has a ceiling: one machine can only take so much traffic, and when it dies, everything dies with it. The moment you run a second server, you have a problem DNS can't cleanly solve: one public address has to fan out to many private machines.

A load balancer is the machine that owns that public address. Clients connect to it; it forwards each connection or request to one of the backend servers, and it stops forwarding to backends that fail. That's the two-decision loop in its natural habitat:

Who's healthy? Notice a dead backend and route around it, in seconds, without anyone updating anything. Who's next? Spread the traffic so no backend drowns while others idle.

In the figure: A load balancer owns one public IP that clients connect to. It spreads traffic across backends 10.0.1.10 and 10.0.1.11, both healthy. Backend 10.0.1.12 is failing its health check and is removed from rotation. Who's healthy and who's next are the same two decisions on every request.

A tip: Why not just put every server's IP in DNS?

You can: it's called DNS round-robin, and resolvers will rotate through the answers. But remember how DNS caching works: once a client caches a dead server's IP, it keeps using it until the TTL expires. There's no health checking and no fast failover; a removed record lingers in caches for minutes or hours. A load balancer reacts to a dead backend in seconds, behind an address that never changes. DNS gets clients to the front door; the load balancer handles everything after it.

In practice you rarely rack-mount this machine yourself. It's a managed cloud load balancer (Amazon Web Services' Elastic Load Balancing, Google Cloud Load Balancing), a software proxy you run (HAProxy, Traefik, NGINX), or something an orchestrator like Kubernetes provisions for you. But before you can reason about any of them (or make sense of a cloud pricing page), you have to know which of two very different machines is wearing the name.

## Two Kinds of Load Balancer: L4 versus L7.

Start with a fact the name does its best to hide: load balancer names two kinds of machine. The industry sells them as distinct products and runs them in distinct modes: AWS offers a Network Load Balancer and an Application Load Balancer as separate services, HAProxy runs in either tcp mode or http mode, and clouds price and deploy them differently. Pick the wrong kind, and features you assumed every load balancer has (routing by URL path, cookie-based stickiness) simply don't exist on the box you bought.

What splits them is how deep into the traffic each one looks. Network traffic is built in layers, like a letter inside an envelope: the transport layer (Layer 4, TCP or UDP: the Transmission Control Protocol or User Datagram Protocol) is the envelope, carrying just addresses, ports, and the connection itself, with no idea what's being said. The application layer (Layer 7, HTTP for the web) is the letter inside: URLs, headers, cookies, the actual request. (The numbering comes from the classic Open Systems Interconnection (OSI) model of the network stack; 4 and 7 are the two layers you'll hear named in daily work.)

An L4 load balancer reads only the envelope; an L7 load balancer opens it and reads the letter. That single design choice decides everything each can and cannot do:

Sees: Layer 4 (transport), IPs, ports, TCP UDP connections; Layer 7 (application), Full HTTP requests: paths, headers, cookies, methods.

Balances: Layer 4 (transport), Connections: every packet of a connection goes to the same backend; Layer 7 (application), Individual requests: two requests on one connection can go to different backends.

Can route on: Layer 4 (transport), Destination port, source IP; Layer 7 (application), Host header, URL path, cookies, anything in the request.

TLS: Layer 4 (transport), Usually passes encrypted traffic through untouched; Layer 7 (application), Usually terminates TLS so it can read the request.

Speed: Layer 4 (transport), Faster; it's moving packets, not parsing HTTP; Layer 7 (application), Slower per request, vastly more capable.

Client IP at the backend: Layer 4 (transport), Lost when the balancer proxies the connection, unless it passes the address through or adds a PROXY protocol header; Layer 7 (application), Added as an X-Forwarded-For (or standard Forwarded) header.

Examples: Layer 4 (transport), AWS Network Load Balancer (NLB), HAProxy in TCP mode, the kernel's IP Virtual Server (IPVS); Layer 7 (application), AWS Application Load Balancer (ALB), Traefik, NGINX, HAProxy in HTTP mode.

The rule of thumb: L4 moves connections; L7 understands requests. Balancing PostgreSQL or raw TCP? That's L4: there's no HTTP to inspect. Sending slash api to one pool and slash static to another, or routing by hostname? That requires reading the request, so it's L7.

An L7 load balancer is a reverse proxy: the front-door pattern you may already know, viewed through its traffic-distribution job. And the two layers routinely stack in real systems (in Kubernetes, an L4 balancer gets traffic to the cluster while an L7 router dispatches it inside), so knowing which layer you're debugging is half the diagnosis.

The client-IP row matters the first time someone asks the logs who sent a request. Behind a proxy, the backend's TCP peer is the balancer, so its logs show the balancer's address for every request. An L7 balancer appends the real client to X-Forwarded-For; an L4 balancer that proxies connections can prepend a small PROXY protocol header carrying it instead, which the backend must be configured to expect (a backend not expecting it reads the header as garbage). Trust either one only when it was set by your own balancer: any client can send an X-Forwarded-For header of its own.

Whichever kind fronts your app, though, its day job is the same two-decision loop, and everything from here on is those two decisions, taken apart one at a time.

## Decision One, Who's Healthy: Health Checks.

This is the decision that failed in the opening incident, and it rests entirely on health checks: the load balancer probes each backend on an interval, and backends that fail get pulled from rotation until they pass again.

The design question is how deep the probe goes, and both extremes hurt:

Too shallow: is the TCP port open? A process can accept connections while returning errors on every real request. That's the opening incident solved: the broken server still had its port open, so a shallow check kept it in rotation, and round-robin dutifully sent it every third request. Port-open checks tell you the process exists, not that it works.

Reasonable: an HTTP probe of a dedicated endpoint (slash health, slash readyz) that returns 200 when this process can actually serve: it's warmed up, its config is loaded, and its own threads aren't wedged. It deliberately leaves out dependencies that every backend shares. Too deep: a health check that exercises the shared database on every probe. Now a brief database hiccup fails every backend's health check simultaneously, the balancer pulls all of them, and a 2-second blip becomes a full outage: no healthy targets. Your health check just amplified a wobble into a 503 from proxies such as HAProxy, Traefik, and Envoy. (AWS's balancers fail open instead: with every target unhealthy they send traffic to all of them, so the same mistake shows up as errors from the app rather than from the balancer.)

Curl dash V 10 dot 0 dot 1 dot 12 port 8080 slash health. Probe a backend directly, from inside the network, using the same path the balancer probes. This shows what the balancer sees, bypassing it entirely.

Curl dash capital I api dot example dot com. Then compare with the response through the public address. When these two disagree, the story is in the balancer: rotation state, health-check config, or timeouts.

The failure mode worth memorizing: all targets healthy plus failing users means the health check is testing the wrong thing. The check passes, the real requests don't, and the dashboard gaslights you. Reading what the probe actually requests (path, expected status, interval, failure threshold) is step one of any load balancer incident.

## Taking a Backend Out Gracefully.

Health checks handle backends that fail; deploys remove backends on purpose, and that needs its own care. Connection draining (AWS calls it the deregistration delay, 300 seconds by default) stops sending new requests to a backend while letting its in-flight requests finish, and only then removes it. Without it, every deploy cuts off whatever requests were mid-flight, and users see a burst of 502s at each rollout. Set the drain window longer than your slowest normal request, and have the app stop accepting new work on shutdown rather than exiting immediately.

## Decision Two, Who's Next: Algorithms.

Decision one produced a healthy set. Now, for every incoming connection (L4) or request (L7), the balancer picks one member of that set using an algorithm:

Round robin: How it picks, Each backend in turn, 1-2-3-1-2-3; Reach for it when, Requests are short and uniform: the default, and usually fine.

Weighted round robin: How it picks, In turn, but bigger servers get more turns; Reach for it when, Backends have unequal capacity (mixed instance sizes, canary getting 5 percent).

Least connections: How it picks, Whoever has the fewest open connections; Reach for it when, Request durations vary a lot: uploads, reports, long polls.

IP hash: How it picks, Same client IP to same backend, deterministically; Reach for it when, You need affinity without cookies (see below).

Round robin's weakness is that it counts requests, not work: if one backend gets stuck chewing on slow requests, round robin keeps feeding it at the same rate anyway. Least connections uses open-connection count as a live proxy for who's busiest, which is why it wins when request cost is uneven.

## Sticky Sessions: Convenient, and a Trap.

One application habit quietly sabotages the who's-next decision: keeping session state in server memory. Log in on backend 2, and only backend 2 knows you, so now the balancer can't freely pick, and sticky sessions (session affinity) formalize the constraint: send each client back to their backend, via a cookie (L7) or IP hash (L4).

It works, but you pay twice. Load skews: a handful of heavy clients pinned to one backend can drive it to 90 percent while its neighbors idle, and the balancer can't rebalance them, because that's the whole point of stickiness. And failover hurts: when a backend dies, every session pinned to it evaporates. The durable fix is statelessness, not better stickiness: keep session state out of server memory (in a shared store), and any backend can serve any request. Stateless backends are also exactly what lets an orchestrator treat your app's replicas as interchangeable.

## Why This Matters for Platform Work.

The two decisions also tell you where to spend attention:

Most load balancer work is health-check work. An algorithm gets chosen once and rarely revisited, but probe paths, thresholds, drain windows, and timeouts get tuned constantly, and most load-balancer-shaped incidents trace back to a probe that's too shallow, too deep, or too slow to react.

L4 versus L7 is load-bearing vocabulary. Cloud pricing pages, Kubernetes docs, and architecture reviews all assume you know which layer is being discussed. Can we route on the path? is a one-word answer once you know the layer. The balancer is where is it us or them? gets answered. Probing a backend directly and comparing with the public address splits every incident into backend problem or balancer problem in two commands.

## Common Scenarios.

Each symptom points at one of the two decisions:

'Every third request fails'.

A rotation is including a broken backend: round robin plus one dead server out of three produces exactly this rhythm. The health check is passing on a backend that can't serve (usually a port-open check on a wedged process). Probe each backend directly on the health-check path; the fix is a deeper probe, not a restart loop.

'One backend at 90 percent, four idle'.

Traffic is being pinned, not distributed. Sticky sessions (or IP hash behind a corporate network address translation (NAT) gateway, where thousands of users share one source IP) are concentrating clients onto one backend. Check for affinity cookies and hash-based algorithms before blaming the backend.

'Everything is 503, all at once'.

503 from a proxy-style balancer means no healthy targets: every backend is out of rotation simultaneously. (On AWS, an Application Load Balancer returns 503 only when the target group has no registered targets; with every target unhealthy it fails open instead.) Either a deploy really did take them all down, or (subtler) a shared dependency hiccuped and an over-deep health check failed the whole fleet in one probe interval. If the backends look fine but the balancer disagrees, read the health-check config first. For decoding the rest of the 5xx family the front door returns, see Reverse Proxies and API Gateways.

## Key Takeaways.

One address, many servers: The balancer owns the public IP; backends stay private and interchangeable.

The two decisions: Who's healthy (health checks) and who's next (algorithms), repeated forever.

DNS round-robin is not LB: Caches serve dead IPs until the TTL expires; balancers react in seconds.

Two kinds of LB: L4 and L7 are different machines: L4 moves connections; L7 reads requests and routes on path or host or cookie.

Health check depth: Too shallow keeps broken backends in; too deep ejects the whole fleet at once.

Connection draining: Removing a backend on purpose lets in-flight requests finish first.

Client IP: Reaches the backend in X-Forwarded-For (L7) or a PROXY protocol header (L4), trusted only from your own balancer.

Least connections: The algorithm for long or uneven requests; round robin for short, uniform ones.

Sticky sessions: Affinity trades load skew and painful failover for in-memory session state.

Two decisions, repeated forever, and each one can be made, tuned, and broken: probes too shallow or too deep for who's healthy, algorithms and stickiness for who's next, and the L4/L7 split deciding what the machine can even see. That frame is portable: wherever you meet a load balancer (a cloud console, an HAProxy config, the machinery an orchestrator builds for you), start by asking which kind it is, then interrogate its two decisions.
