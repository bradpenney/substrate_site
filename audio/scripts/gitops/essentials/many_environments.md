---
title: "One App, Many Environments"
---

Substrate. GitOps, Working with Flux. One App, Many Environments.

[pause 1]

Dev, staging and production should run the same application with a few deliberate differences: more replicas here, a different URL there. In practice they drift. Someone raises a memory limit in production during an incident, nobody copies it back, and six months later a release that passed in staging fails in production for a reason no one can see.

The drift comes from keeping three copies. This article keeps one description of the application and writes down only the differences, so that the whole gap between staging and production is a file short enough to read in review. Then it promotes a release through the environments by version number, using the same artifact at every stop. It assumes the pieces from Flux Resources Explained: an OCI Repository that fetches a versioned artifact and a Kustomization that applies it.

What You'll Learn.

By the end of this article, you'll be able to:

Lay out a config repo with one base and an overlay per environment. Show exactly how two environments differ, before anything is deployed. Point three clusters at the same artifact, each applying its own overlay. Promote a release by changing one version, and roll it back the same way.

In the figure: A config repo holds one base and three overlays, dev, staging and prod. A release packages all of it as one signed artifact, version 1.3.0. Three clusters fetch the same artifact: dev follows any new version and applies overlays slash dev, staging follows release candidates and applies overlays slash staging, and production is pinned to exactly 1.3.0 and applies overlays slash prod.

## The Layout: A Base and Its Differences.

Everything the environments share goes in base. Each overlay holds only what's different about one of them:

The page shows it.

The base is ordinary Kubernetes YAML, listed in a kustomization dot yaml. It should be valid on its own, with the smallest sensible settings:

The code is on the page.

Note one. The image version lives in the base, so every environment gets it from the same line.

Note two. The base names a ConfigMap that it doesn't define. Each overlay supplies its own.

An overlay starts from the base and changes it:

Note one. Everything in the base, included by reference. There's no copy to fall behind.

Note two. Generates the ConfigMap with a hash of its contents in the name, and updates the Deployment to match. Changing a setting changes the name, which makes Kubernetes roll the Pods. A plain ConfigMap would change without the running Pods noticing.

Note three. A fragment of the Deployment, merged over the base.

The container's name is how Kustomize knows which container to merge into. Leave it out and the patch has nothing to match.

The dev and staging overlays are the first file again, with other values and no patch.

## See the Difference Before It Ships.

The point of the layout is that a reviewer can ask what's different about production and get a complete answer. kubectl has Kustomize built in, so both sides can be built and compared without touching a cluster:

The command is on the page.

If something in that list surprises you, it's a question for the review. If a difference you know about is missing, someone made it by hand, and Flux is about to undo it. Building every overlay in continuous integration (CI) on each pull request also catches the commonest mistake here, a change to the base that breaks an overlay nobody was looking at.

A tip: What Belongs in an Overlay.

Size, addresses and log levels do. Behaviour mostly doesn't. Each switch that's on in production and off in staging is something staging can't test, so keep that list short and be able to give the reason for every entry.

## One Artifact, Three Clusters.

A release of the config repo packages the whole deploy directory, base and all three overlays, as one signed artifact. Staging and production then receive the same bytes, and what passed in staging is what production gets.

Each cluster has its own OCI Repository and Kustomization, and they differ in two places. The first is which versions it accepts:

The newest version, including pre-releases such as 1 dot 3 dot 0-rc dot 1. In a semver range, the trailing -0 is what lets pre-releases in; equals 1 dot 0 dot 0 alone skips them.

Changed on purpose, by a person, in a reviewed pull request. The signature check and registry credentials from Flux Resources Explained belong here too; they're left out to keep the comparison short.

The second is which overlay it applies, and it's one line:

Staging's says dot slash overlays slash staging. Everything else is the same.

These two resources belong to each cluster's own configuration, outside the application's artifact. An artifact that contained its own version pin would have to be released again to be promoted.

## Promotion Is a Version Number.

With that in place, a release moves through the environments without being rebuilt or edited on the way:

Dev and staging pick it up. The config repo releases v1 dot 3 dot 0-rc dot 1. Both clusters accept pre-releases, so both apply it within one interval. The candidate gets its final name. It passed, so the pipeline adds the tag version 1 point 3 point 0 to the artifact that's already in the registry. Nothing is rebuilt: both tags name the same bytes, with the same signature.

Production's pin moves. A pull request changes tag version 1 point 2 point 4 to tag version 1 point 3 point 0. That one line is the deployment, and its review is the approval.

Rolling back is the same line in the other direction. version 1 point 2 point 4 is still in the registry, base and overlays together, so production returns to a combination that's known to have worked and not to half of one.

## Why This Matters for Platform Work.

Drift becomes visible. A difference between environments is either in an overlay, where it can be read, or made by hand, where Flux removes it. It worked in staging means something. The artifact is identical, so what's left to suspect is the overlay's few lines and the environment itself.

Audits get short answers. What runs in production, since when, and who approved it are one file's history.

## Common Pitfalls.

A branch per environment. It looks natural and turns every promotion into a merge, with conflicts, and with changes that reach production without having been in staging. Use directories on one branch, and versions to promote. A base that names an environment. Once the base says prod anywhere, every other overlay exists to undo it. The base holds what's true everywhere.

Secrets in an overlay. secret Generator with real values puts credentials into Git and into the artifact. Overlays refer to Secrets by name, and External Secrets Operator supplies the values in each cluster. Overlays built on overlays. Two levels can be followed in your head. With four, nobody can say where a value came from without building it.

## Quick Recap.

Here are six pieces and, for each one, what it holds.

Base: Everything that's true in every environment, including the image version.

Overlay: One environment's differences, and nothing else.

Artifact: The base and all the overlays, versioned and signed once.

OCI Repository ref: Which versions this cluster accepts: a range, or one exact tag.

Kustomization path: Which overlay this cluster applies.

Promotion: Changing production's tag in a reviewed pull request.
