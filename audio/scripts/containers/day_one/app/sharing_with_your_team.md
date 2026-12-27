---
title: "Sharing It With Your Team"
---

Substrate. Containers, Containerize One App. Sharing It With Your Team.

[pause 1]

An image that builds and runs on one laptop is still invisible to a team, a CI pipeline or a platform. docker save can write an image to a file, but passing files around isn't a workflow. The standard answer is a registry: a server that stores images and serves them on request, as a Git remote does for a repository. An image is pushed up once, and anyone with access pulls the same bytes back down.

In the figure: Sharing an image. You docker push my-api port 1 dot 0 from your machine to a registry, where the tag is immutable: 1.0 always means these bytes. A teammate and a CI pipeline docker pull it, and a future platform pulls the same bytes.

## Tagging With Intent.

Before an image can be pushed, its name has to say where it's going and which version it is. docker tag adds a second name to an existing image:

The command is on the page.

The full name reads the expression on the page: the registry's address (docker dot io is Docker Hub), the account or organization that owns the repository, the image's name, and the version. Docker fills in docker dot io when the registry is left out, but writing it keeps the name unambiguous, and Podman needs it: Podman names a locally built image localhost slash my-api, and wouldn't know where to push a short name.

A warning: Tags Can Move; Digests Can't.

A tag is a label that points at an image, and whoever can push can point it somewhere else: pushing a new build as 1 point 0 replaces what 1 point 0 means for everyone who pulls it afterward. colon L eh T E S T is the extreme case, since it moves with every push. So push each build under a new version (1 point 0, 1 point 1, or the Git commit it was built from) and never reuse one. Some registries, such as Amazon ECR and Harbor, can be set to refuse overwriting a tag. What can't move is the image's digest, a SHA-256 hash of its contents, shown when you push. docker pull docker dot io slash yourusername slash my-api sha256 port 9f8e, always gets exactly those bytes, which is why production deployments refer to images by digest.

## Pushing the Image.

Caution (Publishes to a Remote Registry):

Docker login docker dot io dash U yourusername. At the password prompt, paste a personal access token created in the registry's account settings, not your account password. A token can be limited (to read and write, without account access, for example) and revoked on its own if it leaks. In a script or pipeline, dash dash password stdin reads the token from standard input, so it never appears in the command line or shell history.

Only layers the registry doesn't already have are uploaded. The python port 3 dot 14-slim base layers are already on Docker Hub, so the push sends little more than the layers unique to the app.

Docker Hub or a Company Registry.

Docker Hub is used here because anyone can create a free account to practice on. At work, images usually go to a private registry the organization runs or rents (Harbor, GitHub Container Registry, a cloud provider's registry). The commands are the same with a different address: docker tag my-api port 1 dot 0 registry dot example dot com slash team slash my-api port 1 dot 0, then push that name.

## Pulling It Somewhere Else.

On a teammate's machine, in CI, or on a platform, the image now arrives with one command:

No source code changed hands. The image is exactly what was built and tested, because an image is read-only and its digest identifies those bytes. Settings and secrets still have to be supplied where it runs, as in Building and Running Your Image.

Where This Push Leads in a Real Pipeline.

Like docker build, this docker push usually runs in a CI pipeline rather than by hand. Your Flux Workflow follows the image from there into a Kubernetes cluster, in a setup where two artifacts go to the registry: the image just pushed, and a separate package of the Kubernetes configuration that names which image to run. Flux, the deployment tool, watches the second one.

## Proving What You Pushed.

A registry hands out whatever it holds, so the people who pull an image eventually want two assurances: that it contains no known vulnerabilities, and that it really came from your build. Two practices provide them, and they're normally added to the CI pipeline rather than run by hand:

Scanning compares the packages inside an image with databases of known vulnerabilities. Trivy, an open-source scanner, does it with trivy image docker dot io slash yourusername slash my-api port 1 dot 0, and a pipeline can refuse to push an image with serious findings. A smaller base image, as in Writing Your First Dockerfile, means fewer findings to begin with.

Signing attaches a cryptographic signature to the image's digest, so anyone pulling it can check it was built by your pipeline and hasn't been replaced. Sigstore's cosign is the common tool, and platforms such as Flux and Kubernetes admission controllers can refuse images whose signatures don't check out.

## Watch Out For.

Three mistakes are common enough to check for every time:

Pushing to a public repository by accident. A Docker Hub repository created by a push gets the account's default privacy, which can be public (Docker Hub's Settings Default privacy shows it). Check before pushing anything containing proprietary code, and use a private repository or your organization's registry for anything not meant to be public.

Taking a successful push to mean a working image. The registry stores images; it doesn't test them. Pull it somewhere fresh and run it before announcing it. A setting that exists only in your own dot env dot local is an easy way to ship an image that works only for you. Pushing secrets because the repository is private. Private repositories still have members, get misconfigured and get copied. The rule from the first Dockerfile, no secrets in the image, has no exception for private destinations.

## Quick Recap.

Here are five commands and, for each one, what it does.

docker tag src tag registry slash namespace slash name tag: Adds a full registry name to an existing image.

docker login registry dash U user: Authenticates to a registry, with an access token as the password.

docker push: Uploads an image (its new layers) to a registry.

docker pull: Downloads an image from a registry.

name sha256,: Refers to one exact image by digest; tags can be moved.
