---
title: "Understanding What Helm Created"
---

Substrate. Kubernetes, Deploying with Helm. Understanding What Helm Created.

[pause 1]

helm install takes a chart and a values file and produces a Deployment, a Service and whatever else the chart defines. Between the command and the running Pods there are several distinct steps, and each one fails in its own way: a values file the chart refuses, a template that can't render, YAML the cluster rejects, or Pods that start and then crash. Troubleshooting Helm is mostly a matter of knowing which step an error came from, so this article goes through them in order.

The examples continue with the my-web release of the podinfo chart from Your First Helm Deployment.

What You'll Learn.

By the end of this article, you'll understand:

What Helm does, step by step, from values file to objects in the cluster, and where its job ends. What a release creates: ordinary Kubernetes objects, and the hierarchy among them. How Helm keeps each release's history, in Secrets in your namespace, and what that means for access.

How to tell which layer an error came from, and the command that inspects each layer.

In the figure: A chart template has blanks such as replicas: dot Values dot replica Count and image: dot Values dot image dot tag. Your values dot yaml sets replica Count: 2 and image tag 1.21. Helm renders the two together on your machine into plain Kubernetes YAML, replicas: 2 and the 1.21 image, and that plain YAML is what reaches the cluster, which runs 2 Pods.

## Helm Is a YAML Generator.

Helm doesn't run inside the cluster. It does its work on your machine (or in a pipeline), sends the result to the Kubernetes API, and records what it sent.

helm install and helm upgrade, in order:

Merge your values over the chart's defaults. Check the result against the chart's schema, if the chart ships one (values dot schema dot json); a value the schema forbids stops everything here. Render the chart's templates with those values, producing plain Kubernetes YAML. Send that YAML to the Kubernetes API, which validates it and stores the objects.

Record the release, a snapshot of what was sent, as a new revision. Wait, only if you passed dash dash wait, until the new objects report ready, then exit.

After that, Kubernetes does the rest. The Deployment's controller creates Pods, the kubelet starts them, and a crashed container is restarted, exactly as for YAML you applied with kubectl. Helm isn't watching: it runs again only when someone runs helm again.

Why this matters for troubleshooting: steps 1 to 3 happen before the cluster sees anything, so errors there are Helm errors, and kubectl can't show them. Everything from step 4 on is Kubernetes, and kubectl is how you investigate it.

## Seeing the Raw YAML.

The output of step 3 is the bridge between the two tools. helm get manifest my-web prints it, as Essential Helm Commands showed: a Service and a Deployment, each marked with the template it came from.

Nothing in it is specific to Helm. The kind Deployment is the same object you would write by hand and apply with kubectl apply. As it sends each object, Helm adds one label and two annotations recording which release owns it (app dot kubernetes dot io slash managed-by Helm, meta dot helm dot sh slash release-name my-web, meta dot helm dot sh slash release-namespace); they show on the live object with kubectl get deployment my-web-podinfo dash O yaml, and that's the only difference.

The bridge between paths.

The kubectl path and the Helm path through Day One end in the same place: Deployments, ReplicaSets, Pods and Services, managed by Kubernetes. The kubectl path writes that YAML directly; the Helm path generates it from a chart. From Essentials on, this section works with the YAML directly, and it's the same YAML helm get manifest prints.

## How Resources Connect: The Hierarchy.

The objects a release creates relate to each other exactly as they would without Helm. A Deployment creates a ReplicaSet, which creates the Pods; a Service sends traffic to those Pods by matching their labels. Understanding What Happened on the kubectl path covers each of these objects and how they behave.

In the figure: A dashed boundary marks the Helm release my-app. Inside it, the same objects you would write by hand: a Deployment that creates a Replica Set, which creates two Pods, and a Service that routes to them. Beside it, the release's history: one Secret per revision, named sh dot helm dot release dot v1 dot my-app dot v1, v2 and v3. helm upgrade, rollback and uninstall all read these Secrets, so never edit or delete them.

What Helm adds on top of the objects:

Consistent names and labels. A well-written chart generates the Service's selector and the Pods' labels from one shared template, so they can't drift apart the way two hand-edited files can. podinfo names everything after the release (my-web-podinfo), which is what lets two releases of one chart share a namespace.

Hooks. A chart can mark some resources, usually Jobs, to run at a set point: before an upgrade (a schema migration, for example), or after an install. One unit. Every object belongs to one release name, so helm upgrade, helm rollback and helm uninstall act on all of them together.

## How Helm Tracks Your Releases.

Helm doesn't run in the cluster, so its memory has to live somewhere it can read back: by default, in Secrets in the release's namespace. Each revision gets its own Secret, holding a compressed snapshot of the release: the chart, the values you supplied, and the rendered YAML.

The name says what each one is: release my-web, revision v1 or v2. Labels on each Secret (name, status, version) let Helm find them. Helm keeps the last 10 revisions by default; the dash dash history max option on helm upgrade changes that.

Two consequences follow from where this record lives:

Helm needs Secret permissions. Even helm list reads Secrets, which is why a namespace where your role can't read Secrets gives a forbidden error from Helm while kubectl get pods works fine. Anyone who can read Secrets in the namespace can read every value passed to Helm, passwords included, from these snapshots. Treat Secret access in a namespace with Helm releases as access to their full configuration.

Danger: Never touch these Secrets.

Don't edit or delete the sh dot helm dot release dot v1. star Secrets with kubectl. Without them Helm has no record of the release: helm upgrade, helm rollback and helm uninstall stop working for it, and its Kubernetes objects have to be found and removed by hand.

## Troubleshooting Through the Layers.

A broken release can be broken at any of four layers, and each layer has its own command. Start from the symptom, which is usually at the bottom, and work upwards.

In the figure: Four stacked layers, with the command that checks each. Template logic: what does the chart expect? helm show values. Applied values: what configuration was used? helm get values. Rendered YAML: what did Helm actually apply? helm get manifest. Running resources: are the Pods running? kubectl get pods and describe pod. An arrow says to trace upwards from the bottom. A dashed line between applied values and rendered YAML marks where a values-schema or template error stops: nothing renders, so nothing reaches the cluster.

## Common Troubleshooting Scenarios.

Each scenario below starts from what you'd actually see, and names the layer it comes from.

Scenario 1: Values Rejected or Template Fails.

The errors: a chart with a values schema rejects a bad value by name:

The page shows it.

A chart without a schema can fail inside a template instead. Here a values file left out the whole image section that the template reads:

The page shows it.

The layer: values or template. Both happen before Kubernetes sees anything, so nothing changed in the cluster.

How to fix: the error names the value (slash service slash type) or the template line (deployment dot yaml port 41) and the value it was reading (dot Values dot image dot repository). Compare your file with the chart's own defaults: helm show values chart.

Scenario 2: Helm Says deployed But App Isn't Working.

The symptom: helm list shows deployed, but kubectl get pods shows Crash Loop Back Off.

What happened: the install ran without dash dash wait, so Helm reported success as soon as the API accepted the YAML. (With dash dash wait, the same release would have ended failed after the timeout, which is the better outcome: the problem is reported where you ran the command.)

The layer: running resources. Start at the bottom:

The code is on the page.

Scenario 3: Service Returns 503 Errors.

The symptom: the Pods are running, but requests through the Service fail. Through an Ingress or gateway this usually shows as a 503 (Service Unavailable); from inside the cluster, as a refused or timed-out connection.

What happened: the Service has no ready Pods to send traffic to. Either the Pods aren't passing their readiness probe, or the Service's selector doesn't match their labels.

The layer: running resources first, then rendered YAML:

The code is on the page.

An empty ENDPOINTS column with 0 slash 1 Pods points at the probe; check kubectl describe pod for the probe failure. Ready Pods with no endpoints point at the selector.

## The Troubleshooting Stack.

The same four layers as a table, in the order you check them:

Running resources: what to check, Are the Pods running and ready?; command, kubectl get pods or kubectl describe pod.

Rendered YAML: what to check, What did Helm actually apply?; command, helm get manifest release.

Applied values: what to check, What configuration was used?; command, helm get values release.

Template logic: what to check, What does the chart expect?; command, helm show values chart.

## What You Need to Succeed with Helm.

The skills the layers call for, from most used to least:

kubectl, most problems surface in running resources, and Helm has no commands for those. Reading rendered YAML, helm get manifest shows what really reached the cluster. Checking applied values, helm get values before assuming the chart is wrong. Reading templates, enough Go template syntax (dot Values dot foo) to follow an error message to its source; writing templates isn't needed at this stage.

A tip: Day One Reality Check.

Learning Kubernetes and Helm at the same time means learning two systems, and every error starts with the question is this a Kubernetes problem or a Helm problem? The layer an error comes from answers it, and the second exercise below practices exactly that.

## Quick Recap.

Here are five concepts and, for each one, what to know.

Helm is a YAML generator: It checks values, renders templates on your machine, sends the YAML to the API, and records what it sent.

Standard Kubernetes resources: A release creates the same Deployments and Services kubectl apply would.

Release tracking: One Secret per revision in the namespace; never edit them, and treat read access to them as access to every value.

Troubleshooting order: Running resources, then Rendered YAML, then Applied values, then Template logic.

kubectl for debugging: Once the YAML reaches the cluster, investigation is a kubectl job.
