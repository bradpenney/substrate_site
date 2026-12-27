---
title: "Deploying Platform Services with Flux and OCI Artifacts"
---

Substrate. GitOps, Delivering a Platform. Deploying Platform Services with Flux and OCI Artifacts.

[pause 1]

An edge stack is the set of services that put applications on the internet: here, Traefik and its Gateway for routing, cert-manager for TLS certificates, and external-dns for DNS records. Once their manifests are written, the remaining question is how they reach the cluster, and kubectl apply dash K is the tempting answer.

How the stack is delivered decides what kind of platform it is. Applied by hand, the cluster holds state that exists only because someone once ran the right commands in the right order. Delivered as this article shows, the cluster is a consequence of one rule: if it isn't in the artifact, it doesn't exist. Everything that is in the artifact exists on every cluster that subscribes to it, with a version number. The sections below apply that rule to one question each.

What You'll Learn.

The delivery chain: config repo, CI, a signed and versioned OCI artifact, Flux reconciliation, with no hands in the middle. How to lay out the platform config repo, and why the artifact must be self-contained. The cluster-side resources: a pinned, signature-checked OCI Repository, and two Kustomizations applied in dependency order.

What happens to manual changes, and why Flux undoing a hotfix is the intended behavior. How promotion works: publishing a version and deploying it are separate, deliberate acts.

In the figure: The edge stack's path. Where people work: the config repo holds platform slash controllers (Traefik, cert-manager and external-dns) and issuers, with pull requests, reviews and history; on a release tag, CI runs flux push artifact and cosign sign into an OCI registry, where platform-config v1 dot 4 dot 2 is a versioned tag pushed once. Where the cluster pulls: an OCIRepository pinned to version 1 point 4 point 2, with its signature checked, feeds two Flux Kustomizations, the controllers first and then the issuers, with prune and health checks, which produces the running edge stack, exactly what the artifact declares. No one runs kubectl apply: the only way in is a reviewed change and a new version.

## The Rule, and the Chain That Enforces It.

Day One covered the model: the cluster continuously reconciles itself to a declared state, and that state travels as an OCI artifact, a versioned bundle in a container registry rather than a Git branch a controller polls. This article is the platform engineer's side: building that artifact and the resources that consume it.

The chain has four links, and people work in only the first:

The config repo, where manifests live, change by pull request (PR) and keep their history. CI packages a release into an OCI artifact and signs it, producing platform-config v1 dot 4 dot 2 in the registry. An OCI Repository in the cluster points at that artifact, pinned to a version, and checks the signature.

Kustomizations apply what's inside, in dependency order, on an interval, and remove what's no longer there.

Nothing in the chain is a command someone runs; every link is a declaration that something reconciles. That's the standard I run, because state created by typing can't be reviewed, versioned, rolled back or rebuilt.

## The Config Repo: What Goes in the Artifact.

Each platform service gets a directory, and the top level splits into two parts that Flux applies in order: the controllers with their custom resource definitions (CRDs) first, then the configuration that depends on them.

Each service keeps its own kustomization dot yaml (the Kustomize file, not the Flux resource of the same name), so each can be reviewed and versioned on its own, and later split into its own Flux Kustomization if it needs one.

The split exists because of the Cluster Issuers. Applying one requires more than its CRD: cert-manager runs a validating webhook that checks every cert-manager object, and until that webhook's Pod is ready, the API server rejects the issuers. Flux applies the CRDs in a single Kustomization before the objects that use them, but it can't make a webhook ready sooner. A second Kustomization that waits for the first solves it, as the cluster-side section shows.

Two more decisions in the layout carry the rule:

Everything upstream is vendored. The Gateway API CRDs and cert-manager's manifests are copied into the repo at a pinned version, never fetched from the internet at build or deploy time. The artifact is then self-contained: it deploys the same way with or without internet access from the cluster, this year or next. Upgrading a dependency is a PR that changes vendored files, so it's visible, reviewable and revertible.

No secrets in the artifact. The Cloudflare token external-dns needs and the Automatic Certificate Management Environment (ACME) account key that cert-manager uses never go in it. Secrets reach the cluster through their own channel (External Secrets Operator, syncing from a secret manager); the artifact refers to Secrets by name, so it stays safe to store, copy and audit.

## Packaging: A Version Number for Your Platform.

Cutting a release (tagging version 1 point 4 point 2 in the config repo) triggers CI, which packages and signs the artifact in two steps of the pipeline definition:

Pushes the platform directory as an artifact tagged with the release version, with its source repository and commit recorded as metadata, so every cluster can say exactly where its configuration came from. The JSON output gives the digest, the hash that identifies these exact bytes.

Signs the artifact by digest with cosign. In CI this is keyless signing: the CI system's identity token is the credential, so there's no signing key to store or leak.

The registry should refuse to overwrite an existing tag (Harbor, Amazon ECR and most others can enforce this), so version 1 point 4 point 2 names the same bytes today, next month and during the incident review. That tag is the unit everything else works with: a number to pin, promote, diff and roll back to.

## The Cluster Side: Two Small Resources.

The cluster subscribes with the resources Flux Resources Explained taught developers to read, written here from the platform side:

Note one. Production pins an exact version. Semver ranges (the expression on the page) suit development clusters that track the newest release, but a production cluster states exactly what it runs, and changing this line is the deploy: one reviewable diff.

Note two. Read-only registry credentials, synced into a Secret by External Secrets Operator. The manifest names the Secret; it never contains it.

Note three. Flux refuses any artifact that isn't signed by this identity: the config repo's release workflow, running for a version tag. Someone holding stolen registry credentials can push an artifact, but can't make the cluster apply it.

Note four. Where in the artifact to build from: the controllers directory first.

Note five. prune true is the rule with teeth: remove a manifest from the artifact and Flux removes the object from the cluster. The artifact is an allow-list of what may exist, the same zero-trust shape as the rest of the platform. It cuts both ways: a manifest removed by mistake is an object deleted on purpose, so a release diff's deletions get the same review as its additions.

Note six. wait and timeout make the Kustomization report health, not just applied: if Traefik's Deployment never becomes ready, the reconciliation fails visibly in flux get kustomizations. The status-reading steps from Day One apply unchanged.

Note seven. Nothing in dot slash issuers is applied until platform-controllers is Ready, which, with wait true, means cert-manager's webhook is running.

These Kustomizations don't set service Account Name, deliberately: installing CRDs and cluster-wide roles needs cluster-wide permissions, which is what Flux's own account has. The Kustomizations for application teams are the ones that set it, limiting each team to its own namespace.

These resources live in the cluster's own bootstrap configuration, which is itself in Git. It's declarations all the way down: the only human acts in the system are reviewed merges and releases.

## The Reconciler Ate My Hotfix (Good.)

A constructed but typical example shows where the rule bites. At 11pm, someone runs kubectl edit on the Traefik Deployment, raises a resource limit, watches the incident clear, and goes to bed. By 11:10 the change is gone: Flux compared the cluster with version 1 point 4 point 2, found drift, and put it back.

That's the system keeping its one promise: the cluster runs what the artifact declares. A fix that exists only in the cluster is invisible to review, missing from the next rebuild, and contradicts everything the repo says. The 11pm fix follows the same path as an 11am one: change the manifest, merge, release version 1 point 4 point 3, move the pin. In a real emergency, suspend the Kustomization (flux suspend kustomization platform-controllers), make the fix by hand, put the same change through the repo straight away, then resume; Flux undoes anything the repo doesn't hold.

kubectl apply still has a place: experimentation. A kind cluster on a laptop, a scratch namespace, an afternoon of finding out whether something works: apply freely, then throw it away. Experiments are applied by hand; platforms are reconciled from artifacts.

The versioned artifact also separates publishing from deploying. Releasing version 1 point 4 point 3 publishes: nothing anywhere runs it yet. Changing a cluster's pinned tag deploys, a separate decision someone owns. In regulated environments the two belong to different roles; even for a team of one, keeping them apart is what gives what's running in production? an exact answer.

## Why This Matters for Platform Work.

This delivery model pays off in three recurring situations:

A second cluster is a re-run, not a rebuild. A disaster recovery (DR) site, a staging cluster, a replacement after a failure: install Flux, apply the bootstrap configuration, and the whole edge stack comes back from the artifact. Anything lost in that rebuild was drift. Rollback is a one-line diff. If version 1 point 4 point 3 breaks routing, change the pinned tag back to version 1 point 4 point 2 and merge. There's nothing to reconstruct from memory.

The audit trail is complete. What changed is in git log; what's deployed where is each cluster's pinned tag; what ran during an incident is a signed artifact that can be pulled and inspected byte for byte.

## Common Pitfalls.

Three surprises come up often enough to recognize on sight.

There are three to cover here.

First: Pushed v1.4.3, nothing changed.

Working as designed: the cluster is pinned to version 1 point 4 point 2, and publishing deploys nothing. Promotion is changing the pinned tag in the cluster's configuration and merging. Automatic tracking, for a development cluster, is what a semver range on the OCI Repository is for: an explicit choice, never the production default.

If the pin was moved and the status shows a verification error, the artifact's signature didn't match the expected identity: check that the release workflow signed it, and that the subject pattern matches the workflow's path.

Next: Prune deleted something I needed.

Then it had been in an earlier version of the artifact and was removed from this one, deliberately or not. (Flux prunes only objects it created itself, so something applied by hand is never pruned; it's just left unmanaged.) The recovery is adding the manifest back to the config repo and releasing, never re-applying by hand. For objects that hold data, such as a PersistentVolumeClaim, the annotation kustomize dot toolkit dot fluxcd dot io slash prune disabled keeps Flux from deleting them even when their manifest disappears.

Last: The Kustomization is failing health checks.

flux get kustomizations shows READY as False after a version bump. With wait true, applied isn't enough; something (say, the new Traefik image) never became ready. The Day One diagnosis order applies: the source first (is the artifact fetchable and correctly signed?), then the Kustomization's events, then the workload it's waiting on. Pin the previous tag while investigating: one diff restores service.

## Quick Recap.

The page has a table here of eleven concepts. For each one, it gives what to know.
