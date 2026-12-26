---
title: "From URL to Endpoint: How an API Gets Exposed"
---

Substrate. Networking, HTTP and Gateways. From URL to Endpoint: How an API Gets Exposed.

[pause 1]

Expose an endpoint so the billing team can hit it is a common request for an application programming interface (API), and the word expose is doing a lot of quiet work in that sentence: curling endpoints all day doesn't automatically answer it. Expose it where? To whom? What physically has to be true for api dot example dot com slash orders to reach the code behind it, and what stops the whole internet from reaching it too?

This is the article that turns expose an endpoint from a vague instruction into a concrete chain of things you can point at. We'll follow a single URL from the address bar to the line of code that answers it.

## The URL Is a Set of Instructions.

A URL isn't one thing: it's several routing instructions packed into one string. Pull api dot example dot com port 443 slash orders status equals open apart:

Scheme: Value, https; What it tells the client, Use HTTP (Hypertext Transfer Protocol) over TLS (Transport Layer Security), so the connection is encrypted; implies port 443 by default.

Host: Value, api dot example dot com; What it tells the client, Which machine (the hostname, or fully qualified domain name, FQDN); resolve this name to an Internet Protocol (IP) address.

Port: Value, 443; What it tells the client, Which door on that machine to knock on.

Path: Value, slash orders; What it tells the client, Which endpoint on the server to invoke.

Query: Value, status equals open; What it tells the client, Parameters for that endpoint.

Exposing an endpoint means making every one of these resolve to something real: a name that resolves to an IP, a machine reachable on a port, a process listening on that port, and code that handles that path. Break any link and the endpoint is down, and knowing the chain is how you diagnose which link broke.

## The Journey of One Request.

Here's what happens between pressing Enter and getting JSON (JavaScript Object Notation) back.

In the figure: The URL api dot example dot com port 443 slash orders status equals open read as four routing instructions, in the order they are used. 1, DNS resolves the host api dot example dot com to 203.0.113.10. 2, TCP connects to that IP on port 443. 3, TLS runs a handshake, because the scheme is https. 4, HTTP sends the request for the path slash orders status equals open. Then the listening process routes the path to a handler, which returns the response.

Each stage is a thing that can be misconfigured, and each maps to a specific debugging command.

## Stage 1: DNS Turns a Name Into an Address.

Computers don't connect to api dot example dot com: they connect to an IP address like 203 dot 0 dot 113 dot 10. The Domain Name System (DNS) is the lookup that translates one to the other. Exposing a name means creating a DNS record that points it at your server's IP.

Dig short api dot example dot com. dig short returns just the resolved IP: the fastest way to confirm a name points where you expect.

Nslookup api dot example dot com. nslookup is the cross-platform equivalent if dig isn't installed.

If dig returns nothing or the wrong IP, the endpoint will be unreachable no matter how healthy your server is: the client can't even find it. How DNS Actually Works covers the caching and record mistakes behind most of these failures.

## Stage 2: The Port Is the Door.

An IP address gets you to the machine. A single machine can run many services at once (a web API, a database, an SSH daemon), so it needs a way to direct incoming connections to the right one. That's the port: a numbered door on the IP.

80, HTTP (unencrypted), the default for HTTP. 443, HTTPS (encrypted), the default for HTTPS. 22, SSH (Secure Shell). 5432, PostgreSQL, 3306, MySQL, 6379, Redis.

This is why api dot example dot com needs no colon 4 4 3: the scheme implies the port. Exposing an API means a process is listening on a port and the network path to that port is open. Two separate conditions, two separate failure modes:

Nc dash Z V api dot example dot com 443. nc (netcat) tests raw TCP (Transmission Control Protocol) connectivity to a port without sending any HTTP. If this fails but DNS resolved fine, traffic to the port is blocked or nothing is listening. The output shown is the OpenBSD nc on Debian and Ubuntu; Fedora and RHEL ship Nmap's ncat as nc, which prints Ncat Connected to 203 dot 0 dot 113 dot 10 port 443. instead.

Curl dash V api dot example dot com. curl dash V shows the full connect, then TLS, then request sequence, so you can see exactly how far it gets.

A warning: 'Listening' and 'reachable' are different.

A process can be happily listening on port 443 while a firewall or cloud security group silently drops every packet to it. From the client, that looks like a hang and then a timeout. A firewall set to reject rather than drop answers connection refused instead, the same message a client gets when nothing is listening at all. The client's view alone can't separate the two, so check both ends: is something listening (on the server, ss dash tlnp), and is the port reachable (from the client, nc dash Z V)?

## Stage 3: Localhost versus the World: What Exposed Really Decides.

Here's the part that's secretly a security decision. When a process starts listening, it binds to an address, and that choice determines who can reach it:

Bind to 127 dot 0 dot 0 dot 1 (localhost): only processes on the same machine can connect. The endpoint exists but is invisible to the network. This is why your local dev server isn't on the internet. Bind to 0 dot 0 dot 0 dot 0 (all interfaces): accept connections from anywhere that can route to the machine. This is exposed to the network.

IPv6 has the same pair: port 1 is localhost, and double colon (shown by ss as open bracket double colon close bracket) is every interface. On Linux a socket bound to open bracket double colon close bracket usually accepts IPv4 connections too, so check both lines in the output.

Sudo ss dash tlnp. ss dash tlnp lists listening TCP sockets with the bound address and owning process. Without root, the Process column (dash P) shows only processes you own, hence sudo. The Local Address column tells you instantly whether a service is private or exposed: orders-api on 127 dot 0 dot 0 dot 1 port 8090 is localhost only, while traefik on 0 dot 0 dot 0 dot 0 port 443 accepts connections on every interface.

Expose an endpoint for the billing team is really a binding-plus-reachability question: should it bind to all interfaces and be reachable on the internet, or bind privately and only be reachable from inside your network? The production default is zero trust: bind to the narrowest interface the job needs, and admit each caller by an explicit firewall allow rule. Most internal APIs should not be bound to 0 dot 0 dot 0 dot 0 on a public IP: they should sit on a private network or behind a gateway, reachable only by the systems that need them. Getting this wrong is how databases end up exposed to the entire internet.

## Stage 4: The Path Reaches a Handler.

For an https URL, a TLS handshake runs on the open connection before any path is sent (TLS Basics walks through it). Once the request arrives, the listening process reads the path (slash orders) and routes it to the code that handles it: the endpoint in the application sense. This is the boundary where networking hands off to your application, where the route table maps slash orders to a function that then runs.

So the full meaning of the slash orders endpoint is exposed:

api dot example dot com resolves (DNS) to the server's IP. The server is reachable on the port (open firewall or security group). A process is listening on that port, bound to an interface clients can reach. That process has a route for slash orders that runs a handler.

Four conditions. When an endpoint is down, exactly one of them has usually broken, and now you know which command checks each.

## Why This Matters for Platform Work.

The four conditions are also a working method for incidents and design reviews:

It turns the API is unreachable into a four-step checklist. Resolve the name (dig), reach the port (nc), confirm something's listening (ss), then check the application route. You stop guessing and start bisecting. It's the difference between a private and an exposed service. The bind address and firewall rules (not the application code) decide whether the billing team or the entire internet can reach your endpoint.

It frames where a gateway fits. Most production APIs aren't exposed directly; they bind privately and a reverse proxy or API gateway is the only thing bound to the public port. Understanding direct exposure first makes the gateway's job obvious.

## Common Scenarios.

Each symptom below points at one link in the chain:

'Connection refused' immediately.

The client reached the machine, but nothing is listening on that port (or the process crashed). DNS and routing are fine. Check on the server with ss dash tlnp: is your process actually up and bound to the expected port? If it is, look for a firewall rule that rejects rather than drops: that also answers refused. Refused is fast and definite, which distinguishes it from a dropped-packet timeout.

Connection hangs, then times out.

Packets are being silently dropped: usually a firewall or cloud security group with no rule allowing the port. The server never gets a chance to refuse. A wrong IP or a host that is down looks the same, so confirm with dig that the name points where you expect. Then look for the missing allow rule: in the cloud security group, or in the host firewall (sudo nft list ruleset on modern Linux, or firewall-cmd dash dash list all and ufw status where those front ends manage it). A timeout (versus an instant refusal) is the signature of dropped packets.

'Works on the server but not remotely'.

curl localhost port 8080 works when you SSH in, but remote clients can't connect. The service is bound to 127 dot 0 dot 0 dot 1, not 0 dot 0 dot 0 dot 0: it's listening for local connections only. Confirm with ss dash tlnp and rebind to an appropriate interface (or, better, front it with a gateway rather than exposing it directly).

## Key Takeaways.

URL equals instructions: Scheme, host, port, path each route the request one step further.

DNS: Resolves the host name to an IP; first thing to verify (dig).

Port: The numbered door on the IP; 80 equals HTTP, 443 equals HTTPS (nc dash Z V to test).

Listening is not reachable: A process can listen while a firewall drops all traffic to it.

Bind address: 127 dot 0 dot 0 dot 1 equals local only; 0 dot 0 dot 0 dot 0 equals exposed to the network (ss dash tlnp).

Exposed endpoint: DNS resolves plus port reachable plus process listening plus route handles the path.

Expose an endpoint stops being intimidating once you can see the chain it really means: a name that resolves, a port that's reachable, a process that's listening on the right interface, and a route that handles the path. Each link has a command that proves it's working, so the next time someone says an API is unreachable, you won't guess. You'll bisect the chain and find the one link that broke.
