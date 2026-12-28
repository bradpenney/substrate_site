---
title: "IP Addresses, Subnets and CIDR Explained"
heading: "IP Addresses and Subnets"
description: "What the /24 in 10.0.2.0/24 means, how a machine decides who its neighbours are, how to size a subnet, and which mistakes cause strange failures later."
date: "2026-12-28 07:43"
reviewed: "2026-12-28"
level: Essentials
---

A form asks you for a "CIDR block" before it will create your network. The example says `10.0.0.0/16`. You could copy the example, and a lot of people do. Two years later the company buys another company, the two networks have to be joined, and both of them are `10.0.0.0/16`.

Those few characters say how many machines fit, which of them can talk directly, and which other networks this one can ever be connected to. This article explains how to read them, and how to choose them.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Say what the number after the slash means, without a calculator
- Tell whether two addresses are on the same network
- Split a network into subnets of the right size
- Recognize private addresses and other special ranges
- Choose a range that you won't regret
:::

## An Address Has Two Parts

An Internet Protocol (IP) address such as `10.0.2.20` is one 32-bit number. It's written as four numbers from 0 to 255 because 32 ones and zeros are hard to read out loud. Each of the four holds 8 bits.

The address answers two questions: which network is this machine on, and which machine is it there? The first bits are the network and the rest are the machine. **The number after the slash says how many bits belong to the network.**

<figure>
<img src="/images/networking/ip_addresses/two_parts.svg" alt="The address 10.0.2.20 with a prefix of 24, written as 32 bits. The first 24 bits, 10.0.2, are the network. The last 8 bits, 20, are the machine. Below it, the same address with a prefix of 26: the network takes two more bits, leaving 6 for the machine." loading="lazy">
<figcaption>The slash is a dividing line. Move it right, and there are more networks with fewer machines in each.</figcaption>
</figure>

So `10.0.2.0/24` means every address that starts with `10.0.2`, from `10.0.2.0` to `10.0.2.255`. This way of writing it is called **Classless Inter-Domain Routing (CIDR)** notation, and the number is the **prefix length**. A group of addresses written this way is a **subnet**.

You'll also meet the same thing written as a **netmask**: `255.255.255.0` is 24 ones followed by 8 zeros, so it's `/24`.

## How Big Is It?

The bits that are left over decide the size. Each one doubles it:

| Prefix | Bits left | Addresses | Typical use |
| :--- | :--- | :--- | :--- |
| `/32` | 0 | 1 | One exact machine, in a firewall rule |
| `/28` | 4 | 16 | The smallest subnet AWS allows |
| `/26` | 6 | 64 | A small group of servers |
| `/24` | 8 | 256 | An ordinary network |
| `/20` | 12 | 4,096 | The Nodes and Pods in one zone |
| `/16` | 16 | 65,536 | A whole environment |
| `/8` | 24 | 16,777,216 | Everything a company has |
| `/0` | 32 | All of them | "Anywhere" |

**A bigger number after the slash is a smaller network.** That feels backwards until you remember that it counts the fixed part. You only need to remember that `/24` is 256. Go up by one and halve it. Go down by one and double it.

You can't use every address. The first one names the network, and the last is the broadcast address, which reaches every machine at once. A `/24` leaves 254 for machines. Cloud providers keep a few more: AWS takes five from every subnet, so its `/28` holds 11.

`ipcalc` does the arithmetic. It's a small tool that most Linux distributions package:

```bash title="Which network is this address on? (read-only)"
ipcalc 10.0.2.20/26
# Network:   10.0.2.0/26
# HostMin:   10.0.2.1
# HostMax:   10.0.2.62
# Broadcast: 10.0.2.63
# Hosts/Net: 62
```

## Why the Machine Cares

The prefix isn't only for planning. Every machine uses its own, each time it sends something, to decide one thing: **is the other address on my network?**

- **Yes:** ask for it on the local network, and send to it directly.
- **No:** send it to the router, and let the router work it out.

You can ask Linux what it would do. This machine is `10.0.1.10/24`:

```bash title="Direct, or through the router? (read-only)"
ip route get 10.0.1.55
# 10.0.1.55 dev eth0 src 10.0.1.10              <- a neighbour: sent directly
ip route get 10.0.2.20
# 10.0.2.20 via 10.0.1.1 dev eth0 src 10.0.1.10  <- not a neighbour: sent to 10.0.1.1
```

Now change one thing. The same machine, set up by mistake as `10.0.1.10/16`:

```bash title="The same question, with the wrong prefix"
ip route get 10.0.2.20
# 10.0.2.20 dev eth0 src 10.0.1.10              <- wrong: it thinks this is a neighbour
```

With `/16`, everything that starts with `10.0` looks local. The machine calls out for `10.0.2.20` on its own network, where nobody has that address, and the connection times out. The internet still works, and so do its real neighbours. Only addresses that start with `10.0` on *other* networks fail, which is what makes this mistake so confusing. When one machine can reach most things and not one particular range, check its prefix first:

```bash title="What address and prefix does this machine have? (read-only)"
ip -brief address
# lo      UNKNOWN  127.0.0.1/8 ::1/128
# eth0    UP       10.0.1.10/24
```

## Addresses With a Special Meaning

Some ranges are set aside, and it helps to recognize them on sight:

| Range | What it is |
| :--- | :--- |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | **Private.** Anyone can use them inside their own network. They don't work across the internet |
| `127.0.0.0/8` | **This machine.** `127.0.0.1` never leaves it |
| `169.254.0.0/16` | **Link-local.** On a laptop or server it often means "I asked for an address and nobody answered". In a cloud, `169.254.169.254` is the metadata service |
| `100.64.0.0/10` | **Shared address space,** used by internet providers, and by some clusters and private networks |
| `0.0.0.0` | Depends where you see it: "every address on this machine" when a program listens, "anywhere" as `0.0.0.0/0` in a rule |

Private addresses exist because there aren't enough IPv4 addresses for every device. Your laptop and millions of others are all `192.168.1.something`. They reach the internet by borrowing a public address on the way out, which is the subject of [the next article](/networking/essentials/addressing/routes_and_nat/).

### And IPv6?

IPv6 addresses are 128 bits long, written in hexadecimal: `2001:db8:12:34::20/64`. The slash means the same thing. What changes is that you stop counting: a normal subnet is always a `/64`, which holds more addresses than you could ever use. Every rule in this article about neighbours and routers still applies.

## Choosing a Range

Subnets are easy to create and hard to change, since every machine and every firewall rule in them knows the old numbers. Four decisions are worth making slowly.

**1. Don't overlap with anything you might connect to.** Two networks that use the same addresses can't simply be joined, because `10.0.1.5` would mean two machines. That includes other teams, offices, partners, and the home networks that people connect to a virtual private network (VPN) from, which are often `192.168.0.0/24` or `192.168.1.0/24`. Keep one list of every range in use, in Git, and take new ones from it.

**2. Leave room.** Give each environment a large block and use only part of it. A `/16` split into `/20`s gives you 16 subnets of 4,096. Private addresses are free, and renumbering isn't.

**3. Count the Pods.** Kubernetes gives every Pod its own address. On some clouds those come out of your subnet, so 20 Nodes with 30 Pods each need more than 600 addresses, and that's before an upgrade starts extra Nodes. Kubernetes also needs its own ranges for Pods and Services, and those mustn't overlap with your network either.

**4. Split along the lines you'll defend.** A subnet is a natural place to put a firewall rule. Databases in one subnet and public load balancers in another lets you write "only the application subnet may reach the databases" once, instead of once for each machine.

This is a layout for one environment:

```text title="One /16, divided by zone and by purpose"
10.20.0.0/16       production
  10.20.0.0/20     applications, zone a     4,096 addresses
  10.20.16.0/20    applications, zone b
  10.20.32.0/20    applications, zone c
  10.20.48.0/24    databases, zone a          256 addresses
  10.20.49.0/24    databases, zone b
  10.20.50.0/24    databases, zone c
  10.20.64.0/18    kept free               16,384 addresses
10.21.0.0/16       staging
```

A `/20` can't start just anywhere. It has 4,096 addresses, so it starts at a multiple of that: `10.20.0.0`, `10.20.16.0`, `10.20.32.0`. In the third number that means counting in sixteens.

## Why This Matters for Platform Work

- **Firewall and security group rules are written in CIDR.** `203.0.113.7/32` lets in one machine. The same address with `/8` lets in sixteen million. A rule for `0.0.0.0/0` lets in the world, and it's worth searching for that string in your configuration.
- **"No free addresses" looks like something else.** A Pod stuck in `ContainerCreating` or an autoscaler that won't add Nodes can both come down to a full subnet.
- **[Network policies](/k8s/essentials/network_policies/) use the same notation** when they allow traffic to something outside the cluster.

## Practice Exercises

::::question[Exercise 1: Neighbours?]{collapsed}
A machine is `10.0.5.130/25`. Is `10.0.5.20` on its network?

:::tip[Solution]{collapsed}
No. A `/25` is half of a `/24`, so it holds 128 addresses. The halves are `10.0.5.0` to `10.0.5.127`, and `10.0.5.128` to `10.0.5.255`. The machine is in the second half, and `10.0.5.20` is in the first, so traffic between them goes through a router.
:::
::::

::::question[Exercise 2: The Right Size]{collapsed}
You need a subnet on AWS for 50 servers, and you expect to double that. What's the smallest prefix that fits?

:::tip[Solution]{collapsed}
`/25`. You need 100 addresses, plus the 5 that AWS keeps. A `/26` has 64, which is enough today and too small later. A `/25` has 128.

In practice use a `/24`. The extra addresses cost nothing, and "double" is a guess.
:::
::::

::::question[Exercise 3: What Does This Rule Allow?]{collapsed}
A security group has a rule: allow port 5432 from `10.0.0.0/8`, with the comment "app servers". What's wrong with it?

:::tip[Solution]{collapsed}
It allows every private address that starts with `10`: all environments, every office connected by VPN, and any partner network. Staging can reach the production database.

Use the application subnets, such as `10.20.0.0/20`, or name the application's own security group if the cloud supports it.
:::
::::

## Quick Recap

| Question | Answer |
| :--- | :--- |
| **What does `/24` mean?** | The first 24 bits are the network, leaving 256 addresses |
| **Is `/20` bigger or smaller?** | Bigger. Each step down doubles the size |
| **How does a machine use it?** | To decide: send directly, or through the router |
| **Which ranges are private?** | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` |
| **One exact address?** | `/32` |
| **The mistake you can't easily undo?** | Overlapping with a network you'll need to connect to |

## What's Next

**[How Packets Find Their Way](/networking/essentials/addressing/routes_and_nat/)**: the prefix tells a machine when to use the router. Next is what the router does with it, and how a private address reaches the internet.

## Further Reading

### Standards and Documentation

- [RFC 4632](https://datatracker.ietf.org/doc/html/rfc4632): Classless Inter-Domain Routing
- [RFC 1918](https://datatracker.ietf.org/doc/html/rfc1918): the private ranges
- [AWS subnet sizing](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html): limits, and the five addresses it keeps

### Related Articles

- [How DNS Works](/networking/essentials/dns/how_dns_works/): how a name becomes one of these addresses
- [Network Policies](/k8s/essentials/network_policies/): using CIDR blocks to limit what a Pod can reach
