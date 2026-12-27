---
title: "What Is GitOps?"
---

Substrate. GitOps, Working with Flux. What Is GitOps?

[pause 1]

When you join a team that uses GitOps, nobody runs kubectl apply to deploy. Changes go into Git, a tool called Flux puts them on the cluster, and people may not stop to explain why. This article explains why, and the rest of Day One builds on it.

What You'll Learn.

What GitOps is, and what it doesn't cover. The problem GitOps solves. How the GitOps reconciliation loop works. Where FluxCD fits in the picture. What changes for you as someone who deploys applications.

## The Problem GitOps Solves.

Before GitOps, deploying to Kubernetes looked something like this:

The code is on the page.

These commands work, but they leave the record of what's running in the cluster alone. The cluster knows what's running; nothing outside it does. Four problems follow:

Drift.

Someone ran kubectl edit to fix an incident at 2 AM. The change worked, so it stayed. Six months later, nobody knows why that setting differs from the files in Git. The cluster has drifted from what anyone intended.

GitOps: the cluster is continuously reconciled back to its declared state, so drift in anything declared is undone.

No Audit Trail.

Who deployed version 3.2.1, and when? What changed since 3.2.0? With kubectl apply, that information lives in cluster events, which expire after an hour by default, or in someone's shell history.

GitOps: every change is a Git commit. The full history is there, with author, timestamp, and diff.

Hard Rollbacks.

Something broke, and the last working state has to come back. With manual deploys, that means finding the right image tag and the right commands, and hoping nothing else changed.

GitOps: every release is a versioned, tested artifact. Roll back by pinning the last known-good version; there's nothing to reconstruct.

Inconsistent Environments.

Production got a hotfix that never made it back to staging. Staging has a config value that production doesn't. You're debugging a staging issue that can't reproduce in production, or vice versa.

GitOps: each environment runs a specific artifact version, and the same version is promoted forward. No environment carries a change the others can't see.

## The GitOps Approach.

GitOps rests on one idea: the cluster's desired state is declared in version control, and the cluster continuously brings itself into line with it.

In the setup this site teaches, that happens in three steps. The desired state, as Kubernetes manifests, is written and reviewed in Git. A release packages it into a versioned artifact, an Open Container Initiative (OCI) artifact stored in a container registry beside the images. And the cluster continuously reconciles toward that artifact: it compares what's running with what the artifact declares and corrects the difference. To run something different, change Git and release a new version. If someone changes the cluster directly, reconciliation reverses it.

First, a change becomes a versioned artifact:

In the figure: A merged pull request to main becomes a Git Hub Release tagged version 1 point 2 point 3, which triggers CI to build the artifact and push it to the registry, beside version 1 point 2 point 1 and version 1 point 2 point 2, each tag pushed once. Every release is a new version: a released tag is never pushed again.

Tags in a registry can technically be overwritten, so a released tag is never pushed again is a rule the pipeline keeps, and many registries can enforce it. Flux also records each version with its digest, a hash of the exact contents (v1 dot 2 dot 3 sha256,), so what ran is known precisely either way.

Then, inside the cluster, Flux reconciles toward that artifact, continuously:

In the figure: Inside the Kubernetes cluster, Flux polls the registry and detects the new version, version 1 point 2 point 3: the cluster pulls, nothing pushes in. Then, every interval, it runs the reconcile loop: compare the desired state the artifact declares with the actual state running, find any drift, and correct it by applying the difference.

No step runs kubectl apply by hand. The cluster pulls its own desired state, as a versioned artifact, and applies it continuously.

The figures simplify one thing: development and staging can follow each new version automatically, but production is pinned to one tested version and moved forward by a deliberate promotion. Your Flux Workflow shows how that works.

## The Four Principles of GitOps.

GitOps is defined by principles rather than by a tool. The OpenGitOps project, part of the Cloud Native Computing Foundation (CNCF), defines four:

There are four to cover here: Declarative, Versioned and Immutable, Pulled Automatically, and Continuously Reconciled.

First: Declarative.

The desired state is declared, not scripted. Instead of run these five commands to deploy, it's here is the YAML describing what should exist. Kubernetes is already declarative; GitOps extends that to the delivery process.

What this means for you: the Kubernetes manifests and Kustomize overlays are the source of truth, not the commands used to apply them.

Next: Versioned and Immutable.

Every change is a commit in Git, and every release is an artifact with a semantic version (semver: major dot minor dot patch), such as registry slash my-app-config v1 dot 2 dot 3. Git records who changed what, and when; the artifact records exactly what was deployed, identified by its digest. A branch can't do that: main today isn't main last week, but v1 dot 2 dot 3 sha256, is the same bytes for good.

What this means for you: the authorship trail is git log, and the exact version that ran is the artifact version. That's what gets pinned, audited and rolled back to.

Next: Pulled Automatically.

A software agent inside the cluster pulls the desired state from its source, the artifact registry, and applies it. Nothing outside pushes changes into the cluster.

This is the main mental shift: no one deploys to the cluster; the cluster fetches its own desired state. One consequence is that no pipeline needs credentials to the cluster.

Last: Continuously Reconciled.

The agent doesn't apply the state once and stop. It keeps comparing what's running with the declared state and corrects drift: if someone changes a declared setting by hand, the agent changes it back.

What this means for you: the cluster reflects the released artifact, and manual changes to anything it declares don't last.

## Where FluxCD Fits In.

FluxCD is an agent that implements these principles for Kubernetes. It runs inside the cluster as a set of controllers, watches sources (OCI artifact registries, Git repositories, Helm chart repositories), and continuously reconciles the cluster toward the declared state.

FluxCD and Argo CD.

Flux and Argo CD are the two widely used GitOps tools for Kubernetes. Both are graduated CNCF projects implementing the same principles. This section covers Flux only, because Flux is what I run and know in depth; with Argo CD, Day One's concepts still apply, though the resources, commands and workflow differ.

In the figure: Flux runs in your cluster as a set of controllers. The Source Controller watches OCI registries, Git repositories and Helm registries. The Kustomize Controller applies Kubernetes manifests. The Helm Controller manages Helm releases. The optional Image Reflector and Image Automation Controllers find new image tags in a registry and update them in Git. The Notification Controller reports to Slack, Git Hub status and webhooks.

Flux is composed of several controllers, each responsible for a specific part of the GitOps pipeline:

Source Controller: watches OCI artifact registries, Git repositories, and Helm registries for changes. Kustomize Controller: applies Kubernetes YAML (via Kustomize overlays or plain manifests). Helm Controller: manages Helm releases declaratively. Image Reflector and Image Automation Controllers: optional: one scans a registry for new image tags, the other writes the newest matching tag into Git. This site's workflow has a person choose the image version instead (see Your Flux Workflow), but many teams use them for development environments.

Notification Controller: sends deployment events to chat tools, Git commit statuses and webhooks, and receives webhooks that trigger an immediate check.

Day One doesn't need all of these. What matters is that Flux runs inside the cluster, polls its sources, and does the applying.

## What Changes for You.

For anyone who has deployed to Kubernetes by hand, the practical shift looks like this:

kubectl apply dash F deployment dot yaml: Commit the manifests to Git, open a pull request (PR), merge, release.

kubectl set image deployment slash,: Change the image tag in the config repository; the release produces a new artifact, which Flux deploys once it's promoted.

Did that deploy? to check kubectl rollout status: Did that deploy? to check Flux reconciliation status.

Rollback: kubectl rollout undo: SRE pins the artifact version; or revert your commit and let CI rebuild.

Who's Who: SRE versus Platform Team.

Three roles appear throughout Day One, as this site's workflow divides them. The platform team builds and runs the GitOps platform: installing Flux, and setting up sources, registries and credentials. The SRE (site reliability engineer) owns production: deployment, rollback, incidents and on-call. The developer writes the code, authors the deployment manifests, and publishes new versions. Publishing a version and promoting it to production are separate permissions: the developer publishes, an SRE promotes. Your Flux Workflow covers that split.

The habits change; the Kubernetes underneath doesn't. Pods still run, Deployments still manage ReplicaSets, Services still route traffic. GitOps changes how the desired state reaches the cluster, not what Kubernetes does with it.

A warning: Manual Changes Don't Last.

In a Flux-managed cluster, kubectl apply and kubectl edit still work, but Flux undoes changes to anything the artifact declares at its next reconciliation, which runs on an interval (often 5 to 10 minutes). A change meant to last has to go through Git and a release.

Two kinds of change survive, which is worth knowing when debugging. A setting the artifact doesn't declare (say, a label added by hand) is left alone, because Flux corrects only the fields it manages. And an object created by hand stays, because Flux deletes only objects it created itself.

## Quick Recap.

Here are seven concepts and, for each one, what it means.

GitOps: Desired state is declared in Git; the cluster continuously reconciles toward the released artifact built from it.

Declarative: You describe what you want, not how to get there.

Versioned artifact: A semver-tagged package of the manifests, identified exactly by its digest: what the cluster reconciles against.

Reconciliation: Flux continuously compares and corrects cluster state toward its declared state.

Pull-based: The cluster pulls its desired state from the registry; you don't push to the cluster.

FluxCD: The controller that implements GitOps for Kubernetes.

Manual change: Still works, but Flux reverts changes to declared fields at the next reconciliation.
