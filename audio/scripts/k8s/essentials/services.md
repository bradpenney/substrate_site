---
title: "Services: How Your Apps Talk to Each Other"
---

Substrate. Kubernetes, Core Objects. Services: How Your Apps Talk to Each Other.

[pause 1]

An application made of several parts needs them to find each other: a frontend calls a backend API, the API calls a cache. On Kubernetes, the backend runs as a set of Pods that are replaced over time, each replacement with a new IP address, so there's no fixed address to put in the frontend's configuration. A Service provides one: a permanent name and virtual IP address for a group of Pods, which stays the same while the Pods behind it change.

What You'll Learn.

By the end of this article, you'll understand:

Why Pod IPs can't be used directly, and what a Service does instead. How a Service finds its Pods using labels and selectors, and why only ready Pods get traffic. The Service types (ClusterIP, NodePort, LoadBalancer, ExternalName) and when each fits. How other Pods find a Service by name, in the same namespace and in others.

Port-forwarding for reaching a Service from your own machine, and its limits. The kubectl commands for inspecting a Service and the Pods behind it.

In the figure: Two panels. Calling a Pod by IP: the frontend calls 10.42.0.5, but that Pod is gone and its replacement has the new address 10.42.0.17, so the hardcoded call breaks; Pods are replaced all the time and their IPs change. Calling a Service by name: the frontend calls backend-svc, which has a stable name and IP and forwards to whichever backend Pods exist now, at 10.42.0.9, 10.42.0.12 and 10.42.0.17.

## The Networking Problem Services Solve.

Pods are disposable: a rollout, an eviction or a node failure replaces them, and every replacement is a new Pod with a new IP address. (A container that crashes and restarts inside the same Pod keeps the Pod's IP; it's replacement that changes it.)

A frontend configured with 10 dot 42 dot 0 dot 5 breaks at the next rollout. Even an address that somehow tracked one Pod would send every request to that one Pod, instead of spreading them across all the replicas.

A Service fixes this with two stable things:

A virtual IP address, the ClusterIP, that doesn't change for the life of the Service. A DNS name to use in application configuration, such as backend-svc.

Behind them, Kubernetes keeps the list of Pods to send traffic to up to date, so the calling application never needs to know which Pods exist.

## How Services Find Pods: Labels and Selectors.

A Service doesn't hardcode Pod names or IPs: it uses label selectors to dynamically find matching Pods.

You give your Pods a label: app backend. You configure the Service to select Pods with app backend. Kubernetes watches for Pods with that label and sends the Service's traffic to the ones that are ready.

In the figure: A Service with selector app equals backend matches three Pods labeled app equals backend and ignores a Pod labeled app equals frontend. The Endpoint Slice controller lists every matching Pod in an Endpoint Slice: 10.42.0.5 and 10.42.0.12 on port 8080 are ready. The Pod at 10.42.0.9 matches the selector but is failing its readiness probe, so it stays listed, marked not ready. kube-proxy on every node reads the list and programs iptables or nftables rules for the ready Pods only, so a packet sent to the Service's Cluster IP is rewritten to one ready Pod IP.

When a Pod stops, or fails its readiness probe, it's removed from the Service's list; when a new matching Pod becomes ready, it's added. Nobody edits the list by hand.

Deployments, NetworkPolicies and kubectl get dash L select Pods the same way. Labels and Selectors covers the rest: set-based selectors, the recommended label set, and how labels should be designed.

What's actually doing the work.

No proxy process sits in the request path of a ClusterIP Service. The virtual IP isn't assigned to any machine; it exists only as rules in each node's kernel. Two components maintain it:

The EndpointSlice controller watches the Pods matching the Service's selector and records their current IP:port pairs in EndpointSlice objects, marking each one ready or not. This is the live membership list: when a Pod's readiness probe fails, it's marked not ready here, which is why that Pod stops receiving traffic. (The older Endpoints object holds the same list and is deprecated since Kubernetes 1.33.)

kube-proxy runs on every node, watches those EndpointSlices, and programs the kernel, with iptables rules by default or nftables rules, so that a packet sent to the ClusterIP has its destination rewritten (DNAT, destination network address translation) to one of the ready Pods, chosen at random for each new connection. Some network plugins replace kube-proxy and do the same job themselves.

So a Service is bookkeeping in the cluster plus kernel rules on every node. When traffic isn't spreading the way you expect, or a Pod you thought was gone still gets requests, this is the layer to check, starting with the EndpointSlices.

## Service Types.

A Service's type decides who can reach it, and how.

There are four to cover here: ClusterIP, NodePort, LoadBalancer, and ExternalName.

First: ClusterIP (default).

It's the narrowest exposure. The address only works from inside the cluster: other Pods can reach it, nothing outside can.

When to use it: anything that only other parts of your application need to call.

Gets a stable cluster-internal IP (for example, 10 dot 96 dot 45 dot 123). Reachable by DNS name from within the cluster (for example, backend-svc). Not reachable from outside the cluster. Reachable from Pods in every namespace by default. Internal isn't a security boundary between teams; NetworkPolicies are what restrict which Pods may connect.

Example: A backend API only your frontend calls. An internal cache. A worker queue processor.

Next: NodePort.

It opens the same port on every node's IP address and forwards it to the Service, so anything that can reach a node can reach the Service.

When to use it: rarely on its own. It's the building block most LoadBalancer implementations use underneath, and a stopgap for testing.

Port range: 30000 to 32767 by default, allocated by the cluster unless you pick one. Reachable at less than Node IP greater than colon less than Node Port greater than, on every node, including nodes running none of the Service's Pods. Callers have to know node addresses, which change as nodes are replaced, and the port is open on every node's firewall.

Next: LoadBalancer.

It asks the platform for a real load balancer with its own address in front of the Service.

When to use it: exposing a Service outside the cluster, usually just the cluster's one entry point (a Gateway or Ingress controller) rather than each application.

In a cloud, the provider creates a network load balancer (on AWS, an NLB, or a Classic Load Balancer on older setups), which costs money for each one. The address can be public or private, depending on how the Service is annotated. On your own hardware, something in the cluster has to fulfill the request: MetalLB, or the load balancer feature of a network plugin such as Cilium. Without one, the Service waits with EXTERNAL-IP pending forever.

What gets created, and why one per application gets expensive, is covered in LoadBalancer Services.

Last: ExternalName.

It gives something outside the cluster a Service name inside it. There are no Pods and no selector; the cluster's DNS answers the Service's name with another DNS name.

When to use it: to give in-cluster callers one stable name for an external dependency (a managed database, a partner's API) that can later be repointed without touching every caller.

spec dot external Name db dot example dot com makes backend-db resolve to db dot example dot com (a DNS CNAME record). Nothing is proxied: callers connect to the external host directly. HTTP and TLS can break: the client still sends the Service's name as the hostname, which the external server won't recognize or have a certificate for.

## Creating a ClusterIP Service.

ClusterIP is the type almost every application uses: a stable internal address for Pods that other Pods call.

Note one. The Service's name becomes its DNS name: other Pods call backend-svc.

Note two. ClusterIP is the default, so type can be left out.

Note three. Sends traffic to ready Pods labeled app backend.

Note four. The port the Service listens on, which callers connect to.

Note five. The port the Pods listen on, which can differ from port. It can also name a port (target Port http) declared in the Pod's container Port list, so the Pod's port number can change without editing the Service.

type, selector and ports are three of the many fields on Service Spec, core or v1/types.go in the Kubernetes API source. The same struct holds external Traffic Policy, session Affinity and the dual-stack ip Families fields, which this article doesn't cover. One detail is visible in the type itself: Selector is a plain map string string, so a Service can only match labels by exact value, never with the set-based expressions Deployments allow.

Once the Service exists, the cluster's DNS resolves its name. How much of the name a caller needs depends on where the caller is:

A Pod in the same namespace: backend-svc.

A Pod in another namespace: backend-svc dot dev-yourteam.

Anywhere in the cluster, unambiguous: backend-svc dot dev-yourteam dot svc dot cluster dot local.

The short name works only within the namespace because each Pod's DNS configuration searches its own namespace first. (cluster dot local is the default cluster domain; some clusters use a different one.)

A Service can also be headless: with cluster IP None, it gets no virtual IP, and its DNS name returns the IP addresses of the ready Pods themselves. Applications that need to reach each Pod individually, such as the members of a database cluster, use this instead of load-balanced traffic.

## Port-Forwarding: Local Development Access.

To call a ClusterIP Service from your own machine during development, kubectl port-forward opens a tunnel from a local port into the cluster.

Requests to localhost port 8080 now reach the application in the cluster. You name the Service's port (80); the output shows the Pod port it maps to (8080, the target Port).

A warning: A port-forward reaches one Pod, not the Service.

kubectl port-forward service slash, uses the Service only to pick one of its Pods when it starts, then forwards every connection to that Pod: no spreading across replicas, and no readiness checks. If that Pod is deleted, the forward ends and has to be restarted. It's a debugging tunnel, and it runs until you press Ctrl C. Essential kubectl Commands covers the details.

## Essential kubectl Commands.

Three read-only commands answer most questions about a Service:

Safe (Read-Only):

Kubectl get svc. List the Services in the current namespace.

Kubectl describe service backend-svc. One Service in detail: type, selector, ports and the addresses behind it.

The EndpointSlices for one Service: the address of every Pod its selector matches, ready or not. Every slice carries the label kubernetes dot io slash service-name, which is how to find a Service's slices.

When a Service exists but traffic reaches nothing, there are two usual causes. If its selector matches no Pods, the slice is empty and ENDPOINTS shows unset. If it matches Pods that aren't ready, their addresses are listed, but marked not ready, and kubectl describe endpointslice shows Ready false against each one. Exercise 3 below works through both.

## Quick Recap.

Here are nine concepts and, for each one, what to know.

Service: A stable virtual IP and DNS name for a changing group of Pods.

ClusterIP: The default; reachable from inside the cluster only, from every namespace.

NodePort: A port on every node's IP; mostly a building block for load balancers.

LoadBalancer: A real load balancer in front of the Service: cloud-provided, or MetalLB on your own hardware.

ExternalName: A Service name that resolves to a DNS name outside the cluster.

Selector: Exact label matches only; a Pod needs every key and value in it.

EndpointSlice: The Pod addresses behind a Service, each marked ready or not; only ready ones get traffic.

DNS name: name in the same namespace, name dot namespace from another.

Port-forwarding: A local tunnel to one Pod behind the Service, for debugging.
