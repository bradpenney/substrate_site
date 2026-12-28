---
title: "How Packets Find Their Way"
---

Substrate. Networking, Addresses and Routes. How Packets Find Their Way.

[pause 1]

Two servers are on different networks. The router between them is set up, the firewall is open, and the application is running. The connection times out anyway. The request arrives perfectly well, and the answer has no way back.

Every machine on the path makes its own decision about where to send a packet next, and nobody checks the whole journey, there and back. This article covers how those decisions are made, how to see them, and what changes when a router rewrites the addresses on the way through. It assumes you can read an address like 10 dot 0 dot 2 dot 0 slash 24.

What You'll Learn.

By the end of this article, you'll be able to:

Read a routing table, and say which route a packet will take. Follow a packet hop by hop, in both directions. Explain what Network Address Translation (NAT) changes, and what it hides. Recognize a missing route from the error it gives.

## One Hop at a Time.

A packet is a small piece of data with two addresses on it: where it's from and where it's going. No machine knows the full path. Each one looks at the destination and picks the next machine to hand it to. That's a hop, and a machine that passes on packets for others is a router.

The decision comes from a routing table. Your laptop has one, and so does every server and Pod:

The code is on the page.

Read each line as to get there, go this way:

10 dot 0 dot 1 dot 0 slash 24 dev eth0: these are neighbours. Send to them directly, out of the eth0 interface. Linux added this line itself when the interface got its address. default via 10 dot 0 dot 1 dot 1: for everything else, hand it to 10 dot 0 dot 1 dot 1. That machine is the default gateway, and default is another way of writing 0 dot 0 dot 0 dot 0 slash 0.

## The Most Specific Route Wins.

An address can match several lines. 10 dot 0 dot 1 dot 55 matches both lines above, since default matches everything. The longest prefix wins, wherever it is in the list: slash 24 is more specific than slash 0, so 10 dot 0 dot 1 dot 55 is sent directly.

You don't have to work it out. ip route get asks the kernel for its decision:

The command is on the page.

This is why connecting to a virtual private network (VPN) can change where some of your traffic goes and leave the rest alone. The VPN adds a route such as 10 dot 20 dot 0 dot 0 slash 16 dev tun0. That's more specific than default, so only those addresses go through the tunnel.

## The Way Back.

The reply is a new packet, and the other machine makes its own decision about it using its own table. It isn't sent back the way the request came.

In the figure: A client at 10.0.1.10 sends a request through a router to a server at 10.0.2.20. The request arrives. The server's routing table only lists its own network, 10 dot 0 dot 2 dot 0 slash 24, so it has no route to 10.0.1.10 and the reply is never sent. The client sees a timeout.

If the server in that picture has no default route, the client waits and gets this:

The page shows it.

If the missing route is on the client's own side, the error is immediate and much clearer, because the machine knows it has nowhere to send the packet:

The page shows it.

So check the routes at both ends. On the server, ask the same question in reverse: ip route get 10 dot 0 dot 1 dot 10.

## Seeing the Path.

traceroute lists the routers on the way, one for each line:

The code is on the page.

It works by sending packets that are only allowed to travel one hop, then two, then three. Each router that drops one sends back a note to say so, and the note shows its address.

Read the output with care. A line of star star star means that router didn't send the note, which many are set up not to do. If later lines appear, the path is fine. If nothing appears after a certain point, that's where to start looking, although a firewall near the end gives the same picture.

It also shows one direction only. The way back can be different, and traceroute won't tell you.

## NAT: Borrowing an Address.

Private addresses such as 10 dot 0 dot 1 dot 10 mean nothing on the internet, because thousands of networks use the same ones. No router out there has a route to yours, so a reply could never come back.

Network Address Translation (NAT) solves it at the edge of your network. The router replaces the private source address with its own public one, and remembers what it did. When the reply comes to the public address, it looks up its note and puts the private address back:

In the figure: A machine at 10.0.1.10, port 44060, sends a request to a server on the internet. The NAT router rewrites the source to its public address, 203.0.113.5, port 61001, and keeps a note linking the two. The server replies to 203.0.113.5 port 61001, and the router uses the note to send the reply on to 10.0.1.10 port 44060.

You can see it from the other end. The same request to the same web server, with NAT on the router and then without it:

The page shows it.

Three things follow from it.

The server doesn't know who called. Everyone behind the router looks the same. If your logs show one address for all your users, there's NAT or a proxy in front. A proxy that handles HTTP can pass on the original in a header. NAT can't, since it only touches addresses. It matters for limits too: block one address and you may block a whole office.

Nobody outside can start a conversation. A packet that arrives without a matching note has nowhere to go. To let traffic in, someone has to add a fixed rule, often called port forwarding, or put a load balancer there. This is a side effect and not a security control. It does nothing about connections that start from inside, which is how most malware calls home. You still need a firewall that says what may leave.

The notes run out. Each connection needs its own port on the public address, and there are about 64,000 for each destination. A busy cluster that opens a new connection for every request to the same service can use them all. New connections then fail at random while existing ones carry on. Reusing connections fixes it, and so does adding public addresses to the NAT gateway.

## The Same Ideas in a Cloud and a Cluster.

The names change, and the decisions don't.

A cloud route table is the same list, attached to a subnet. A public subnet is one whose default route goes to an internet gateway. A private one sends it to a NAT gateway, or has no default route at all. A NAT gateway is the router in the picture above, run for you and charged by the hour and by the gigabyte.

A Kubernetes Node is a router for its Pods. Traffic leaving the cluster is usually given the Node's address, so a firewall outside sees Nodes and not Pods. A Kubernetes Service uses the opposite kind of NAT. Its address belongs to no machine. In the usual setup the Node rewrites the destination to one of the Pods behind it.

## Quick Recap.

Here are six questions and, for each one, the answer.

Who decides the path?: Each machine picks only the next hop.

Several routes match?: The longest prefix wins.

Nothing matches?: The default route, or Network is unreachable without one.

What about replies?: They need their own route, from the other end.

What does NAT change?: The source address and port, on the way out.

How do I ask Linux?: ip route get address.
