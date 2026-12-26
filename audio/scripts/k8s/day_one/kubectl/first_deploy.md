---
title: "Your First Deployment"
---

Substrate. Kubernetes, Your First Deployment. Your First Deployment.

[pause 1]

Deploying to Kubernetes means writing down what should run, in a file, and handing that file to the cluster. Kubernetes then creates whatever is needed to make it true and keeps it true. This article does that once, end to end, with a small web server: write the file, apply it, give it a stable address, test it, scale it, and remove it. Everything happens in your own namespace, so a mistake stays there.

What You'll Learn.

By the end of this article, you'll know how to:

Write a Deployment manifest, A file that describes what should run. Apply it to your cluster, Use kubectl apply to deploy. Give it a Service, One stable name and address for your Pods. Test and verify, Reach the app from your laptop and from inside the cluster. Scale your application, Change the number of copies through the file.

Clean up resources, Remove what you've created.

## The Deployment Journey.

Everything in this article starts with one command and one file. Here is what that single kubectl apply sets in motion:

In the figure: kubectl apply sends one file. It creates a Deployment named my-first-app, which keeps 2 replicas of nginx port 1 dot 21. The Deployment creates a Replica Set, which keeps the Pod count at 2, and the Replica Set creates Pod 1 and Pod 2, each running an nginx container.

## Your First Deployment.

The whole deployment is one file, read first and then applied.

## Understanding the YAML.

The example is nginx, a small, widely used web server. It's a convenient first deployment because it starts in a second, needs no configuration, and answers in a browser with a recognizable welcome page. Your own application goes through exactly the same steps later.

A manifest is a YAML file describing one or more Kubernetes objects. This one describes a Deployment: an object that keeps a chosen number of identical Pods running, where a Pod is Kubernetes' wrapper around one or more containers.

Note one. The API group and version that defines Deployments.

Note two. The kind of object: a Deployment, which manages Pods for you.

Note three. Must be unique among Deployments in your namespace.

Note four. How many copies of the Pod to keep running; if one disappears, a replacement is created.

Note five. How the Deployment recognizes its Pods: any Pod carrying the label app nginx.

Note six. The label every new Pod gets. It must satisfy the selector above, or the cluster rejects the file.

Note seven. The container image and its version tag. Pin a version; colon L eh T E S T changes underneath you and makes two Pods of the same Deployment differ.

Note eight. The port the container listens on, recorded for people and tools to read.

Note nine. How much CPU and memory to reserve for each Pod (50m is 5 percent of one CPU core), and a memory ceiling. Many company namespaces refuse Pods without these. Resource Requests and Limits explains what each number promises.

These field names aren't a convention of this site: everything under spec is defined by one short Go struct in the Kubernetes source, Deployment Spec, apps or v1/types.go.

A tip: Labels Are the Glue.

app nginx appears three times in that file, and only two of them have to agree:

Deployment metadata (line 6) labels the Deployment object itself. Nothing selects on it; it's there for people and tools filtering lists. Selector (line 11) is what the Deployment looks for. Pod template labels (line 15) are what every new Pod carries.

The selector and the template labels must match. If they don't, kubectl apply fails with selector does not match template labels and nothing is created. The Service in the next step selects Pods the same way, but nothing checks it for you: a Service whose selector matches no Pods is accepted and silently sends traffic nowhere. Understanding What Happened goes further.

Both selectors look for the same label. A Pod without it is invisible to them, whatever its name.

Labels only find Pods. Which Deployment actually owns a Pod is recorded separately, in the Pod's owner References field.

## Deploying It.

Deploying is three steps: save the file, apply it, and watch the Pods start.

Step 1: Create the File.

Create nginx-deployment dot yaml with the content above. You can use any text editor (nano, vim, or your IDE).

Why this matters: The file is the record of what should run. Keeping it means you can apply it again, change it, or delete exactly what it created.

Step 2: Apply It.

Caution (Modifies Resources):

apply sends the file to the cluster, which records it as the desired state and starts creating Pods. It lands in your current namespace; Getting kubectl Access showed how to check which one that is.

In your own dev namespace, the blast radius is your own work. If something goes wrong, kubectl delete dash F nginx-deployment dot yaml removes it and you apply again.

Step 3: Watch It Come Up.

Safe (Read-Only):

Container Creating means the image is downloading and the container is starting. rollout status waits until every Pod is ready, then returns:

READY 1 slash 1 means one of one containers in the Pod is ready. The random suffixes in the names come from Kubernetes, which is why later commands refer to the Deployment rather than a Pod name where they can.

## Making It Accessible.

Each Pod has its own IP address inside the cluster, but there are two of them, and the addresses change whenever a Pod is replaced. Nothing should depend on a Pod's address. A Service gives the group one stable name and address, and spreads traffic across whichever matching Pods exist right now.

Note one. Services are part of the core API, version v1.

Note two. The kind of object: a Service.

Note three. The Service's name, which also becomes its DNS name inside the cluster.

Note four. Cluster IP, the default, gives an address reachable only from inside the cluster. That's the right choice here: you'll reach it from your laptop through kubectl in the next step, without opening anything to the network.

Note five. Traffic goes to every Pod whose labels match this selector.

Note six. The port the Service listens on.

Note seven. The port on the Pod to send traffic to (the container's port 80).

The Service's fields come from Service Spec, core or v1/types.go. Services that accept traffic from outside the cluster (Node Port, Load Balancer) affect everyone sharing it, so they're usually a platform team decision. Services compares the types.

Apply the Service:

Caution (Modifies Resources):

Safe (Read-Only):

## Testing It.

There are two useful views of the Service: from your laptop, the way you'll check your own work, and from inside the cluster, the way other applications will reach it.

Option 1: Port Forward (Easiest).

Goal: Reach the Service from your own machine without exposing it to anyone else.

Safe (Creates Temporary Tunnel):

kubectl opens a tunnel from port 8080 on your machine, through the API server, to one of the Service's Pods. Only you can use it, and it closes when you stop the command. Open localhost port 8080 in your browser and you should see the Welcome to nginx! page. Press Ctrl C to stop.

Option 2: From Inside the Cluster.

Goal: Reach the Service by name, the way another application in your namespace would.

Caution (Creates Temporary Pod):

Starts a throwaway Pod running busybox, a tiny image with basic network tools, and opens a shell in it. dash dash rm deletes the Pod when you exit, and dash dash restart Never stops Kubernetes from restarting it in the meantime. If your cluster only allows images from your company's registry, this is refused; Option 1 is enough on its own.

Safe (Read-Only from Inside Pod):

my-first-app-svc resolves because the cluster's DNS gives every Service a name. From another namespace, the name would be my-first-app-svc. your-namespace.

## Understanding What Happened.

Think of a Deployment like a Factory Manager. You hand the Manager a blueprint (your YAML) and say I want 2 copies running. The Manager appoints a Supervisor (a ReplicaSet) to watch the factory floor and keep exactly 2 machines (Pods) running.

The Service is the reception desk: visitors ask for it by name, and it sends them to whichever machines are working right now.

You declared the result you wanted; Kubernetes worked out the steps, and keeps checking that the result still holds. Understanding What Happened, the last Day One article, follows the same deployment through the cluster's components step by step.

## Common Pitfalls.

These are the problems a first deployment most often hits. Each one names the command that shows the cause; Essential kubectl Commands covers those commands in depth.

When the cause isn't obvious, the same four commands, in this order, narrow most problems down: kubectl get pods for the status, kubectl describe pod name for the events, kubectl logs pod-name for what the application said, and kubectl get events dash dash sort by dot metadata dot creation Timestamp for everything that happened in the namespace recently.

## Working With Your Deployment.

Once the Deployment is running, the day-to-day work is reading its state, changing the file, and eventually removing it.

## Exploring Your Deployment.

These commands look without changing anything.

Safe (Read-Only):

Kubectl logs deployment slash my-first-app. Naming the Deployment saves looking up a Pod name; kubectl picks one of its Pods. Name a Pod directly when you need a specific one.

Kubectl logs dash F deployment slash my-first-app. dash F follows the log live. Press Ctrl C to stop.

kubectl exec runs a command inside a running container. It's labeled with care because it acts inside your live application, with the container's access to its data and secrets, even when the command itself only reads:

Caution (Runs Inside the Container):

## Scaling Up.

Scaling means changing replicas in the file and applying it again. The file stays the record of what should run, so the next apply won't quietly undo the change.

Caution (Modifies Resources):

Edit nginx-deployment dot yaml and change replicas 2 to replicas 5, then:

Safe (Read-Only):

Kubernetes compared the new count with the existing two Pods and created three more. Scaling down works the same way: lower the number, apply, and the extra Pods are removed.

## Cleaning Up.

Deleting through the same files you applied removes exactly what they created:

DANGER (Destructive):

Deleting by type and name does the same: kubectl delete deployment my-first-app and kubectl delete service my-first-app-svc.

A warning: There's No Undo.

Deleting a Deployment also deletes its ReplicaSet and its Pods, which get a short grace period to shut down and are then gone. In your dev namespace that's the point of cleaning up. Anywhere shared, confirm your context and namespace before you press Enter.

## Quick Recap.

Every step in this article, and the command behind it:

Created Deployment: kubectl apply dash F nginx-deployment dot yaml.

Waited for it: kubectl rollout status deployment slash my-first-app.

Created Service: kubectl apply dash F nginx-service dot yaml.

Checked the Service found Pods: kubectl get endpointslices dash L kubernetes dot io slash service-name equals my-first-app-svc.

Accessed App: kubectl port-forward service slash my-first-app-svc 8080 port 80.

Scaled: Edit replicas in the file, then kubectl apply dash F.

Cleaned Up: kubectl delete dash F with the same files.
