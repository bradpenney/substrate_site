---
title: "Flux Resources: What You'll See in the Cluster"
---

Substrate. GitOps, Working with Flux. Flux Resources: What You'll See in the Cluster.

[pause 1]

A Flux-managed cluster has resource types that a plain Kubernetes installation doesn't: kubectl get lists OCI Repository and Kustomization objects beside the usual Deployments. They're Flux's custom resources, types Flux adds to the Kubernetes API, and each one declares something Flux should keep doing.

What You'll Learn.

The two kinds of Flux resource: sources and reconcilers. What an OCI Repository and a Kustomization contain, field by field. The fields that protect production: pinning, credentials, signature checks, pruning. Where Helm Release and Git Repository fit.

## Sources and Reconcilers.

Every Flux resource is one of two kinds:

Sources.

A source tells Flux where to fetch content. It watches an external location (a registry, a Git repository, a storage bucket) and makes the latest permitted content available to reconcilers.

Source types: OCI Repository, Git Repository, Helm Repository, Bucket.

Reconcilers.

A reconciler tells Flux what to do with a source's content. It applies that content to the cluster and keeps correcting drift.

Reconciler types: Kustomization, Helm Release.

The chain is always the same: a source fetches, a reconciler applies.

## OCIRepository.

An OCI Repository is a Flux source that watches a container registry (Harbor, Amazon ECR, JFrog Artifactory and others) for new versions of an OCI artifact. On this site, it's the source for every deployment.

Developers often write these; they live in the config repo. Writing one isn't the restricted part. Deploying it to production is, and that's the SRE's permission. Here's one for a development environment:

Note one. How often Flux checks the registry for new tags.

Note two. The artifact repository Flux watches.

Note three. A semver range: Flux takes the newest version that matches.

When CI pushes registry slash my-app-config v1 dot 2 dot 3, what happens next depends on how the OCI Repository names its version:

A semver range (such as equals 1 dot 2 dot 0): Flux finds the new tag, picks the newest match and hands it to whatever reconciler refers to this source. New versions arrive automatically, which suits development and staging. An exact tag (such as version 1 point 2 point 3): Flux fetches that version only, and ignores anything newer until someone changes the pin.

Production is pinned. A newly pushed artifact waits in the registry, available but not deployed, until an SRE moves the pin; a range would let production follow whatever was pushed last. Production's OCI Repository usually carries two more fields, which the platform team supplies:

Note one. The exact version production runs. Moving it is the SRE's promotion.

Note two. A Kubernetes Secret holding read-only credentials for the registry. The platform team creates it (on this site, from a secret manager through External Secrets Operator); the manifest only names it.

Note three. Flux checks the artifact's cosign signature before using it, and refuses an artifact that isn't signed by the named identity: here, a GitHub Actions workflow in the config repo. An artifact pushed by anyone else, even with valid registry credentials, never gets applied.

The status shows the version Flux has fetched, with its digest:

The code is on the page.

Its Conditions section shows when the state last changed, and, if READY is False, why in the Message field. A failed signature check shows up there too.

## Kustomization.

A Kustomization is a Flux reconciler that takes the manifests from a source, usually an OCI Repository, and applies them to the cluster. On each interval it compares the cluster with the manifests and corrects any difference. (The name overlaps with the kustomization dot yaml file of the Kustomize tool, which Flux runs on the manifests; the Flux resource is a different thing.)

A platform team typically has one Kustomization per application per environment. As with the source, the developer may write it and the SRE deploys it:

Note one. How often Flux compares the cluster with the manifests.

Note two. Where the manifests come from: the OCI Repository above.

Note three. Which directory inside the artifact to apply.

Note four. The namespace the application's objects are created in.

Note five. The service account Flux acts as when applying, with permissions limited to the my-app namespace. Without it, Flux applies with its own cluster-wide permissions, so a mistaken or malicious manifest could change anything. Platform teams that host several teams set this on every Kustomization.

Note six. Delete objects that Flux created earlier and that are no longer in the artifact. See the warning below.

Note seven. Count the apply as successful only once every object it applied is ready (Deployments rolled out, Jobs finished), waiting up to timeout. A release whose Pods never start shows READY False instead of a misleading True.

Note eight. Apply nothing until the platform-crds Kustomization is ready. A manifest can only use a custom resource type after its definition exists, so definitions are applied first.

A warning: With prune true, Removing a Manifest Deletes the Object.

Pruning is what keeps the cluster an exact copy of the artifact, and this site runs with it on. The consequence: deleting a file from the config repo and releasing deletes that object from the cluster. That's usually the intent, but a removed PersistentVolumeClaim takes its stored data with it, and a renamed Deployment is deleted and recreated. Read the release diff for removed files as carefully as for changed ones, and mark objects that must never be deleted with the annotation kustomize dot toolkit dot fluxcd dot io slash prune disabled.

The Message field in Conditions holds the error: usually a validation failure, a missing object, an invalid value, or a health check that timed out.

## HelmRelease.

Some clusters deploy applications as Helm charts, packages of templated manifests. A Helm Release is the Flux reconciler for those: it declares the chart, its version and its values, and Flux keeps the installed release matching that declaration. This site packages manifests with Kustomize instead, because the artifact then contains exactly what will be applied, with no templates to render; a Helm Release is mostly met where a team already ships a chart.

A minimal one looks like this:

Note one. The chart, delivered as an OCI artifact through an OCI Repository.

Note two. The settings that would otherwise go in a values dot yaml file.

Common failures are a chart version that can't be found, values the chart rejects, and a Helm hook (a job the chart runs during install or upgrade) that fails.

## GitRepository.

A Git Repository is a source that watches a branch or tag of a Git repository directly. Some clusters use one, often the one that holds Flux's own configuration. This site delivers applications and infrastructure as versioned OCI artifacts instead; Your Flux Workflow gives the reasons.

## The Full Picture.

For a typical application, the resources connect like this:

In the figure: Three Flux resources. The OCIRepository, the source, polls the enterprise registry for new semver tags. When an artifact is available, a Kustomization applies its manifests to the cluster; a Helm Release does the same when the app ships as a chart.

## Quick Recap.

Here are six resources and, for each one, the type and what it does.

OCI Repository: type, Source; what it does, Fetches a pinned version (production) or the newest in a range (development) from a registry.

Kustomization: type, Reconciler; what it does, Applies a source's manifests, and prunes what was removed.

Helm Release: type, Reconciler; what it does, Installs and upgrades a Helm chart declaratively.

spec dot verify: type, Field; what it does, Refuses artifacts not signed by the expected identity.

service Account Name: type, Field; what it does, Limits what Flux may change when applying.

prune true: type, Field; what it does, Removing a manifest deletes the object.

Here are four commands and, for each one, what you'll learn.

kubectl get ocirepository dash N flux-system: Is Flux fetching the artifact?

kubectl get kustomization dash N flux-system: Were the manifests applied?

kubectl get helmrelease dash N namespace: Did the Helm release succeed?

the expression on the page: Why is something READY False?
