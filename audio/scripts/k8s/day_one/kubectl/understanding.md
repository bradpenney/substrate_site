---
title: "Understanding What Happened"
---

Substrate. Kubernetes, Your First Deployment. Understanding What Happened.

[pause 1]

One kubectl apply of a Deployment produces several objects, each with its own job: a Deployment, a ReplicaSet, a set of Pods, and, from a second file, a Service. Knowing what each one does is what turns kubectl get output from a list of names into an explanation, and it's what makes failures readable: a Pod stuck in Pending, a Service with no endpoints, and a rollout that never finishes are each a different object reporting its own problem.

What You'll Learn.

By the end of this article, you'll understand:

What Kubernetes created when you ran kubectl apply: the full resource hierarchy. Deployments, ReplicaSets, and Pods: what each one does and why all three exist. How they work together: the path from your YAML file to running containers, through the scheduler and the kubelet. What happens when you scale, a container crashes, you update the image, or you delete the Deployment.

Labels and selectors: how Services find Pods and how Deployments keep track of theirs.

The examples use the my-first-app Deployment and my-first-app-svc Service from Your First Deployment, scaled to three replicas so there's more to see. To follow along, set replicas 3 in nginx-deployment dot yaml and apply it (or apply both files again, if you cleaned them up).

## The Resource Hierarchy.

Two files went into the cluster, and they meet at the Pods:

In the figure: Three Pods labeled app: nginx sit in the center. From above, kubectl apply of nginx-deployment dot yaml creates a Deployment, which manages desired state and creates a Replica Set, which keeps the Pod count at 3 and creates the Pods. From below, kubectl apply of nginx-service dot yaml creates a Service with selector app equals nginx: a stable address that takes traffic from other apps in the cluster, and from outside through an Ingress, and routes it to the Pods by label.

Pods are in the middle, with a flow on each side:

From above (nginx-deployment dot yaml): you create a Deployment, then it creates a ReplicaSet, then the ReplicaSet creates the Pods. From below (nginx-service dot yaml): you create a Service separately, then other applications send it requests, then it passes them to Pods whose labels match its selector.

What the Service adds:

A stable address, Pods are replaced over time and each new one gets a new IP address; the Service's address and DNS name stay the same. Spreading, Requests go to any of the matching Pods that are ready. Independence, The Service selects by label alone, so it would also send traffic to matching Pods from a different Deployment.

Pods don't know about the Service, and the Deployment doesn't know about it either. The two halves meet only through the label app nginx.

## The Kubernetes Resources Explained.

Your First Deployment described this as a factory: a Manager (the Deployment), a Supervisor (the ReplicaSet) and the machines on the floor (the Pods). Here is what each one actually is, and what kubectl get shows you about it.

Deployment: The Manager.

The Deployment is the object you write and change. It records what you want: which Pod template, how many copies, and how to roll out changes.

What to notice:

READY: ready Pods out of the number you asked for (3/3 means all of them). UP-TO-DATE: Pods running the current version of the template. AVAILABLE: Pods that have been ready long enough to count as serving.

Updates, rollbacks and scaling all happen through the Deployment. kubectl rollout and kubectl scale act on it.

ReplicaSet: The Supervisor.

The ReplicaSet keeps a fixed number of Pods from one template in existence. If one of its Pods disappears, it creates another.

What to notice:

The name ends in a hash (7c5ddbdf54) computed from the Pod template, so each version of the template gets its own ReplicaSet. DESIRED: how many Pods the Deployment asked it for. CURRENT: how many Pods exist right now. READY: how many of them are ready to receive traffic.

You rarely touch a ReplicaSet yourself; the Deployment manages it. Old ReplicaSets with 0 Pods are earlier versions of your template, kept so a rollback has something to return to.

Pods: The Workers.

Pods are where your containers run. Everything else exists to manage them. Logs, exec and network problems are all about Pods.

What to notice:

Each Pod's name is the ReplicaSet's name plus a random suffix. READY: ready containers out of the containers in the Pod (1/1 means 1 of 1). STATUS: Running is good; Pending, Crash Loop Back Off or Error need investigating. RESTARTS: how many times a container in the Pod has been restarted in place.

Pods are disposable. Any one of them can be replaced at any time, with a new name and a new IP address, so nothing should depend on a particular Pod existing. That is what the Deployment and the Service are for.

Service: The Router (Separate YAML!)

A Service gives a changing set of Pods one stable address, so other applications never need to know which Pods exist right now.

The Deployment doesn't create the Service. It came from its own file, and it finds Pods purely by label.

What to notice:

TYPE: how the Service is reached (Cluster IP means from inside the cluster only). CLUSTER-IP: the stable internal address. PORT S: the port the Service listens on.

When you need one: anything that receives requests (a web server, an API, a cache) needs a Service. A batch job that runs and exits usually doesn't.

## Investigating with kubectl.

kubectl describe shows the full story of one object: its settings, its current state, and the recent events that got it there. Each tab is one object from this deployment.

There are three to cover here: Describe Your Deployment, Describe a Pod, and Describe a Service.

First: Describe Your Deployment.

Safe (Read-Only):

Kubectl describe deployment my-first-app.

What you'll see:

Selector: the labels the Deployment uses to find its Pods. Replicas: desired, updated, available and unavailable counts. Pod Template: the blueprint for every Pod (image, ports, resources). Events: what the Deployment did, such as Scaling Replica Set when it grew or shrank a ReplicaSet.

The events are the Deployment's timeline. A rollout that's stuck shows up here first.

Next: Describe a Pod.

What you'll see:

Node: which server in the cluster is running the Pod. Status: the current phase and, if something is wrong, the reason. IP: the Pod's own address inside the cluster. Containers: image, ports, resource requests and limits, and each container's state and restart count. Events: the Pod's lifecycle (scheduled, image pulled, container created and started).

If a Pod won't start, the events say why: an image that can't be pulled, no node with room for its requests, or a container that keeps crashing.

Last: Describe a Service.

Safe (Read-Only):

Kubectl describe service my-first-app-svc.

What you'll see:

Selector: the labels the Service looks for. Type: Cluster IP, Node Port or Load Balancer. Endpoints: the addresses of the ready Pods it currently sends traffic to. Events: any problems the cluster had setting the Service up.

An empty endpoints list means no ready Pod matches the selector, which is the first thing to check when a Service doesn't answer.

## How They Work Together.

Every step below is done by a controller: a loop in the cluster's control plane (or, for the last steps, on each server) that compares what you asked for with what exists and acts on the difference. The six steps run in order the first time you apply the file:

Step 1: You create a Deployment.

Note one. I want 3 copies running.

Note two. My Pods are the ones carrying this label.

Note three. Give every Pod you create this label.

kubectl apply sends this to the API server, the front door of the cluster, which stores it. Nothing has run yet; the cluster has only recorded what you want.

Step 2: The Deployment creates a ReplicaSet.

The Deployment controller sees a Deployment with no ReplicaSet for its current template, and creates one: same template, 3 replicas.

The ReplicaSet's name is the Deployment's name plus a hash of the Pod template. Change the template (a new image, for example) and the hash changes, so the Deployment creates a second ReplicaSet for the new version. Two versions side by side is what makes rolling updates and rollbacks possible.

Step 3: The ReplicaSet creates Pods.

The ReplicaSet controller sees a ReplicaSet that wants 3 Pods and has none, and creates 3 Pod objects from the template.

Each Pod is named after the ReplicaSet plus a random suffix, for example my-first-app-7c5ddbdf54-8kp2m, and carries the template's labels. At this point the Pods exist only as records in the API server; none is running anywhere.

Step 4: Kubernetes schedules the Pods.

The scheduler picks a node (a server in the cluster) for each new Pod. It considers each node's free capacity against the Pod's resource requests, plus any placement rules, and writes its choice into the Pod.

A Pod that no node can take stays Pending, and its events say why.

Step 5: Container runtime starts the containers.

On each chosen node, the kubelet, the agent that runs on every node, sees a Pod assigned to it. It asks the node's container runtime (usually containerd or CRI-O) to pull the image and start the container, then reports the Pod's status back to the API server.

Docker isn't involved, even if Docker built the image: Kubernetes removed its Docker integration in version 1.24. Any image built to the OCI standard (Open Container Initiative) runs the same way.

Step 6: The Service routes traffic (separate YAML you created).

The Service from nginx-service dot yaml is watched by another controller, which keeps a list of the addresses of every ready Pod matching its selector (stored in EndpointSlice objects). Traffic sent to the Service's address is spread across that list, and as Pods come and go, the list follows.

The Deployment never told the Service anything. The two are independent objects that meet only through the label app nginx.

## What Happens When.

The same controllers handle every later change. Four common ones:

You scale the Deployment.

Capacity changes by editing one number.

Caution (Modifies Resources):

Edit nginx-deployment dot yaml to change replicas 3 to replicas 5, then apply:

The command is on the page.

The flow:

The Deployment's desired count becomes 5. The Deployment sets its current ReplicaSet to 5. The ReplicaSet sees 3 Pods and creates 2 more. The scheduler places them; the kubelets start them. Once each new Pod is ready, it's added to the Service's endpoints.

Result: 5 Pods, with traffic reaching the new ones as soon as they're ready.

A container crashes.

The flow:

The container exits unexpectedly (a bug, or it ran out of memory). The kubelet on that node restarts it inside the same Pod: same name, same IP, RESTARTS goes up by one. While it's down, the Pod isn't ready, so the Service stops sending it traffic. If it keeps crashing, the kubelet waits longer between attempts, and the status shows Crash Loop Back Off.

The ReplicaSet doesn't get involved: its Pod still exists. The ReplicaSet replaces a Pod only when the Pod itself is gone, because it was deleted, evicted, or its node failed (Pod lifecycle: container restarts).

Result: two layers of self-healing. The kubelet restarts containers; the ReplicaSet replaces missing Pods.

You update the image.

This is how every new version of your code reaches the cluster.

Caution (Modifies Resources):

Change image nginx port 1 dot 21 to image nginx port 1 dot 22 in nginx-deployment dot yaml, then:

The command is on the page.

The flow:

The Pod template changed, so its hash changed. The Deployment creates a new ReplicaSet for the new template. It scales the new ReplicaSet up and the old one down, a few Pods at a time (a rolling update). The Service sends traffic to whichever Pods are ready, old or new.

Result: some Pods keep serving throughout. Whether users actually see no errors depends on two things this Deployment doesn't have yet: a readiness probe, so a new Pod gets traffic only once it can handle it, and a clean shutdown in the old Pods. Health Checks and Probes covers both. The old ReplicaSet stays behind at 0 Pods, ready for a rollback.

You delete the Deployment.

Cleanup removes everything the Deployment created, but nothing it didn't.

DANGER (Destructive):

Kubectl delete dash F nginx-deployment dot yaml.

The flow:

The Deployment is deleted. Its ReplicaSets name it as their owner, so the cluster's garbage collector deletes them next (cascading deletion). The Pods name the ReplicaSets as their owner, so they go too, after a short grace period to shut down. The Service remains, with an empty endpoints list.

Result: everything the Deployment created is gone. The Service came from its own file, so it's deleted with its own command.

## Labels: The Glue.

Everything above connects through labels: key-value pairs attached to objects. Your First Deployment showed where app nginx appears in the two files. Three details complete the picture.

The selector and the template must agree, and the cluster checks it. A Deployment whose selector doesn't match its template's labels is rejected when you apply it. A Service is never checked against anything: a selector that matches no Pods is valid, and the Service just has no endpoints.

Kubernetes adds a label of its own. Every Pod a Deployment creates also carries pod-template-hash, the same hash that's in the ReplicaSet's name:

The code is on the page.

Each ReplicaSet's selector includes its own hash. During a rolling update, the old and new ReplicaSets therefore each count only their own Pods, while the Service, which selects only app nginx, sends traffic to both.

Selection is by label, never by ownership. Which ReplicaSet owns a Pod is recorded separately, in the Pod's metadata dot owner References. A Service has no owner relationship at all. That's why it can select Pods from two different Deployments that share a label, which is the basis of canary releases, and also why an unrelated app that happens to use the same label would receive your traffic.

A warning: Label Mismatches Are a Common Issue.

If your Service has no endpoints, compare its selector with the Pods' labels: kubectl describe service name shows the selector, and kubectl get pods dash dash show labels shows the labels. They must match exactly, key and value.

## Quick Recap.

The four objects behind one deployment, and how often you'll deal with each directly:

Deployment: job, Holds the desired state (template, replicas, rollout); you interact with it, Yes, for scaling, updates, rollbacks.

ReplicaSet: job, Keeps the right number of Pods from one template; you interact with it, Rarely, the Deployment manages it.

Pod: job, Runs your container(s); you interact with it, Yes, for logs, debugging, troubleshooting.

Service: job, Gives the Pods one stable address; you interact with it, Yes, for reaching your application.

Key Insights:

One apply creates a chain: Deployment to ReplicaSet to Pods; the Service comes from its own file. Controllers do the work, each comparing what you asked for with what exists. Self-healing has two layers: the kubelet restarts crashed containers, and the ReplicaSet replaces missing Pods.

Each template version gets its own ReplicaSet, which is how rolling updates and rollbacks work. Labels connect the pieces; ownership is recorded separately. kubectl describe shows what happened, in the events.
