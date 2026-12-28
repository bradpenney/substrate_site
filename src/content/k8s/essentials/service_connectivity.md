---
title: "Kubernetes Service Not Working? Four Causes, One Command"
heading: "A Service That Doesn't Answer"
description: "The Pods are running but the Service doesn't answer. Read its EndpointSlice to tell a wrong selector, unready Pods, a wrong port and a blocked path apart."
date: "2026-12-28 07:25"
reviewed: "2026-12-28"
level: Essentials
---

The Pods say `Running`, the Service exists, and requests to it hang or are refused. Nothing in `kubectl get` is red. A Service has no health of its own to report: it's a query for Pods plus a port number, and Kubernetes accepts one that matches nothing without complaint.

The query's *result* is recorded, though, in an object called an EndpointSlice. This article reads that one object to sort the failure into one of four causes, in the order they're quickest to rule out: no Pods matched, Pods matched but aren't ready, the port is wrong, or the Service is right and something else blocks the path. It builds on [Services](/k8s/essentials/services/) and picks up where [Diagnosing Pod Failure States](/k8s/essentials/pod_failure_states/) stops, at a Pod that is running.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Tell four different Service failures apart from two read-only commands
- Explain why `Running` Pods can receive no traffic
- Test a Service one hop at a time, from the container outward
- Fix the cause in the manifest so that it stays fixed
:::

<figure>
<img src="/images/k8s/service_connectivity/four_answers.svg" alt="Decision chart starting from kubectl get endpointslices. No addresses listed: the selector matches no Pod, so compare labels. Addresses listed but describe service shows none: the Pods aren't ready, so read the readiness probe. Addresses but no port: the Service names a port the Pod doesn't have. Addresses and a port, and still no answer: test the Pod directly, then look at the port number, network policies and DNS." loading="lazy">
<figcaption>Four causes, four different pictures in the same object.</figcaption>
</figure>

## Two Commands First

Both commands are read-only, and between them they separate the first three causes. The examples use a Service named `backend-svc` in a namespace named `shop`, in front of three Pods:

```bash title="The two commands"
kubectl get endpointslices -n shop -l kubernetes.io/service-name=backend-svc  # (1)!
kubectl describe service backend-svc -n shop  # (2)!
```

1. The addresses the Service's selector found, **ready or not**. Kubernetes puts the label `kubernetes.io/service-name` on every slice, so this finds the ones for one Service.
2. The `Selector`, `TargetPort` and `Endpoints` lines matter here. `Endpoints` lists only the **ready** addresses.

The first command counts every match and the second counts only the ready ones, so comparing them tells you a lot. A healthy Service shows the same Pods in both:

```text title="A healthy Service"
NAME                ADDRESSTYPE   PORTS   ENDPOINTS                       AGE
backend-svc-srchb   IPv4          8080    10.1.0.13,10.1.0.12,10.1.0.11   64s

Selector:                 app=backend
TargetPort:               http/TCP
Endpoints:                10.1.0.13:8080,10.1.0.12:8080,10.1.0.11:8080
```

:::tip[`kubectl get endpoints`]
Older guides use `kubectl get endpoints`. It still works, but the Endpoints API has been deprecated since Kubernetes 1.33 and prints a warning saying so. EndpointSlices replaced it.
:::

## Cause 1: The Selector Matches Nothing

When the query finds no Pods, the slice exists and is empty:

```text title="No Pod matched"
NAME                ADDRESSTYPE   PORTS     ENDPOINTS   AGE
backend-svc-srchb   IPv4          <unset>   <unset>     4s
```

The next step is to put what the Service asks for beside what the Pods carry:

```bash title="Compare the selector with the labels"
kubectl get service backend-svc -n shop -o jsonpath='{.spec.selector}'  # (1)!
kubectl get pods -n shop --show-labels  # (2)!
```

1. For example `{"app":"api"}`.
2. For example `app=backend`. The two don't agree, and that's the fault.

Three mistakes account for nearly all of these:

- **Different words, or different case.** `app: Backend` and `app: backend` are different values.
- **One label too many in the selector.** Every pair must match. A selector of `app: backend` and `version: "1.0"` skips a Pod that carries only the first.
- **The wrong namespace.** A Service only ever selects Pods in its own namespace, however well the labels agree.

If `kubectl get pods` lists nothing at all, the Service is fine and the Deployment is the problem.

## Cause 2: The Pods Aren't Ready

Here the slice lists addresses, and `describe service` lists none:

```text title="Matched, but not ready"
NAME                ADDRESSTYPE   PORTS   ENDPOINTS                       AGE
backend-svc-srchb   IPv4          8080    10.1.0.13,10.1.0.12,10.1.0.11   61s

Endpoints:
```

The selector did its job. The Pods' [readiness probe](/k8s/essentials/probes/) is failing, so Kubernetes keeps their addresses on record and sends them nothing. `Running` in the `STATUS` column says only that a container started; the `READY` column is the one that counts here:

```bash title="Find out why they aren't ready"
kubectl get pods -n shop  # (1)!
kubectl describe pod <pod-name> -n shop  # (2)!
```

1. `0/1` under `READY`, with `Running` beside it, confirms it.
2. The Events at the bottom record each failed probe and the reason: a refused connection, a timeout, or a status code such as `503`.

A failing readiness probe is often telling the truth. An application that reports "not ready" because its database is unreachable has a database problem, and loosening the probe would only send users to an application that can't serve them.

## Cause 3: The Port Is Wrong

A Service has two ports, and the second one causes the trouble. `port` is what clients connect to; `targetPort` is where the traffic goes on the Pod, given as a number or as the name of a container port. A wrong name and a wrong number fail differently.

**A name the Pod doesn't have** leaves the addresses in place with no port beside them:

```text title="targetPort: web, but the container's port is named http"
NAME                ADDRESSTYPE   PORTS     ENDPOINTS                       AGE
backend-svc-srchb   IPv4          <unset>   10.1.0.11,10.1.0.12,10.1.0.13   67s
```

**A wrong number** looks perfectly healthy:

```text title="targetPort: 9999, but the application listens on 8080"
NAME                ADDRESSTYPE   PORTS   ENDPOINTS                       AGE
backend-svc-srchb   IPv4          9999    10.1.0.13,10.1.0.11,10.1.0.12   70s
```

Kubernetes can't know which port a program listens on, so it believes the number it was given. Connections are refused, because nothing on the Pod is listening on 9999. This is a good argument for named ports: the name is defined once, beside the container, and a mismatch shows up in the slice instead of only in production.

## Cause 4: The Service Is Fine

Addresses are listed, they're ready, and the port agrees with the manifest. The fault is now somewhere along the path, and the way to find it is to test one hop at a time, starting closest to the application:

<figure>
<img src="/images/k8s/service_connectivity/hop_by_hop.svg" alt="Four hops tested from the application outward. One: port-forward to the Pod; if it fails, the application or its port is at fault. Two: from another Pod to the Pod's IP address; if it fails, a network policy or the network between Nodes. Three: from another Pod to the Service's IP address; if it fails, kube-proxy or the port. Four: from another Pod to the Service's name; if it fails, DNS or the wrong namespace in the name." loading="lazy">
<figcaption>The first test that fails names the layer at fault.</figcaption>
</figure>

```bash title="Hop 1: the application, with no Service involved"
kubectl port-forward -n shop pod/<pod-name> 8080:8080  # (1)!
curl -i http://localhost:8080/ready  # (2)!
```

1. A tunnel from your machine straight to the Pod.
2. Run in a second terminal. No answer means the application isn't listening on that port, or listens only on some other address.

The remaining hops have to start inside the cluster, from a Pod with `curl` in it, ideally in the namespace of the client that's failing:

```bash title="Hops 2 to 4: from inside the cluster"
kubectl run nettest -n shop --rm -it --restart=Never --image=curlimages/curl:8.17.0 -- sh  # (1)!
curl -m 5 http://10.1.0.11:8080/ready                  # hop 2: the Pod's address
curl -m 5 http://10.0.0.188/ready                      # hop 3: the Service's address
curl -m 5 http://backend-svc.shop.svc.cluster.local/ready  # hop 4: the Service's name
```

1. A temporary Pod, deleted when the shell exits. A namespace that enforces the restricted [Pod Security Standard](/k8s/essentials/pod_security_standards/) refuses it unless it sets a security context.

| First test to fail | Where to look |
|---|---|
| Hop 1, the Pod by port-forward | The application: is it running, and on which port and address does it listen? |
| Hop 2, the Pod's address | A [network policy](/k8s/essentials/network_policies/) on either side, or the network between Nodes |
| Hop 3, the Service's address | The Service's `port`, or `kube-proxy` on that Node |
| Hop 4, the Service's name | The Domain Name System (DNS), or a short name used from another namespace |

Hop 1 can mislead in one case. `kubectl port-forward` connects to the Pod's own loopback address, so an application listening only on `127.0.0.1` passes hop 1 and fails hop 2. It needs to listen on `0.0.0.0` (or `::`) to be reachable from anywhere else.

A refusal and a timeout are different clues as well. "Connection refused" means the packet arrived and nothing was listening. A timeout usually means something dropped it on the way, which is how a network policy behaves.

## Fix It in the Manifest

Whichever side is wrong, correct it in the file it came from, then let it roll out the usual way. `kubectl edit` or `kubectl patch` on a live Service works for a few minutes, until the next [GitOps](/gitops/day_one/what_is_gitops/) reconciliation puts the broken version back.

Changing a Service's selector is safe to do in place. Changing a Deployment's isn't possible: `spec.selector` can't be edited after creation, so when the labels disagree, the Service is usually the side to change.

## Practice Exercises

::::question[Exercise 1: Read the Slice]{collapsed}

`kubectl get endpointslices` shows three addresses and port `8080` for a Service. `kubectl describe service` shows an empty `Endpoints` line. A teammate suggests the selector is wrong. Is it?

:::tip[Solution]{collapsed}
No. A wrong selector would have found no addresses. Three were found, and none is ready: the slice lists every match, and `describe service` lists only the ready ones. The next command is `kubectl describe pod`, to read why the readiness probe is failing.
:::

::::

::::question[Exercise 2: Refused]{collapsed}

A Service shows three ready addresses with port `9090`. Every request gets "connection refused". The Pods' logs say `listening on :8080`. What's wrong, and why did nothing warn you?

:::tip[Solution]{collapsed}
`targetPort` is `9090` and the application listens on `8080`. The Pods are ready because the readiness probe has its own port setting and is checking the right one.

Kubernetes takes `targetPort` on trust, so there's nothing to warn about. Naming the container's port (`name: http`) and using `targetPort: http` in the Service means the number is written in one place only.
:::

::::

::::question[Exercise 3: Works From Here, Not From There]{collapsed}

`curl http://backend-svc/ready` works from a Pod in the `shop` namespace and fails with "could not resolve host" from a Pod in `web`. What's the smallest change that fixes the client?

:::tip[Solution]{collapsed}
Add the namespace: `http://backend-svc.shop/ready`. A short name is looked up in the client's own namespace first, and `web` has no Service named `backend-svc`. The full form is `backend-svc.shop.svc.cluster.local`.

If the name then resolves and the request times out, a network policy is the next suspect.
:::

::::

## Quick Recap

| `get endpointslices` shows | `describe service` Endpoints | Cause |
|---|---|---|
| No addresses | Empty | The selector matches no Pod in this namespace |
| Addresses and a port | Empty | The Pods aren't ready |
| Addresses, no port | Addresses, no port | `targetPort` names a port the Pod doesn't have |
| Addresses and a port | The same | A wrong port number, a network policy, or DNS: test hop by hop |

## What's Next

**[Resources Stuck in Terminating](/k8s/essentials/stuck_terminating/)**: the other failure that shows no error, an object that won't finish being deleted.

## Further Reading

### Official Documentation

- [Debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/): Kubernetes' own longer walkthrough, including `kube-proxy`
- [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/): What each condition on an address means
- [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/): How short names are completed

### Related Articles

- [Services](/k8s/essentials/services/): How the selector, the slice and `kube-proxy` fit together
- [Labels and Selectors](/k8s/essentials/labels_selectors/): The query language behind Cause 1
- [Health Checks and Probes](/k8s/essentials/probes/): What "ready" is decided from
- [Network Policies](/k8s/essentials/network_policies/): The usual cause of a timeout
