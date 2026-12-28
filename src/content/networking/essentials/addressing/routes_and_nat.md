---
title: "Routes, Gateways and NAT: How Packets Get There"
heading: "How Packets Find Their Way"
description: "How a machine picks the next hop, why replies need a route too, and how NAT lets private addresses use the internet. With commands to check each step."
date: "2026-12-28 07:40"
reviewed: "2026-12-28"
level: Essentials
---

Two servers are on different networks. The router between them is set up, the firewall is open, and the application is running. The connection times out anyway. The request arrives perfectly well, and the *answer* has no way back.

Every machine on the path makes its own decision about where to send a packet next, and nobody checks the whole journey, there and back. This article covers how those decisions are made, how to see them, and what changes when a router rewrites the addresses on the way through. It assumes you can read [an address like `10.0.2.0/24`](/networking/essentials/addressing/ip_addresses_and_subnets/).

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Read a routing table, and say which route a packet will take
- Follow a packet hop by hop, in both directions
- Explain what Network Address Translation (NAT) changes, and what it hides
- Recognize a missing route from the error it gives
:::

## One Hop at a Time

A packet is a small piece of data with two addresses on it: where it's from and where it's going. No machine knows the full path. Each one looks at the destination and picks the next machine to hand it to. That's a **hop**, and a machine that passes on packets for others is a **router**.

The decision comes from a **routing table**. Your laptop has one, and so does every server and Pod:

```bash title="This machine's routing table (read-only)"
ip route
# default via 10.0.1.1 dev eth0
# 10.0.1.0/24 dev eth0 proto kernel scope link src 10.0.1.10
```

Read each line as "to get *there*, go *this way*":

- **`10.0.1.0/24 dev eth0`**: these are neighbours. Send to them directly, out of the `eth0` interface. Linux added this line itself when the interface got its address.
- **`default via 10.0.1.1`**: for everything else, hand it to `10.0.1.1`. That machine is the **default gateway**, and `default` is another way of writing `0.0.0.0/0`.

### The Most Specific Route Wins

An address can match several lines. `10.0.1.55` matches both lines above, since `default` matches everything. **The longest prefix wins**, wherever it is in the list: `/24` is more specific than `/0`, so `10.0.1.55` is sent directly.

You don't have to work it out. `ip route get` asks the kernel for its decision:

```bash title="Which way would this packet go? (read-only)"
ip route get 10.0.2.20
# 10.0.2.20 via 10.0.1.1 dev eth0 src 10.0.1.10
```

This is why connecting to a virtual private network (VPN) can change where some of your traffic goes and leave the rest alone. The VPN adds a route such as `10.20.0.0/16 dev tun0`. That's more specific than `default`, so only those addresses go through the tunnel.

## The Way Back

The reply is a new packet, and the other machine makes its own decision about it using its own table. It isn't sent back the way the request came.

<figure>
<img src="/images/networking/routes_and_nat/way_back.svg" alt="A client at 10.0.1.10 sends a request through a router to a server at 10.0.2.20. The request arrives. The server's routing table only lists its own network, 10.0.2.0/24, so it has no route to 10.0.1.10 and the reply is never sent. The client sees a timeout." loading="lazy">
<figcaption>The request got there. The client can't tell, because it only ever sees silence.</figcaption>
</figure>

If the server in that picture has no default route, the client waits and gets this:

```text title="What the client sees"
curl: (28) Connection timed out after 3006 milliseconds
```

If the missing route is on the client's own side, the error is immediate and much clearer, because the machine knows it has nowhere to send the packet:

```text title="No route on this side"
nc: connect to 10.0.2.20 port 8080 (tcp) failed: Network is unreachable
```

So check the routes at **both** ends. On the server, ask the same question in reverse: `ip route get 10.0.1.10`.

## Seeing the Path

`traceroute` lists the routers on the way, one for each line:

```bash title="Every hop to the server (read-only)"
traceroute -n 10.0.2.20
#  1  10.0.1.1   0.028 ms  0.005 ms  0.005 ms
#  2  10.0.2.20  0.013 ms  0.007 ms  0.007 ms
```

It works by sending packets that are only allowed to travel one hop, then two, then three. Each router that drops one sends back a note to say so, and the note shows its address.

Read the output with care. A line of `* * *` means that router didn't send the note, which many are set up not to do. If later lines appear, the path is fine. If nothing appears after a certain point, that's where to start looking, although a firewall near the end gives the same picture.

It also shows one direction only. The way back can be different, and `traceroute` won't tell you.

## NAT: Borrowing an Address

Private addresses such as `10.0.1.10` mean nothing on the internet, because thousands of networks use the same ones. No router out there has a route to yours, so a reply could never come back.

**Network Address Translation (NAT)** solves it at the edge of your network. The router replaces the private source address with its own public one, and remembers what it did. When the reply comes to the public address, it looks up its note and puts the private address back:

<figure>
<img src="/images/networking/routes_and_nat/nat.svg" alt="A machine at 10.0.1.10, port 44060, sends a request to a server on the internet. The NAT router rewrites the source to its public address, 203.0.113.5, port 61001, and keeps a note linking the two. The server replies to 203.0.113.5 port 61001, and the router uses the note to send the reply on to 10.0.1.10 port 44060." loading="lazy">
<figcaption>The port number is how the router tells thousands of machines apart behind one address.</figcaption>
</figure>

You can see it from the other end. The same request to the same web server, with NAT on the router and then without it:

```text title="The server's access log"
10.0.2.1  - - "GET / HTTP/1.1" 200     <- with NAT: this is the router
10.0.1.10 - - "GET / HTTP/1.1" 200     <- without: this is the client
```

Three things follow from it.

**The server doesn't know who called.** Everyone behind the router looks the same. If your logs show one address for all your users, there's NAT or a proxy in front. A proxy that handles HTTP can pass on the original in a [header](/networking/efficiency/api_gateways/reverse_proxies_and_gateways/). NAT can't, since it only touches addresses. It matters for limits too: block one address and you may block a whole office.

**Nobody outside can start a conversation.** A packet that arrives without a matching note has nowhere to go. To let traffic in, someone has to add a fixed rule, often called **port forwarding**, or put a [load balancer](/networking/essentials/load_balancers/load_balancer_basics/) there. This is a side effect and not a security control. It does nothing about connections that start from inside, which is how most malware calls home. You still need a firewall that says what may leave.

**The notes run out.** Each connection needs its own port on the public address, and there are about 64,000 for each destination. A busy cluster that opens a new connection for every request to the same service can use them all. New connections then fail at random while existing ones carry on. Reusing connections fixes it, and so does adding public addresses to the NAT gateway.

## The Same Ideas in a Cloud and a Cluster

The names change, and the decisions don't.

- **A cloud route table** is the same list, attached to a subnet. A *public* subnet is one whose default route goes to an internet gateway. A *private* one sends it to a NAT gateway, or has no default route at all.
- **A NAT gateway** is the router in the picture above, run for you and charged by the hour and by the gigabyte.
- **A Kubernetes Node** is a router for its Pods. Traffic leaving the cluster is usually given the Node's address, so a firewall outside sees Nodes and not Pods.
- **A Kubernetes [Service](/k8s/essentials/services/)** uses the opposite kind of NAT. Its address belongs to no machine. In the usual setup the Node rewrites the *destination* to one of the Pods behind it.

## Practice Exercises

::::question[Exercise 1: Which Route?]{collapsed}
A machine has these routes. Where does a packet for `10.20.5.9` go?

```text
default via 192.168.1.1 dev wlan0
10.0.0.0/8 via 192.168.1.50 dev wlan0
10.20.0.0/16 dev tun0
192.168.1.0/24 dev wlan0
```

:::tip[Solution]{collapsed}
Into the tunnel, `tun0`. Three routes match: `/0`, `/8` and `/16`. The longest prefix wins, so it's the `/16`.
:::
::::

::::question[Exercise 2: It Works One Way]{collapsed}
Server A can open connections to server B. B can't open connections to A: they time out. Is a missing route the likely cause?

:::tip[Solution]{collapsed}
No. When A connects to B, B's replies reach A, so routes exist in both directions. If one were missing, neither way would work.

Something is treating new connections differently from replies. That's what a firewall does, or NAT: A may be behind a router that rewrites its address, so B sees the router and has no way to reach A itself.
:::
::::

::::question[Exercise 3: One Address in the Logs]{collapsed}
After a new office opens, your rate limiter blocks everybody in it within minutes. Each person is well under the limit. What's happening?

:::tip[Solution]{collapsed}
The office has one public address, and everyone's requests are rewritten to it. The limiter counts by address, so it adds them all together.

Limit by something that identifies the user, such as their account or their API key, and keep the limit by address much higher, for traffic that hasn't logged in.
:::
::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **Who decides the path?** | Each machine picks only the next hop |
| **Several routes match?** | The longest prefix wins |
| **Nothing matches?** | The default route, or `Network is unreachable` without one |
| **What about replies?** | They need their own route, from the other end |
| **What does NAT change?** | The source address and port, on the way out |
| **How do I ask Linux?** | `ip route get <address>` |

## What's Next

**[Refused or Timed Out?](/networking/essentials/troubleshooting/refused_or_timed_out/)**: a route is one of several things that can stop a connection. The error tells you which, if you know how to read it.

## Further Reading

### Documentation

- [ip-route(8)](https://man7.org/linux/man-pages/man8/ip-route.8.html): every option for reading and changing routes
- [RFC 1918](https://datatracker.ietf.org/doc/html/rfc1918): why private addresses don't work across the internet

### Related Articles

- [IP Addresses and Subnets](/networking/essentials/addressing/ip_addresses_and_subnets/): where the prefix comes from
- [SSH Tunnels Explained](/networking/essentials/tunneling/ssh_tunnels/): reaching a private address when there's no route to it
