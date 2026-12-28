---
title: "IP Addresses and Subnets"
---

Substrate. Networking, Addresses and Routes. IP Addresses and Subnets.

[pause 1]

A form asks you for a CIDR block before it will create your network. The example says 10 dot 0 dot 0 dot 0 slash 16. You could copy the example, and a lot of people do. Two years later the company buys another company, the two networks have to be joined, and both of them are 10 dot 0 dot 0 dot 0 slash 16.

Those few characters say how many machines fit, which of them can talk directly, and which other networks this one can ever be connected to. This article explains how to read them, and how to choose them.

What You'll Learn.

By the end of this article, you'll be able to:

Say what the number after the slash means, without a calculator. Tell whether two addresses are on the same network. Split a network into subnets of the right size. Recognize private addresses and other special ranges. Choose a range that you won't regret.

## An Address Has Two Parts.

An Internet Protocol (IP) address such as 10 dot 0 dot 2 dot 20 is one 32-bit number. It's written as four numbers from 0 to 255 because 32 ones and zeros are hard to read out loud. Each of the four holds 8 bits.

The address answers two questions: which network is this machine on, and which machine is it there? The first bits are the network and the rest are the machine. The number after the slash says how many bits belong to the network.

In the figure: The address 10.0.2.20 with a prefix of 24, written as 32 bits. The first 24 bits, 10.0.2, are the network. The last 8 bits, 20, are the machine. Below it, the same address with a prefix of 26: the network takes two more bits, leaving 6 for the machine.

So 10 dot 0 dot 2 dot 0 slash 24 means every address that starts with 10 point 0 point 2, from 10 dot 0 dot 2 dot 0 to 10 dot 0 dot 2 dot 255. This way of writing it is called Classless Inter-Domain Routing (CIDR) notation, and the number is the prefix length. A group of addresses written this way is a subnet.

You'll also meet the same thing written as a netmask: 255 dot 255 dot 255 dot 0 is 24 ones followed by 8 zeros, so it's slash 24.

## How Big Is It?

The bits that are left over decide the size. Each one doubles it:

The page has a table here of eight prefixes. For each one, it gives the bits left, the addresses, and the typical use.

A bigger number after the slash is a smaller network. That feels backwards until you remember that it counts the fixed part. You only need to remember that slash 24 is 256. Go up by one and halve it. Go down by one and double it.

You can't use every address. The first one names the network, and the last is the broadcast address, which reaches every machine at once. A slash 24 leaves 254 for machines. Cloud providers keep a few more: AWS takes five from every subnet, so its slash 28 holds 11.

ipcalc does the arithmetic. It's a small tool that most Linux distributions package:

The code is on the page.

## Why the Machine Cares.

The prefix isn't only for planning. Every machine uses its own, each time it sends something, to decide one thing: is the other address on my network?

Yes: ask for it on the local network, and send to it directly. No: send it to the router, and let the router work it out.

You can ask Linux what it would do. This machine is 10 dot 0 dot 1 dot 10 slash 24:

The code is on the page.

Now change one thing. The same machine, set up by mistake as 10 dot 0 dot 1 dot 10 slash 16:

The command is on the page.

With slash 16, everything that starts with 10 point 0 looks local. The machine calls out for 10 dot 0 dot 2 dot 20 on its own network, where nobody has that address, and the connection times out. The internet still works, and so do its real neighbours. Only addresses that start with 10 point 0 on other networks fail, which is what makes this mistake so confusing. When one machine can reach most things and not one particular range, check its prefix first:

The code is on the page.

## Addresses With a Special Meaning.

Some ranges are set aside, and it helps to recognize them on sight:

10 dot 0 dot 0 dot 0 slash 8, 172 dot 16 dot 0 dot 0 slash 12, 192 dot 168 dot 0 dot 0 slash 16: Private. Anyone can use them inside their own network. They don't work across the internet.

127 dot 0 dot 0 dot 0 slash 8: This machine. 127 dot 0 dot 0 dot 1 never leaves it.

169 dot 254 dot 0 dot 0 slash 16: Link-local. On a laptop or server it often means I asked for an address and nobody answered. In a cloud, 169 dot 254 dot 169 dot 254 is the metadata service.

100 dot 64 dot 0 dot 0 slash 10: Shared address space, used by internet providers, and by some clusters and private networks.

0 dot 0 dot 0 dot 0: Depends where you see it: every address on this machine when a program listens, anywhere as 0 dot 0 dot 0 dot 0 slash 0 in a rule.

Private addresses exist because there aren't enough IPv4 addresses for every device. Your laptop and millions of others are all 192 dot 168 dot 1 dot something. They reach the internet by borrowing a public address on the way out, which is the subject of the next article.

## And IPv6?

IPv6 addresses are 128 bits long, written in hexadecimal: 2001 db8 port 12 port 34 port 20 slash 64. The slash means the same thing. What changes is that you stop counting: a normal subnet is always a slash 64, which holds more addresses than you could ever use. Every rule in this article about neighbours and routers still applies.

## Choosing a Range.

Subnets are easy to create and hard to change, since every machine and every firewall rule in them knows the old numbers. Four decisions are worth making slowly.

1. Don't overlap with anything you might connect to. Two networks that use the same addresses can't simply be joined, because 10 dot 0 dot 1 dot 5 would mean two machines. That includes other teams, offices, partners, and the home networks that people connect to a virtual private network (VPN) from, which are often 192 dot 168 dot 0 dot 0 slash 24 or 192 dot 168 dot 1 dot 0 slash 24. Keep one list of every range in use, in Git, and take new ones from it.

2. Leave room. Give each environment a large block and use only part of it. A slash 16 split into slash 20s gives you 16 subnets of 4,096. Private addresses are free, and renumbering isn't.

3. Count the Pods. Kubernetes gives every Pod its own address. On some clouds those come out of your subnet, so 20 Nodes with 30 Pods each need more than 600 addresses, and that's before an upgrade starts extra Nodes. Kubernetes also needs its own ranges for Pods and Services, and those mustn't overlap with your network either.

4. Split along the lines you'll defend. A subnet is a natural place to put a firewall rule. Databases in one subnet and public load balancers in another lets you write only the application subnet may reach the databases once, instead of once for each machine.

This is a layout for one environment:

The page shows it.

A slash 20 can't start just anywhere. It has 4,096 addresses, so it starts at a multiple of that: 10 dot 20 dot 0 dot 0, 10 dot 20 dot 16 dot 0, 10 dot 20 dot 32 dot 0. In the third number that means counting in sixteens.

## Why This Matters for Platform Work.

Firewall and security group rules are written in CIDR. 203 dot 0 dot 113 dot 7 slash 32 lets in one machine. The same address with slash 8 lets in sixteen million. A rule for 0 dot 0 dot 0 dot 0 slash 0 lets in the world, and it's worth searching for that string in your configuration.

No free addresses looks like something else. A Pod stuck in Container Creating or an autoscaler that won't add Nodes can both come down to a full subnet. Network policies use the same notation when they allow traffic to something outside the cluster.

## Quick Recap.

Here are six questions and, for each one, the answer.

What does slash 24 mean?: The first 24 bits are the network, leaving 256 addresses.

Is slash 20 bigger or smaller?: Bigger. Each step down doubles the size.

How does a machine use it?: To decide: send directly, or through the router.

Which ranges are private?: 10 dot 0 dot 0 dot 0 slash 8, 172 dot 16 dot 0 dot 0 slash 12, 192 dot 168 dot 0 dot 0 slash 16.

One exact address?: slash 32.

The mistake you can't easily undo?: Overlapping with a network you'll need to connect to.
