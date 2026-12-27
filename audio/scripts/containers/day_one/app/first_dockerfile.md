---
title: "Writing Your First Dockerfile"
---

Substrate. Containers, Containerize One App. Writing Your First Dockerfile.

[pause 1]

Your code runs on your machine. Now it has to run on a colleague's laptop, a build server, and a production host, each with its own versions of everything.

A Dockerfile solves that. It's a plain-text list of instructions that tells Docker exactly how to build an image containing your app and everything it needs to run. Each instruction adds a layer on top of the one before it.

A tip: Docker or Podman? Everything Here Works with Both.

Day One uses docker commands because Docker is the tool most workplaces meet first. Podman is worth knowing from the start: it has no root daemon and runs containers rootless by default, as your own user rather than root, which is the security standard this site teaches. Its commands match Docker's, so every command in this path works with podman in place of docker (alias docker equals podman is a common setup), and it builds the same Dockerfile unchanged. Getting Docker Running on Your Machine installs either one.

## What You'll Learn.

The instructions every Dockerfile needs, and what each one does. Why the FROM line rarely needs a full operating system. Why instruction order decides how fast rebuilds are. Running the app as a non-root user from the first Dockerfile.

## The Instructions, One at a Time.

A Dockerfile is a plain text file of instructions for building an image, read top to bottom. Here's a complete one for a small Python API; for another language the shape is the same and only the commands change.

FROM python port 3 dot 14-slim. The base image: an image someone else built, which this one is layered on top of. slim is a trimmed variant, which keeps the final image small.

WORKDIR slash app. Every instruction after this runs in slash app inside the image, created if it doesn't exist.

COPY requirements dot txt dot. Copy only the dependency list first, and install the dependencies as their own step before the code is copied in. This order is what makes rebuilds fast; more on that below.

COPY dot dot. Now copy the rest of the application code.

RUN useradd dash dash create home appuser. Create an ordinary user and switch to it for every later instruction and for the running container. Images run as root unless told otherwise.

EXPOSE 8000. Records which port the app listens on. It doesn't open the port; Building and Running Your Image covers publishing it.

The command a container runs when it starts from this image, as appuser because of the USER line.

A warning: Run as Non-Root From the First Dockerfile.

Containers run as root unless the image or the run command says otherwise, so the two lines above (useradd and USER) are the fix, not a formality. Under Docker's default setup, root in a container is the host's root user with some privileges removed: if an attacker gets code running in the app and then escapes the container, they're root on the host. Running the app as an ordinary user removes that step. Podman's rootless mode adds a second safeguard, mapping even the container's root to your own unprivileged user on the host, but the image should still not rely on it.

## Choosing a Base Image: You Don't Need an Operating System.

A common first Dockerfile starts from a familiar operating system: FROM ubuntu port 24 dot 04, then the expression on the page, building up the way a server would be set up. It works, and it produces an image nearly four times larger than it needs to be.

A container is a process using the host's kernel, so its image needs only the files that process uses, not a general-purpose OS. The Ubuntu base itself is small (81 megabytes), but installing Python through apt brings compilers, headers and other packages the app never calls: in a test build, 574 megabytes in all. Every one of those megabytes is pulled, stored, scanned for vulnerabilities and patched, for no benefit to the app.

In the figure: Two images drawn to scale. FROM ubuntu port 22 dot 04, about 700 megabytes or more: a full OS with a package manager, coreutils and hundreds of unused tools, then apt-installed Python and build tools you forgot to clean up, then your app. FROM python port 3 dot 12-slim, about 130 megabytes: a trimmed Debian base with Python already built, then your app. Every extra megabyte is pulled, stored and scanned.

The Dockerfile above starts from an official language image instead. python port 3 dot 14-slim, node port 26-slim and their equivalents for other languages are Docker Official Images, maintained by Docker together with each language's maintainers. They contain the language runtime, already built, on a trimmed Debian base: 149 megabytes for python port 3 dot 14-slim, with nothing to apt-get install by hand. The FROM line answers which operating system? with as little as possible.

The Suffix Ladder: -slim, -alpine, and Beyond.

Official language images usually come in a few variants. dash slim, used throughout this article, is a sound default: small, but still a Debian base with a shell and a package manager, which Debugging a Container That Won't Behave relies on when it opens a shell inside a container. -alpine variants are smaller, but use a different C library (musl instead of glibc), which sometimes breaks compiled dependencies in confusing ways. Smaller still are multi-stage builds, which compile in one image and copy only the result into another, and distroless images, which have no shell at all; both trade easy debugging for size and a smaller attack surface.

## Why Instruction Order Matters.

Each instruction in a Dockerfile produces a layer, and the builder caches each one. If an instruction and everything it depends on are unchanged since the last build, the cached layer is reused. That's why the Dockerfile above copies requirements dot txt and installs dependencies before copying the rest of the code.

The alternative copies everything first and installs dependencies after:

The code is on the page.

Change one line of application code and rebuild, and the COPY dot dot layer has changed, which invalidates every layer after it, including the dependency install. Every code change reinstalls every dependency, though none of them changed.

The same edit against both orderings shows where the cache breaks:

In the figure: The same edit to app dot py against two Dockerfile orderings. With dependencies copied first: FROM, COPY requirements dot txt and RUN pip install stay cached; only COPY. and RUN useradd rebuild, in seconds. With everything copied first: FROM stays cached, but COPY. rebuilds and so does RUN pip install, reinstalling every dependency every time, in minutes. Order layers from least to most frequently changed.

With the dependency list copied first, the install layer is rebuilt only when the dependencies change, and everyday code edits rebuild in seconds. The general rule: order instructions from the least often changed to the most.

## Keep the Build Context Small.

docker build sends the whole project directory to the builder as the build context: the dot git folder, virtual environments and anything else there, unless told otherwise. A dot dockerignore file, which Podman also reads, lists what to leave out:

The page shows it.

The last line matters beyond speed: dot env files often hold secrets. Leaving them out of the build context means COPY dot dot can't copy a credential into an image layer, where anyone who pulls the image could read it.

## Watch Out For.

Four mistakes account for most first-Dockerfile problems:

Starting from a general-purpose OS image (ubuntu, debian) instead of a language image. A bigger download, a slower build and more to patch, for the same running app; see Choosing a Base Image above. Using colon L eh T E S T, or no tag, for the base image. python latest becomes Python 3.15 one day without warning. python port 3 dot 14-slim holds the Python version, though the tag still moves to new patch releases and Debian updates; tags are labels that can be moved. Only a digest, python port 3 dot 14-slim sha256, names one exact image, and production builds should use one.

Baking in secrets. API keys, passwords and tokens don't belong in a copied file or an ENV line: they stay in the image's layers, readable by anyone who can pull it. Building and Running Your Image covers supplying them when the container runs. Expecting EXPOSE to publish a port. It's documentation for people and tools; the port is published when the container runs, not when the image is built.

## Quick Recap.

Here are seven instructions and, for each one, what it does.

FROM: Sets the base image everything else builds on.

WORKDIR: Sets the working directory for every instruction after it.

COPY: Copies files from your machine into the image.

RUN: Executes a command while building the image (installs, setup).

USER: Sets the user for later instructions and for the running container.

EXPOSE: Documents which port the app listens on.

CMD: The command that runs when a container starts.
