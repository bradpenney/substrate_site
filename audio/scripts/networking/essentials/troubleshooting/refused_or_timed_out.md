---
title: "Refused or Timed Out?"
---

Substrate. Networking, Addresses and Routes. Refused or Timed Out?

[pause 1]

I can't reach the database. It might be stopped. It might be listening on the wrong address, or behind a firewall, or on a network this machine has no route to. People often start by restarting things, or by asking the firewall team to look.

The error message has already ruled out most of that list. Connection refused and Connection timed out sound like two ways of saying no, and they have almost no causes in common. This article shows what each message proves and what to check next. Every message here comes from a small test network where one thing was broken at a time.

What You'll Learn.

By the end of this article, you'll be able to:

Say what each connection error proves, and what it doesn't. Test one port with one command. Check the server's side: is it listening, and on which address? Prove whether packets arrive at all.

## Ask One Clear Question.

An application's error is often several layers away from the cause. Ask the network directly. nc, short for netcat, tries to open a connection to one port and reports what happened:

The command is on the page.

dash V prints the result, dash Z closes the connection without sending anything, and dash W 3 gives up after three seconds. Run it from where the application runs. Your laptop has a different route, different firewalls and different DNS. For a Pod, that means from a Pod in the same namespace.

No nc on the machine? Bash can open a connection by itself, and prints an error if it can't:

The command is on the page.

## What the Answer Proves.

To open a connection, your machine sends a short packet that asks for one, called a SYN. What comes back, if anything, decides the message:

In the figure: Five possible results of sending one SYN packet. A SYN-ACK comes back: connected. A reset comes back: connection refused, the machine is up but nothing is listening. Nothing comes back: timed out, a dropped packet or no route for the reply. A router or firewall sends a note: no route to host. The packet was never sent: network is unreachable, no route on this machine.

Here are five messages and, for each one, what it proves and the look at.

Connection refused: what it proves, The packet arrived and the reply came back. The network works; look at, The program on the server.

Connection timed out: what it proves, Nothing came back; look at, Firewalls, then routes, both ways.

No route to host: what it proves, Something on the way sent back a refusal; look at, A firewall that rejects, or a machine that's off.

Network is unreachable: what it proves, This machine never sent it; look at, This machine's own routes.

Could not resolve host: what it proves, You never got as far as connecting; look at, DNS.

## Refused: Go to the Server.

Nothing is listening on that port at that address. Stop looking at the network, and find out what the program is doing. On the server:

The code is on the page.

There are three usual results:

The port isn't there. The program isn't running, has crashed, or uses a different port. Read its logs. It's there on 127 dot 0 dot 0 dot 1, as above. The program only accepts connections from its own machine. It works when you test it on the server, and it's refused from everywhere else. Set it to listen on the server's own address, or on 0 dot 0 dot 0 dot 0 for all of them. Many databases start out this way on purpose, so make sure a firewall limits who can reach it before you change it.

It's there on 0 dot 0 dot 0 dot 0 or the right address. Then you're connecting to a different machine from the one you're looking at. Check the address again.

A firewall can also be set to refuse in exactly this way. It's less common, so check the program first.

## Timed Out: Something Is Dropping It.

No answer at all means that the packet was lost on the way there, or the reply was lost on the way back. A firewall that drops is the most common cause. It throws the packet away without a word, so that someone scanning the network learns nothing. Cloud security groups work this way, and so do most Kubernetes network policies.

The other causes are a missing route for the reply, a wrong address, and a machine that's switched off.

ping won't settle it. In the test network, a firewall that dropped port 8080 still answered ping normally, because ping uses a different protocol that the rule didn't mention. The reverse is common too: plenty of healthy servers never answer it.

## No Route to Host: Often a Firewall.

This message sounds like a routing problem, and it can be one. When a router can't find the machine you asked for on its last network, it sends this back. Check that the machine is on and that the address is right.

But a firewall that rejects instead of dropping can send the same kind of note. In the test, a rule that refused port 8080 politely gave this:

The page shows it.

The route was fine. Tell them apart by trying another port on the same machine. If port 22 connects and 8080 says No route to host, it's a firewall.

A tip: curl hides the difference.

curl reports several of these as the expression on the page. Its timing gives you a clue: a refusal takes no time at all, and a timeout takes as long as you let it. Use nc when you need the exact message.

## Prove Where It Stops.

When it times out, the question is whether your packets reach the server at all. Watch for them there with tcpdump, and run the nc test again from the client:

The code is on the page.

S is the SYN. There are two results, and each one halves the problem:

Nothing appears. The packet is lost before it gets here. Look at the client's side, the routers and the cloud's firewall rules. The same SYN appears again and again, as above, with no reply after it. The network delivered it, and this machine isn't answering. Its own firewall is dropping it, because tcpdump sees packets before the firewall does. If you do see a reply leaving, marked S. then it's being lost on the way back.

This is also the best thing you can bring to another team. The SYN leaves here at 14:02:07 and never arrives there gets a faster answer than the network is down.

## In a Cluster.

The same messages have some extra causes in Kubernetes:

Refused, from a Service: often no Pod is ready behind it, or its target Port doesn't match the port the program uses. Look at its EndpointSlice: kubectl get endpointslices dash L kubernetes dot io slash service-name equals web. Refused, from a Pod's own address: the program is listening on 127 dot 0 dot 0 dot 1 inside the container.

Timed out, between Pods: a network policy, on either side. The sender needs permission to send as well as the receiver to receive.

## Quick Recap.

Here are six messages and, for each one, the in one line.

Refused: The network is fine, and nothing is listening there.

Timed out: Silence: a firewall that drops, or no way back.

No route to host: Someone sent a note: a firewall that rejects, or a machine that's off.

Network is unreachable: This machine has no route.

ss dash ltnp: What's listening, and on which address.

tcpdump: Whether the packet arrives.
