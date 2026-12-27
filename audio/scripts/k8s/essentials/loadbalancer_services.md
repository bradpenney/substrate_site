---
title: "LoadBalancer Services: From Cloud to Bare Metal"
---

Substrate. Kubernetes, Getting Traffic In. LoadBalancer Services: From Cloud to Bare Metal.

[pause 1]

A ClusterIP Service gives an application a stable address that only works inside the cluster. Other Pods can reach it; a browser outside can't, and kubectl port-forward is a debugging tunnel, not a way to serve users. Getting traffic in from outside starts with one field: a Service's type Load Balancer.

What that field does depends on where the cluster runs. On a managed cloud cluster, kubectl get svc shows an external IP a minute or two after the apply, and the cloud account has a new monthly charge. On a cluster in your own datacenter, the same manifest produces nothing: EXTERNAL-IP says pending and stays that way.

Both outcomes have the same cause. type Load Balancer is a request, and Kubernetes itself ships nothing that fulfills it; something else has to. This article follows the request end to end: who fulfills it in a cloud, the three layers every fulfillment builds on, how MetalLB fulfills it on your own hardware, and what the resulting load balancer can and can't do.

What You'll Learn.

By the end of this article, you'll understand:

Why type Load Balancer is a request, and who fulfills it where. The full traffic path: how the external load balancer, NodePorts and ClusterIP stack on each other. MetalLB in depth: how bare-metal clusters answer for an external IP, in Layer 2 or Border Gateway Protocol (BGP) mode.

external Traffic Policy: the trade between an extra hop and the real client IP. Why production clusters don't run one LoadBalancer per app: cost, IP addresses, and the front-door pattern.

In the figure: A client on the internet sends traffic to the external IP 203.0.113.10, which lives on a load balancer outside the Pods: a cloud load balancer, or Metal LB on bare metal. The load balancer forwards to Node Port 31672 on any node. On each node, kube-proxy's Cluster IP rules pick a Pod, which may be on another node. Each layer is built on the one below: Load Balancer, then Node Port, then Cluster IP.

## In the Cloud: One Field, One API Call.

Kubernetes itself can't create an external IP: nothing inside the cluster owns address space the outside world can route to. What it can do is record the request and let something fulfill it: the same declare-and-reconcile pattern behind everything else in Kubernetes. On a managed cloud cluster, that something is the cloud controller manager: a control-plane loop that watches Service objects, and when one requests type Load Balancer, calls the cloud provider's API to create a real, external Layer 4 (L4) load balancer, one that forwards TCP and UDP connections without reading them, pointed at your cluster.

Note one. The request: build me a load balancer. Everything else happens outside the cluster, asynchronously.

Note two. The same selector mechanics as every Service. The LoadBalancer type adds external reachability; it doesn't change how Pods are found.

Note three. The port the external load balancer listens on. Port 80 here means external-ip works with no port in the URL.

Apply it and watch the asynchronous part play out:

Caution (Modifies Resources): in a cloud, this creates a billed load balancer.

Kubectl get svc web-lb. pending is normal at first, while the cloud builds. The Service object exists; the infrastructure doesn't yet.

Kubectl get svc web-lb dash dash watch. When the cloud API finishes (typically 1 to 3 minutes), the controller writes the result back into the Service's status, and EXTERNAL-IP fills in.

That write-back makes the Service object the declarative record of a piece of cloud infrastructure, which cuts both ways.

Danger: Deleting the Service deletes the cloud load balancer.

Deleting the Service, with kubectl delete or by removing it from the Git repository Flux applies, also makes the cloud controller tear down the external load balancer and release its public IP. If DNS points at that IP, the application is down, and the IP may be handed to someone else's workload. Recovering means a new load balancer, a new IP, a DNS update and a TTL wait. If an address must outlive the Service, reserve a static IP with the cloud provider and reference it in the Service (each provider has its own annotation for this).

A public load balancer is also reachable by the whole internet unless you say otherwise. spec dot load Balancer Source Ranges lists the client address ranges allowed in (for example, 198 dot 51 dot 100 dot 0 slash 24 for an office network); most cloud providers turn it into firewall rules on the load balancer, and MetalLB leaves it to kube-proxy's node rules. For a Service that only your own network should reach, providers also offer an internal load balancer, with a private address, selected by an annotation.

## It's Services All the Way Down.

Look again at that PORT S column: 80 port 31672 slash TCP. You never asked for port 31672; Kubernetes allocated it. That's because a LoadBalancer Service is built on top of the other two Service types, not beside them:

ClusterIP: the in-cluster virtual IP and kube-proxy routing from Services. Still there, still how Pods are reached. NodePort: Kubernetes also opens a high port (30000 to 32767) on every node for this Service. Traffic arriving at any node on that port goes into the ClusterIP layer.

The cloud load balancer: it lives outside the cluster, and usually can't reach Pod or ClusterIP addresses. The stable targets it can see are the nodes, so it forwards to the NodePort, and the cluster takes it from there.

So the cloud load balancer's job is get traffic to any node, and kube-proxy's job is get it from the node to a Pod: two load-balancing layers, stacked, which matters below.

Some clouds can skip the middle layer. Where Pods have addresses on the cloud's own network, the load balancer can send traffic straight to Pod IPs: on AWS, for example, the AWS Load Balancer Controller does this for a Service annotated with the ip target type. The NodePort hop, and the source-address problem it causes, disappear. The layered model is still the default, and the one MetalLB uses.

## On Your Own Metal: MetalLB Makes You the Provider.

Clusters on your own hardware (k0s on your own machines, OpenShift in your datacenter, three servers in a rack) have no cloud controller, so a type Load Balancer Service sits at pending forever: the request is recorded, and nothing is listening for it. MetalLB is the standard way to fulfill it. Some platforms bring their own (F5, VMware NSX, kube-vip, or a network plugin's load balancer feature such as Cilium's), but MetalLB is the common default, and the clearest view of the actual problem.

It's two problems:

Assignment: deciding which IP a Service gets. This part is easy: MetalLB's controller hands out addresses from a pool you define. Announcement: making the physical network deliver packets for that IP to the cluster. This is the part a cloud hides: an IP is just a number until some machine on the network claims it.

Both are configured declaratively, with custom resources (objects whose types MetalLB adds to the API through CustomResourceDefinitions, CRDs):

Note one. Addresses MetalLB may assign: real IPs on your local network, outside your DHCP server's range so nothing else is ever given them. The range is an agreement between you and whoever runs the network.

Note two. Announce this pool's addresses in Layer 2 mode. Replacing this object with a BGP Advertisement (plus a BGP Peer) announces them over BGP instead.

With that applied, the same web-lb dot yaml gets 192 dot 168 dot 10 dot 240 in EXTERNAL-IP within seconds: the same Service manifest, a different fulfiller. If a cluster has more than one fulfiller (MetalLB for the local network, a second one for something else), a Service picks one with spec dot load Balancer Class, which can't be changed after the Service is created. The interesting engineering is in how the announcement works, and MetalLB has two modes:

There are two to cover here.

First: Layer 2 mode: one node answers for the IP.

MetalLB runs a speaker on every node (a DaemonSet, which puts one Pod on each node). In Layer 2 (L2) mode, the speakers elect one node per Service IP, and that node answers Address Resolution Protocol (ARP) requests for it (on IPv6, Neighbor Discovery Protocol, NDP): when anything on the local network asks who has 192 dot 168 dot 10 dot 240? the elected node replies me. All traffic for that Service arrives at that one node, and from there the layers above, kube-proxy's rules, spread it to Pods anywhere in the cluster.

What that means:

It is failover, not load balancing. One node carries all ingress traffic for the Service; its NIC is the ceiling. (Different Services elect different leaders, so a cluster's Services spread out, but each individual Service bottlenecks on one node.) Failover is measured in seconds. If the leader dies, the remaining speakers detect it (via memberlist gossip), elect a new leader, and broadcast gratuitous ARP so every device on the LAN updates its cache to the new node's MAC. Clients see a brief stall, not a permanent outage.

It requires nothing from your network. No router config, no protocols: any flat LAN works. This is why L2 is the default answer for homelabs and small on-prem clusters.

Second: BGP mode: the routers spread the load.

In BGP mode, each speaker opens a BGP session with your routers (configured in a BGP Peer resource: the router's IP and Autonomous System Number, ASN, and the cluster's own ASN) and advertises a route: the Service IP is reachable through me. Every node advertises the same IP, so the router sees several equal paths and uses Equal-Cost Multi-Path routing (ECMP), hashing each connection onto one of them.

What that buys and costs:

True multi-node load balancing. Traffic for one Service enters through many nodes simultaneously, with no single-NIC ceiling. This is the datacenter answer, and it's the same technique cloud providers use internally. It requires the network to participate. You need BGP-capable routers and someone (possibly you) willing to peer them with the cluster: the network team is now part of your deployment.

The sharp edge: ECMP re-hashing. When the set of advertising nodes changes (node down, Pod moved under external Traffic Policy Local), routers re-hash flows, and long-lived connections through re-mapped paths get reset. Short-lived HTTP barely notices; hours-long connections do.

The decision rule falls out of the mechanics: L2 for simplicity (any network, zero router config, single-node throughput per Service), BGP for scale (multi-node throughput, at the price of running real routing). And external Traffic Policy composes with both, the same way as in the cloud: with Local, MetalLB only announces from nodes actually hosting a ready Pod (leader eligibility in L2, route advertisement in BGP), so client IPs survive.

A tip: MetalLB is the better teacher.

MetalLB makes you decide what a cloud decides for you: address pools, ARP, which machine answers for an IP, what routers do with equal-cost paths. A cloud LoadBalancer is the same story with the answers filled in by someone else's network team, so understanding MetalLB means understanding what type Load Balancer means everywhere.

## IP or Hostname: What You'll Point DNS At.

However the request got fulfilled (cloud API or MetalLB), it ends the same way: a value in EXTERNAL-IP. What kind of value differs by fulfiller, and it decides which DNS record you create:

GCP and Azure hand you an IP address (203 dot 0 dot 113 dot 42): the kind of value a DNS A record points at. AWS hands you a hostname (a1b2c3-1234 dot elb dot amazonaws dot com); AWS moves the underlying IPs around, so you point a CNAME at it instead.

MetalLB always hands you an IP, an A record, with one on-prem wrinkle: it's an address on your network, so whether the internet can reach it depends on your edge (a firewall rule or port-forward at your router, not anything Kubernetes controls).

If those record types ring a bell, it's the DNS machinery showing up in kubectl output. Pointing your domain at this value, and keeping it pointed automatically, is its own automation story; for now, note which kind of value your setup gives you.

## external Traffic Policy: The Extra Hop versus the Real Client.

The two stacked load-balancing layers force a choice. When the load balancer sends traffic to a node, the Pod it ends up at might be on a different node, so kube-proxy forwards it on, and to make the reply come back the same way it rewrites the source address (source network address translation, SNAT). The application then sees a node's internal IP as the client; the real caller's address is gone.

The external Traffic Policy field picks your trade:

Routing: for Cluster (default), Any node accepts traffic, forwards anywhere; for Local, A node only accepts traffic for Pods it hosts.

Client IP: for Cluster (default), Lost (SNAT rewrites it); for Local, Preserved: the app sees the real caller.

Extra hop: for Cluster (default), Possible (node to node); for Local, Never.

Load spread: for Cluster (default), Even across all Pods; for Local, Only as even as your Pod placement.

LB health checks: for Cluster (default), Every node passes; for Local, Nodes without a Pod deliberately fail.

Local is what you want when the application needs the caller's address: per-IP rate limiting, allowlists, honest access logs. The catch is placement: with three Pods on two nodes of a six-node cluster, four nodes fail the cloud load balancer's health checks by design, which is the mechanism working, not an outage. With Local, spread the Pods across nodes (a node with two Pods still gets the same share of traffic as a node with one).

## What This Load Balancer Won't Do.

What the cloud builds is a Layer 4 load balancer: it moves TCP connections to nodes. The L4 versus L7 distinction draws the boundary precisely:

No TLS termination. Port 443 traffic arrives at your Pods still encrypted; something in the cluster must hold the certificate and do the handshake. No routing. It can't send slash api one place and slash another, or tell app dot example dot com from admin dot example dot com. Connections in, connections out.

No auth, no rate limits, no rewrites. It never reads an HTTP request, so it can't act on one.

And each LoadBalancer Service provisions its own cloud load balancer with its own public IP and its own monthly cost. Twenty microservices as twenty LoadBalancer Services means twenty cloud load balancers: twenty charges and twenty addresses to manage and secure.

Production clusters converge on the same shape: one LoadBalancer Service, pointed at an in-cluster L7 router that handles TLS, hostname and path routing, and policy for every app behind it. You build that shared entrance with Gateway API. You still need one type Load Balancer Service, because that's how the router itself is exposed. (A dedicated LB per Service still earns its keep for raw non-HTTP TCP, such as a message broker's protocol, where L7 routing can't help.)

## Common Pitfalls.

There are five to cover here.

First: EXTERNAL-IP stuck on pending.

Minutes are normal; forever means nothing is fulfilling the request. On bare metal with no MetalLB (or on kind or minikube), that's expected: install and configure the fulfiller (see the MetalLB section). With MetalLB installed, pending usually means the address pool is exhausted or missing; check kubectl get ipaddresspool dash N metallb-system and the Service's events. On a managed cloud cluster, it points at the cloud controller's permissions or configuration; the events in kubectl describe svc web-lb say what failed.

Next: One node carries all the traffic (MetalLB L2).

Every packet for the Service lands on the same node while the others sit idle. That's Layer 2 mode working as designed: one elected node answers ARP for the Service IP, and its NIC is the Service's throughput ceiling. If a single Service is outgrowing one node's bandwidth, the fix isn't tuning L2; it's BGP mode, where every node advertises the IP and the routers spread connections across them.

Next: Every request logs the same client IP.

Your access logs show one internal IP (or a node's IP) for all callers. That's external Traffic Policy Cluster doing SNAT on the node-to-node hop: the real client address was rewritten in transit. Switch the Service to Local (and accept the placement caveats above), and the application sees genuine caller IPs again.

Next: The cloud console shows unhealthy nodes.

Half your nodes are failing the cloud LB's health checks, but nothing is wrong with them. With external Traffic Policy Local, nodes that don't host a Pod for this Service fail the health check on purpose: that's how the LB learns where it's allowed to send traffic. Only investigate if a node that does host a ready Pod is marked unhealthy.

Last: Which nodes belong in the target pool?

Hand-building the front end (an external HAProxy pointed at NodePorts, say) raises a question managed clouds answer for you: which nodes should the balancer target? Not a dedicated control plane. User traffic doesn't belong on the machines running etcd and the API server: an ingress spike shouldn't threaten cluster control, and on managed clouds you don't own those nodes anyway. Target the nodes where the Pods behind the Service are eligible to run, which usually means all workers, and let health checks trim the set: with external Traffic Policy Local, nodes without a local Pod exclude themselves. (Small clusters whose managers are untainted and double as workers get a pragmatic pass; there, the managers are the worker pool.)

## Quick Recap.

The page has a table here of eleven concepts. For each one, it gives what to know.
