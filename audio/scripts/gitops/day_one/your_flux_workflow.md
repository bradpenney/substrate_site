---
title: "Your Flux Workflow"
---

Substrate. GitOps, Working with Flux. Your Flux Workflow.

[pause 1]

After a pull request (PR) is merged and a release is cut, the obvious question is whether the change is running. The answer depends on a pipeline with more steps than Flux noticed the commit and applied the YAML, and this article walks through each of them.

What You'll Learn.

Why this site's setup has Flux pull versioned OCI artifacts rather than watch a Git repository. The full path from a code change to a running deployment. Which part of that path belongs to the developer, and which to the SRE. What a version number identifies, and how rollback works.

## Why Not Just Poll GitHub?

Flux can watch a Git repository directly (the Git Repository source) and apply whatever the branch holds. Many tutorials start there, and it works. The setup I run, and this site teaches, puts a versioned artifact between Git and the cluster instead, for three reasons:

Runtime Dependency on a Git Forge.

A Git forge (GitHub, GitLab and the like) is built for code review and collaboration. Point Flux at one, and the cluster's ability to deploy depends on the forge staying up. Forges have outages, and a self-hosted one is often less available than the managed service.

The cluster already depends on a container registry for every image it runs (Harbor, Amazon ECR and JFrog Artifactory are common), and registries are built to be pulled from constantly. Keeping manifests there too means one dependency instead of two. Either way, an outage doesn't stop running workloads; it stops new changes reconciling until the source is back.

What I run: Flux reads from the registry, never from the forge.

No Semantic Versioning.

A branch moves: main today isn't main yesterday. A commit hash is exact, but says nothing about order or compatibility, and the manifests behind release 1.2.3 is something people have to look up.

What I run: each release is an artifact with a semantic version, such as registry slash my-app-config v1 dot 2 dot 3, and Flux records its digest (v1 dot 2 dot 3 sha256,), a hash of the exact contents. Any version can be audited, promoted or rolled back to by name.

Registry Controls Apply to Manifests Too.

Registries offer controls built for release artifacts: permissions per folder, rules that stop a tag being overwritten, retention policies, and signatures that Flux can check before applying anything.

What I run: manifests are released like images, with the same controls.

## The Enterprise GitOps Pipeline.

The flow has two halves. First, two repositories, one for the application code and one for its Kubernetes configuration, each release an artifact to the registry:

In the figure: Two repositories feed one enterprise registry, Harbor, ECR or Artifactory. The application repo, your code, releases through CI that builds the container image registry slash my-app v4 dot 7 dot 0. The Git Ops config repo, manifests that may bundle several services, releases through CI that packages the OCI manifest artifact registry slash my-app-config v1 dot 2 dot 3, which declares image version 4 point 7 point 0. One tag pins both.

That's two repositories, two pipelines and two artifacts, both landing in the same registry:

The container image, built from the application repo and versioned on its own track (say version 4 point 7 point 0). The OCI manifest artifact, built from the config repo and versioned separately (say version 1 point 2 point 3). The manifests inside it name the image tag to run, version 4 point 7 point 0 here. Flux watches the artifact's tag, not the image's.

An OCI artifact is any content stored in a container registry using the Open Container Initiative's format; here, it's a bundle of YAML files rather than a runnable image.

Once both are in the registry, the second half begins: Flux reconciles the cluster from the manifest artifact.

In the figure: The second half of the pipeline. Inside the Kubernetes cluster, the OCIRepository, a Flux source, polls the enterprise registry on an interval and fetches the config artifact: the pinned tag in production, the newest semver match in lower environments. The Kustomization, a Flux reconciler, applies the manifests to the workloads. Every arrow starts inside the cluster: nothing outside holds credentials to it.

Flux watches the manifest artifact through an OCI Repository resource, which names either one tag or a semver range. When a matching version is available, Flux fetches the artifact, and a Kustomization applies its manifests to the cluster. At runtime, Flux never contacts the Git forge.

A warning: Production Pins; It Doesn't Float.

A semver range like equals 1 dot 2 dot 0 follows the newest matching artifact, which suits development and staging. Production pins one tested version (say version 1 point 2 point 3) and moves forward only when someone promotes a new one, so a release can't reach production by accident.

## Your Role as a Developer.

The developer's part of the workflow is deliberately small:

In the figure: A developer's workflow in three lanes. App repo: write code, open a PR, merge, and CI builds image version 4 point 7 point 1. Config repo: bump the image tag from version 4 point 7 point 0 to version 4 point 7 point 1, open a PR, merge, and CI pushes OCI artifact version 1 point 2 point 4 to the prod folder. Those two lanes are your part. Production: an SRE deploys version 1 point 2 point 4. Both of your steps are reviewed merges; nothing you run touches a cluster.

Two repositories means two PRs, but both are the same kind of work: edit, open a PR, get it reviewed, merge. The image tag is changed in the config repo by hand (a deliberate choice: a person decides which image version ships), and the config repo's release pushes the new artifact into the registry's production folder.

That change is usually one line in a manifest:

The code is on the page.

After review and merge, the config repo's release turns that diff into artifact version 1 point 2 point 4. That one line is often the whole change a developer makes.

The push is also where the developer's permissions end. They hold push-only rights to the production folder: they can add a new artifact version, but can't overwrite, delete or reconfigure what's already there, and that rule is also what keeps a released tag from changing. They can't deploy it either. An SRE deploys by moving the version production's OCI Repository is pinned to; until then, production stays on its current tested tag (see Flux Resources Explained).

So the developer doesn't:

Change the cluster directly. Deploy or promote anything to production. Overwrite, delete or reconfigure existing artifacts in the production folder.

The developer's part ends when the config-repo change is merged and the new artifact is in the registry.

A warning: Who Ships It to Production? (Segregation of Duties).

Publishing an artifact and deploying it are separate permissions. The developer's release puts a new version in the production folder, with push-only access. Moving production to that version is the SRE's (site reliability engineer's) job. The person who wrote a change can make it available but can't ship it alone. That split is called segregation of duties, a common control in regulated organizations and often an audit requirement.

That covers who ships a change. Where the manifests live in the first place is a separate design choice.

A tip: Why Two Repositories.

I keep the application repo (the code) apart from the config repo (Kubernetes manifests and Flux definitions). One config repo can then hold the manifests for several services, and configuration changes get their own PR and release flow, independent of any one application's code. A release from the config repo is what produces the next manifest artifact.

## What Gets Versioned.

The manifest artifact has its own semantic version, and that's the version Flux watches. A tag like version 1 point 2 point 3 on the artifact means:

The manifests name a specific container image, registry slash my-app v4 dot 7 dot 0, which has its own version track and needn't match the artifact's. The replica count, resource limits, ConfigMap values and everything else are exactly what the config repo held when version 1 point 2 point 3 was released.

That combination passed CI's checks. That exact state can be deployed, rolled back to or promoted by naming version 1 point 2 point 3.

It's the version SREs cite in incident reports, deployment logs and change records.

## Rolling Back.

In this model, the on-call SRE rolls back by pinning production's OCI Repository to an earlier tag. Nothing has to be built, because the earlier version is still in the registry. The pin is itself declared configuration, so the SRE changes it the same reviewed way it's normally changed, and Flux applies it at the next reconciliation (or at once, with flux reconcile).

The other route is rolling forward: revert the bad change in the config repo and release a new version, say version 1 point 2 point 5, whose contents match an earlier good one. Either way, kubectl rollout undo isn't used, because Flux would put the declared version straight back.

## Quick Recap.

Here are six questions and, for each one, the answer.

What does Flux poll?: A container registry holding OCI artifacts, never the Git forge.

What is the deployment artifact?: An OCI artifact containing versioned Kubernetes manifests.

What does the developer do?: Change code and the image tag, merge both PRs, release the config artifact.

Who deploys to production?: An SRE, by moving production's pinned version.

How are deployments versioned?: Semantic version tags on the artifact (version 1 point 2 point 3), recorded with their digest.

How do you roll back?: The on-call SRE pins the OCI Repository to an earlier tag.
