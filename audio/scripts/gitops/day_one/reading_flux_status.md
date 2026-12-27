---
title: "Reading Flux Status"
---

Substrate. GitOps, Working with Flux. Reading Flux Status.

[pause 1]

Ten minutes after CI pushes a new artifact, the question is whether it's running. In development or staging, where Flux follows a semver range, it should be, without anyone doing anything. Production pins one version and moves only when an SRE promotes a new one, so a fresh artifact won't appear there on its own. Either way, what to check is the same: did Flux reconcile the version it's tracking, and did that succeed?

Flux reports status on its source (the OCI Repository) and on the reconcilers that consume it (Kustomization, and Helm Release for Helm charts). The whole chain has to be healthy for a change to be live, and kubectl reads all of it.

What You'll Learn.

The Flux resources to check and what each one tells you. The kubectl commands to inspect reconciliation status. How to read status conditions and interpret errors. The most common failure patterns and what causes them.

## The Resources to Check.

Flux status lives on up to three resources, and they depend on each other in one direction:

In the figure: The order for reading Flux status. First the OCIRepository: is Flux fetching the artifact? Check with kubectl get ocirepository dash N flux-system. Once the artifact is fetched, the Kustomization: are your manifests being applied? Check with kubectl get kustomization dash N flux-system. For chart-based apps, the Helm Release: are your Helm releases reconciling? Check with kubectl get helmrelease in your app's namespace. READY: False upstream explains everything below it.

OCI Repository, the source this site uses for everything, shows whether Flux can reach the registry and which artifact version it has fetched. Check it first. Kustomization shows whether the manifests in that artifact have been applied to the cluster, and whether the resources it waits on are healthy.

Helm Release appears only where a team deploys Helm charts through Flux, and shows whether the chart installed or upgraded.

The platform team decides how these are arranged: one Kustomization per application, or one per environment. They can say which ones belong to a given application.

Flux can also watch a Git repository directly, through a Git Repository source, and some clusters have one. This site delivers everything as OCI artifacts instead; Your Flux Workflow explains why.

## Checking Status.

These commands cover most day-to-day checks. Flux's own resources usually live in the flux-system namespace, though a platform team may put an application's OCI Repository and Kustomization in the application's namespace instead.

Many clusters use role-based access control (RBAC) to limit who can read Flux resources. A Forbidden error from the commands below means exactly that, and the platform team can grant read access or say which namespace to look in.

A tip: Friendlier Tools Than Raw kubectl.

Everything below uses kubectl, because it's always available. Two other tools present the same information more readably:

The flux CLI: flux get kustomizations and flux get sources oci show status, and flux reconcile triggers an immediate check where permissions allow. flux9s, a terminal interface in the style of k9s that shows Flux resources live: reconciliation state, YAML, ownership and history (source, open source).

OCIRepository Status.

Everything downstream reads from this source. If Flux can't reach the registry, or no version matches what it's told to track, nothing new gets applied.

What to look for: READY is True, and the stored version is the one expected (version 2 point 1 point 0). False means Flux can't reach the registry or can't find a matching version; kubectl describe says which.

Kustomization Status.

This shows whether the artifact's manifests have been applied, and whether what they created is healthy.

What to look for: READY is True and the Applied revision names the version expected (version 2 point 1 point 0). False means something failed to apply or failed its health check.

HelmRelease Status.

Where an application is deployed as a Helm chart, this shows whether the install or upgrade succeeded.

What to look for: READY is True. A failed install or upgrade shows False, with the reason in STATUS.

## Getting More Detail.

kubectl get shows a summary. When something is READY False, or the full error is needed, kubectl describe shows the detail:

The command is on the page.

The important section is Conditions near the bottom of the output.

The Message field holds the actual error. Here, a Service refers to a named port (web) that the Pod's container doesn't declare, a mistake nothing caught until Flux tried to apply it. Running the same validation in CI (kubectl apply dash dash dry run server against a test cluster, for one) catches this class of error before release.

## Common Scenarios.

Most status checks end in one of four states, and each has a different next step.

There are four to cover here.

First: Everything Is Healthy.

What it means: Flux fetched the artifact and applied the manifests. To confirm the change reached the workload, check the resource itself:

The code is on the page.

Next: Pending: Not Reconciled Yet.

What it means: READY Unknown means Flux is partway through, applying the artifact or waiting for health checks to pass. If instead READY is True but the Applied revision is still the previous version, Flux hasn't polled the registry since the push; there, the revision is the tell, not READY.

Either way, give it time. Each OCI Repository and Kustomization sets its own polling interval, commonly between 1 and 10 minutes. Someone with permission can skip the wait with flux reconcile source oci my-app. If nothing has changed after two intervals, check the OCI Repository: Flux may not be reaching the registry.

Next: Reconciliation Failed.

The Message field names the problem. Common causes:

YAML syntax error: a malformed manifest. Missing resource: a reference to a ConfigMap, Secret or other object that doesn't exist. Invalid field value: a value Kubernetes rejects (wrong type, invalid name). Health check failed: the manifests applied, but a Deployment never became ready (check its Pods).

The fix goes through the normal path: correct the manifest, merge, release a new version. A cluster that's failing on version 2 point 1 point 0 keeps running what it last applied successfully, so nothing is down while the fix goes through.

Last: OCIRepository Not Ready.

What it means: Flux can't reach the registry, or can't find a version it's allowed to use. Common causes:

Registry credentials have expired (the platform team's to fix). No tag matches what Flux tracks (no v2 dot x dot x exists yet, perhaps because the CI push failed). A network policy blocks Flux from reaching the registry.

kubectl describe ocirepository my-app dash N flux-system shows which in its Message field. Credentials and network go to the platform team; a failed push is in the CI logs.

## Quick Recap.

Here are three resources and, for each one, the namespace and what it tells you.

OCI Repository: namespace, usually flux-system; what it tells you, Is Flux fetching the expected artifact version?

Kustomization: namespace, usually flux-system; what it tells you, Were the manifests applied, and are they healthy?

Helm Release: namespace, the application's namespace; what it tells you, Did the chart install or upgrade?

Here are four commands and, for each one, when to use.

kubectl get ocirepository dash N flux-system: First check: is Flux fetching the artifact?

kubectl get kustomization dash N flux-system: Are manifests being applied from the artifact?

kubectl describe kustomization name dash N flux-system: Full error message when READY is False.

kubectl get helmrelease dash N namespace: For Helm-deployed apps.
