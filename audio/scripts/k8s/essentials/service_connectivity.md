---
title: "A Service That Doesn't Answer"
---

Substrate. Kubernetes, Troubleshooting. A Service That Doesn't Answer.

[pause 1]

The Pods say Running, the Service exists, and requests to it hang or are refused. Nothing in kubectl get is red. A Service has no health of its own to report: it's a query for Pods plus a port number, and Kubernetes accepts one that matches nothing without complaint.

The query's result is recorded, though, in an object called an EndpointSlice. This article reads that one object to sort the failure into one of four causes, in the order they're quickest to rule out: no Pods matched, Pods matched but aren't ready, the port is wrong, or the Service is right and something else blocks the path. It builds on Services and picks up where Diagnosing Pod Failure States stops, at a Pod that is running.

What You'll Learn.

By the end of this article, you'll be able to:

Tell four different Service failures apart from two read-only commands. Explain why Running Pods can receive no traffic. Test a Service one hop at a time, from the container outward. Fix the cause in the manifest so that it stays fixed.

In the figure: Decision chart starting from kubectl get endpointslices. No addresses listed: the selector matches no Pod, so compare labels. Addresses listed but describe service shows none: the Pods aren't ready, so read the readiness probe. Addresses but no port: the Service names a port the Pod doesn't have. Addresses and a port, and still no answer: test the Pod directly, then look at the port number, network policies and DNS.

## Two Commands First.

Both commands are read-only, and between them they separate the first three causes. The examples use a Service named backend-svc in a namespace named shop, in front of three Pods:

The addresses the Service's selector found, ready or not. Kubernetes puts the label kubernetes dot io slash service-name on every slice, so this finds the ones for one Service.

The Selector, Target Port and Endpoints lines matter here. Endpoints lists only the ready addresses.

The first command counts every match and the second counts only the ready ones, so comparing them tells you a lot. A healthy Service shows the same Pods in both:

The page shows it.

A tip: kubectl get endpoints.

Older guides use kubectl get endpoints. It still works, but the Endpoints API has been deprecated since Kubernetes 1.33 and prints a warning saying so. EndpointSlices replaced it.

## Cause 1: The Selector Matches Nothing.

When the query finds no Pods, the slice exists and is empty:

The page shows it.

The next step is to put what the Service asks for beside what the Pods carry:

For example open brace app colon api close brace.

Kubectl get pods dash N shop dash dash show labels. For example app equals backend. The two don't agree, and that's the fault.

Three mistakes account for nearly all of these:

Different words, or different case. app Backend and app backend are different values. One label too many in the selector. Every pair must match. A selector of app backend and version 1 dot 0 skips a Pod that carries only the first. The wrong namespace. A Service only ever selects Pods in its own namespace, however well the labels agree.

If kubectl get pods lists nothing at all, the Service is fine and the Deployment is the problem.

## Cause 2: The Pods Aren't Ready.

Here the slice lists addresses, and describe service lists none:

The page shows it.

The selector did its job. The Pods' readiness probe is failing, so Kubernetes keeps their addresses on record and sends them nothing. Running in the STATUS column says only that a container started; the READY column is the one that counts here:

Kubectl get pods dash N shop. 0 slash 1 under READY, with Running beside it, confirms it.

The Events at the bottom record each failed probe and the reason: a refused connection, a timeout, or a status code such as 503.

A failing readiness probe is often telling the truth. An application that reports not ready because its database is unreachable has a database problem, and loosening the probe would only send users to an application that can't serve them.

## Cause 3: The Port Is Wrong.

A Service has two ports, and the second one causes the trouble. port is what clients connect to; target Port is where the traffic goes on the Pod, given as a number or as the name of a container port. A wrong name and a wrong number fail differently.

A name the Pod doesn't have leaves the addresses in place with no port beside them:

The page shows it.

A wrong number looks perfectly healthy:

The page shows it.

Kubernetes can't know which port a program listens on, so it believes the number it was given. Connections are refused, because nothing on the Pod is listening on 9999. This is a good argument for named ports: the name is defined once, beside the container, and a mismatch shows up in the slice instead of only in production.

## Cause 4: The Service Is Fine.

Addresses are listed, they're ready, and the port agrees with the manifest. The fault is now somewhere along the path, and the way to find it is to test one hop at a time, starting closest to the application:

In the figure: Four hops tested from the application outward. One: port-forward to the Pod; if it fails, the application or its port is at fault. Two: from another Pod to the Pod's IP address; if it fails, a network policy or the network between Nodes. Three: from another Pod to the Service's IP address; if it fails, kube-proxy or the port. Four: from another Pod to the Service's name; if it fails, DNS or the wrong namespace in the name.

A tunnel from your machine straight to the Pod.

Curl dash I localhost port 8080 slash ready. Run in a second terminal. No answer means the application isn't listening on that port, or listens only on some other address.

The remaining hops have to start inside the cluster, from a Pod with curl in it, ideally in the namespace of the client that's failing:

A temporary Pod, deleted when the shell exits. A namespace that enforces the restricted Pod Security Standard refuses it unless it sets a security context.

Here are four first test to fails and, for each one, where to look.

Hop 1, the Pod by port-forward: The application: is it running, and on which port and address does it listen?

Hop 2, the Pod's address: A network policy on either side, or the network between Nodes.

Hop 3, the Service's address: The Service's port, or kube-proxy on that Node.

Hop 4, the Service's name: The Domain Name System (DNS), or a short name used from another namespace.

Hop 1 can mislead in one case. kubectl port-forward connects to the Pod's own loopback address, so an application listening only on 127 dot 0 dot 0 dot 1 passes hop 1 and fails hop 2. It needs to listen on 0 dot 0 dot 0 dot 0 (or double colon) to be reachable from anywhere else.

A refusal and a timeout are different clues as well. Connection refused means the packet arrived and nothing was listening. A timeout usually means something dropped it on the way, which is how a network policy behaves.

## Fix It in the Manifest.

Whichever side is wrong, correct it in the file it came from, then let it roll out the usual way. kubectl edit or kubectl patch on a live Service works for a few minutes, until the next GitOps reconciliation puts the broken version back.

Changing a Service's selector is safe to do in place. Changing a Deployment's isn't possible: spec dot selector can't be edited after creation, so when the labels disagree, the Service is usually the side to change.

## Quick Recap.

Here are four get endpointslices showses and, for each one, the describe service endpoints and the cause.

No addresses: describe service endpoints, Empty; cause, The selector matches no Pod in this namespace.

Addresses and a port: describe service endpoints, Empty; cause, The Pods aren't ready.

Addresses, no port: describe service endpoints, Addresses, no port; cause, target Port names a port the Pod doesn't have.

Addresses and a port: describe service endpoints, The same; cause, A wrong port number, a network policy, or DNS: test hop by hop.
