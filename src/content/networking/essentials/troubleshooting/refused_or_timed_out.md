---
title: "Connection Refused vs Timed Out: What Each Means"
heading: "Refused or Timed Out?"
description: "Connection refused, timed out, no route to host, network unreachable: each one rules out most of the possible causes. Learn which, and what to check next."
date: "2026-12-28 07:37"
reviewed: "2026-12-28"
level: Essentials
---

"I can't reach the database." It might be stopped. It might be listening on the wrong address, or behind a firewall, or on a network this machine has no route to. People often start by restarting things, or by asking the firewall team to look.

The error message has already ruled out most of that list. `Connection refused` and `Connection timed out` sound like two ways of saying no, and they have almost no causes in common. This article shows what each message proves and what to check next. Every message here comes from a small test network where one thing was broken at a time.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Say what each connection error proves, and what it doesn't
- Test one port with one command
- Check the server's side: is it listening, and on which address?
- Prove whether packets arrive at all
:::

## Ask One Clear Question

An application's error is often several layers away from the cause. Ask the network directly. `nc`, short for netcat, tries to open a connection to one port and reports what happened:

```bash title="Can I open a connection to this port? (read-only)"
nc -vz -w 3 10.0.2.20 8080
# Connection to 10.0.2.20 8080 port [tcp/http-alt] succeeded!
```

`-v` prints the result, `-z` closes the connection without sending anything, and `-w 3` gives up after three seconds. **Run it from where the application runs.** Your laptop has a different route, different firewalls and different DNS. For a Pod, that means from a Pod in the same namespace.

No `nc` on the machine? Bash can open a connection by itself, and prints an error if it can't:

```bash title="The same test with nothing installed"
timeout 3 bash -c '</dev/tcp/10.0.2.20/8080' && echo open
```

## What the Answer Proves

To open a connection, your machine sends a short packet that asks for one, called a **SYN**. What comes back, if anything, decides the message:

<figure>
<img src="/images/networking/refused_or_timed_out/answers.svg" alt="Five possible results of sending one SYN packet. A SYN-ACK comes back: connected. A reset comes back: connection refused, the machine is up but nothing is listening. Nothing comes back: timed out, a dropped packet or no route for the reply. A router or firewall sends a note: no route to host. The packet was never sent: network is unreachable, no route on this machine." loading="lazy">
<figcaption>Refused is an answer. Timed out is the lack of one.</figcaption>
</figure>

| Message | What it proves | Look at |
| :--- | :--- | :--- |
| `Connection refused` | The packet arrived and the reply came back. **The network works** | The program on the server |
| `Connection timed out` | Nothing came back | Firewalls, then routes, both ways |
| `No route to host` | Something on the way sent back a refusal | A firewall that rejects, or a machine that's off |
| `Network is unreachable` | This machine never sent it | This machine's own routes |
| `Could not resolve host` | You never got as far as connecting | [DNS](/networking/essentials/dns/how_dns_works/) |

### Refused: Go to the Server

Nothing is listening on that port at that address. Stop looking at the network, and find out what the program is doing. On the server:

```bash title="What's listening, and on which address? (read-only)"
sudo ss -ltnp
# State  Recv-Q Send-Q Local Address:Port  Peer Address:Port  Process
# LISTEN 0      5          127.0.0.1:8080       0.0.0.0:*     users:(("python3",pid=812,fd=3))
```

There are three usual results:

- **The port isn't there.** The program isn't running, has crashed, or uses a different port. [Read its logs](/linux/day_one/reading_logs/).
- **It's there on `127.0.0.1`,** as above. The program only accepts connections from its own machine. It works when you test it on the server, and it's refused from everywhere else. Set it to listen on the server's own address, or on `0.0.0.0` for all of them. Many databases start out this way on purpose, so make sure a firewall limits who can reach it before you change it.
- **It's there on `0.0.0.0` or the right address.** Then you're connecting to a different machine from the one you're looking at. Check the address again.

A firewall can also be set to refuse in exactly this way. It's less common, so check the program first.

### Timed Out: Something Is Dropping It

No answer at all means that the packet was lost on the way there, or the reply was lost on the way back. A firewall that **drops** is the most common cause. It throws the packet away without a word, so that someone scanning the network learns nothing. Cloud security groups work this way, and so do most Kubernetes [network policies](/k8s/essentials/network_policies/).

The other causes are a [missing route for the reply](/networking/essentials/addressing/routes_and_nat/#the-way-back), a wrong address, and a machine that's switched off.

`ping` won't settle it. In the test network, a firewall that dropped port 8080 still answered `ping` normally, because `ping` uses a different protocol that the rule didn't mention. The reverse is common too: plenty of healthy servers never answer it.

### No Route to Host: Often a Firewall

This message sounds like a routing problem, and it can be one. When a router can't find the machine you asked for on its last network, it sends this back. Check that the machine is on and that the address is right.

But a firewall that **rejects** instead of dropping can send the same kind of note. In the test, a rule that refused port 8080 politely gave this:

```text title="A firewall's reject, as the client sees it"
nc: connect to 10.0.2.20 port 8080 (tcp) failed: No route to host
```

The route was fine. Tell them apart by trying another port on the same machine. If port 22 connects and 8080 says `No route to host`, it's a firewall.

:::tip[curl hides the difference]
`curl` reports several of these as `Failed to connect ... Couldn't connect to server`. Its timing gives you a clue: a refusal takes no time at all, and a timeout takes as long as you let it. Use `nc` when you need the exact message.
:::

## Prove Where It Stops

When it times out, the question is whether your packets reach the server at all. Watch for them there with `tcpdump`, and run the `nc` test again from the client:

```bash title="On the server: does anything arrive? (read-only)"
sudo tcpdump -nni any tcp port 8080
# 10.0.1.10.44060 > 10.0.2.20.8080: Flags [S], seq 2134798266, win 64240, ...
# 10.0.1.10.44060 > 10.0.2.20.8080: Flags [S], seq 2134798266, win 64240, ...
```

`[S]` is the SYN. There are two results, and each one halves the problem:

- **Nothing appears.** The packet is lost before it gets here. Look at the client's side, the routers and the cloud's firewall rules.
- **The same SYN appears again and again,** as above, with no reply after it. The network delivered it, and this machine isn't answering. Its own firewall is dropping it, because `tcpdump` sees packets *before* the firewall does. If you do see a reply leaving, marked `[S.]`, then it's being lost on the way back.

This is also the best thing you can bring to another team. "The SYN leaves here at 14:02:07 and never arrives there" gets a faster answer than "the network is down".

## In a Cluster

The same messages have some extra causes in Kubernetes:

- **Refused, from a Service:** often no Pod is ready behind it, or its `targetPort` doesn't match the port the program uses. Look at its EndpointSlice: `kubectl get endpointslices -l kubernetes.io/service-name=web`.
- **Refused, from a Pod's own address:** the program is listening on `127.0.0.1` inside the container.
- **Timed out, between Pods:** a network policy, on either side. The sender needs permission to send as well as the receiver to receive.

## Practice Exercises

::::question[Exercise 1: Works Here, Not There]{collapsed}
On the server, `curl http://localhost:8080` works. From another machine, `nc` says `Connection refused`. What's your first check, and what do you expect to see?

:::tip[Solution]{collapsed}
`sudo ss -ltnp` on the server. Refused means the packet got there, so the network and the routes are fine.

Expect `127.0.0.1:8080` in the output. The program needs to listen on an address that other machines can reach.
:::
::::

::::question[Exercise 2: After the Change]{collapsed}
Until yesterday, connections to a stopped service said `Connection refused`. Today they say `Connection timed out`. The service is still stopped. What changed?

:::tip[Solution]{collapsed}
Something now drops the packets before the server can refuse them. Look for a firewall, a security group or a network policy that was added yesterday.

Starting the service won't be enough. When you do, the connections will still time out until the rule allows them.
:::
::::

::::question[Exercise 3: Read the Trace]{collapsed}
A client times out. On the server, `tcpdump` shows the `[S]` arriving and an `[S.]` leaving for each one. The client never connects. Where do you look?

:::tip[Solution]{collapsed}
On the way back. The server received the request and answered it, so its program and firewall are fine.

Run `ip route get <client address>` on the server. If the reply leaves through a different interface or gateway from the one the request came in by, a firewall on that path may see a reply to a conversation it never saw begin, and drop it.
:::
::::

## Quick Recap

| Message | In one line |
| :--- | :--- |
| **Refused** | The network is fine, and nothing is listening there |
| **Timed out** | Silence: a firewall that drops, or no way back |
| **No route to host** | Someone sent a note: a firewall that rejects, or a machine that's off |
| **Network is unreachable** | This machine has no route |
| **`ss -ltnp`** | What's listening, and on which address |
| **`tcpdump`** | Whether the packet arrives |

## What's Next

**[How DNS Works](/networking/essentials/dns/how_dns_works/)**: so far, you've been connecting to an address. Most of the time you start from a name, and that lookup can fail in its own ways.

## Further Reading

### Documentation

- [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html): reading and filtering a machine's connections
- [tcpdump(8)](https://man7.org/linux/man-pages/man8/tcpdump.8.html): filters, and what the flags mean

### Related Articles

- [How Packets Find Their Way](/networking/essentials/addressing/routes_and_nat/): routes, and why the reply needs one
- [Load Balancer Basics](/networking/essentials/load_balancers/load_balancer_basics/): when the thing you're connecting to stands in front of many servers
- [Terminal Diagnostics](/tools/essentials/terminal_diagnostics/): checking the rest of a machine quickly
