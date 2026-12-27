---
title: "Building and Running Your Image"
---

Substrate. Containers, Containerize One App. Building and Running Your Image.

[pause 1]

A Dockerfile is only the plan. Two commands turn it into something running: docker build reads the Dockerfile and produces an image, the blueprint from What Is a Container, Really? and docker run starts a container from that image, a running process.

Keeping the two steps separate matters because each proves less than it seems. A clean build shows the image was assembled, not that a container from it will start; a container showing Up has started, not necessarily answered a request. That makes three separate checks, build, run and verify, and this article takes them in order, so that a failure points to the step that failed.

## Building the Image.

docker build reads the Dockerfile top to bottom and runs each instruction as its own layer, the layering that made instruction order matter in Writing Your First Dockerfile. Run it from the directory containing the Dockerfile:

dash T my-api port 1 dot 0 names and tags the image: my-api is the name and 1 point 0 the version. Without a tag, Docker uses latest, which says nothing about which version it is. The trailing dot is the build context: the directory whose files the build can use, here the current one.

In Practice, a Pipeline Types This.

Running docker build by hand is how to learn what it does. On a team, the same command usually runs in a CI (continuous integration) pipeline such as GitHub Actions or GitLab CI, started automatically when code merges, followed by the docker push from Sharing It With Your Team. The flags are the same, so knowing the command by hand is what makes the pipeline's configuration readable.

A successful build has produced an image; listing it confirms that:

That's the blueprint, on disk. Nothing has run yet: the first check has passed, and it says nothing about the second.

## Running the Container.

The second check is whether a container from the image starts and stays up. docker run creates the container: it starts the image's command as a process, with a writable layer of its own.

Caution (Starts a Running Process):

The command is on the page.

The long string is the new container's ID: a process started, which says nothing yet about whether it's healthy or reachable. Three flags did the work:

dash D runs the container detached, in the background, and returns the terminal. dash P 127 dot 0 dot 0 dot 1 port 8000 port 8000 publishes port 8000 on this machine's loopback address and forwards it to port 8000 inside the container, the port the EXPOSE line recorded. dash dash name my-api-dev names the container for later commands, instead of the random name Docker would choose.

dash P causes the most confusion. Without it, the app's port exists only inside the container's own network namespace, its private network stack, and nothing on the machine can reach it, though the app is listening normally.

In the figure: Publishing a port. curl localhost:8000 on your machine reaches host port 8000, claimed by dash P 8000:8000, which Docker forwards to port 8000 inside the container's network namespace, where your app listens on 0 dot 0 dot 0 dot 0 port 8000. Run the same container without dash P and the port exists only inside: nothing routes in.

A warning: Publish to 127.0.0.1 Unless Others Need It.

dash P 8000 port 8000, without an address, publishes the port on every network interface, so anyone who can reach the machine can reach the app: on a laptop, everyone on the same Wi-Fi. Docker also redirects traffic to published ports before it reaches the input rules that Ubuntu's ufw firewall manages, so ufw doesn't block them (Docker's documentation). Prefixing 127 dot 0 dot 0 dot 1 limits the port to this machine. Publish more widely only when other machines are meant to connect.

## Passing In What the Image Shouldn't Contain.

A running container isn't necessarily a correctly configured one. The same image should run in development and in production with different settings, so settings are supplied when the container starts, not built into the image. Ordinary settings go in environment variables:

The code is on the page.

For more than a few values, dash dash env file reads them from a file, one NAME equals value per line, which keeps the command short.

Secrets (API keys, passwords, tokens) need more care than settings. Environment variables are easy to read back: docker inspect my-api-dev prints every one, and child processes and crash-reporting tools often copy the whole environment. The safer route is a file that's placed into the container when it starts, which the app reads. Both tools can do it:

The page covers this for Podman and Docker.

Now, for Podman.

Stores the secret once, from a file holding only the key.

Dash dash name my-api-dev my-api port 1 dot 0. The container sees it as slash run slash secrets slash api key, readable by its user. podman inspect shows the secret's name, never its value.

Now, for Docker.

Dash dash name my-api-dev my-api port 1 dot 0. Mounts the file read-only at the same path. Plain docker run has no dash dash secret option (Docker's secrets belong to Swarm and Compose), so this is a bind mount, and the file must be readable by the container's user (appuser). On a host with SELinux, such as Fedora or RHEL, add z after ro so the container is allowed to read it.

A warning: Keep Secret Files Out of Git and the Image.

Add the secrets directory, and any env file, to both dot gitignore and dot dockerignore. A key that reaches a Git repository or an image layer has to be treated as leaked and replaced.

With the container running, named and configured, the second check has passed. The third is the one that matters to whoever is waiting: does the app work?

## Verifying It Actually Works.

A container that docker ps lists as Up may still not be answering requests. Two checks close that gap: the container's status, then a real request.

STATUS Up means the process started and hasn't exited. It does not mean the app is serving requests. A request shows whether it is:

The command is on the page.

If that returns nothing, hangs, or reports connection refused, the process is up but something inside it isn't working, which is the situation Debugging a Container That Won't Behave covers. The container's own output usually says why:

The code is on the page.

All three checks passed in order: the image built, the container started and stayed up, and the app answered. When something goes wrong, finding which of the three failed narrows the problem more than anything else.

## Watch Out For.

Four problems come up in almost every first session:

Port is already allocated. Something on the machine, often a forgotten earlier container, already holds port 8000. docker ps finds it; or publish a different host port, dash P 127 dot 0 dot 0 dot 1 port 8001 port 8000. Expecting a running container to pick up code changes. A container runs the image it was started from. A code change means rebuilding the image, then replacing the container: stop and remove the old one, run a new one.

Expecting files written inside the container to last. The writable layer survives a stop and restart but is deleted with the container. Output written to the terminal (stdout) is kept for docker logs. Data that must outlive the container belongs in a volume, storage the container engine keeps separately: dash V my-api-data slash app slash data mounts a volume named my-api-data at slash app slash data, creating it the first time. Create that directory in the Dockerfile and give it to the app's user (RUN mkdir slash app slash data double ampersand chown appuser slash app slash data, before USER), so a new volume starts out writable by the app.

Forgetting the container is still running. With dash D it keeps running, and using memory, until stopped: docker stop my-api-dev at the end of a session.

## Quick Recap.

Here are nine commands and, for each one, what it does.

docker build dash T name tag dot: Builds an image from the Dockerfile in the current directory.

docker images: Lists images that exist locally.

the expression on the page: Starts a container in the background, with a port published to this machine only.

dash E KEY equals value or dash dash env file: Passes settings in at run time, not build time.

podman run dash dash secret name or dash V file slash run slash secrets slash name ro: Supplies a secret as a file, not an environment variable.

dash V volume slash path: Keeps data in a volume that outlives the container.

docker ps: Shows running containers and their status.

docker logs name: Shows a container's stdout or stderr output.

docker stop name: Stops a running container.
