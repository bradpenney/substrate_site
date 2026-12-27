---
title: "Essential kubectl Commands"
---

Substrate. Kubernetes, Your First Deployment. Essential kubectl Commands.

[pause 1]

kubectl has dozens of subcommands and hundreds of flags, but everyday work with an application uses a small, stable set: a few to look, a few to change things, and a few to find out why something broke. This article groups that set by what you're trying to do, shows the output each command really prints, and labels every one by what it can change.

What You'll Learn.

By the end of this article, you'll know:

The read-only commands for seeing what's running and why. The commands that change resources, and how to preview a change first. The troubleshooting commands for a failing release or a failing app. The flags that narrow, reformat and follow output. Which commands are read-only, which change things, and which destroy them.

## The Daily Commands.

Read-only commands come first because they can't change anything: you can run them as often as you like, in any namespace you're allowed to read.

In the figure: A Pod in the center with four read-only commands around it. kubectl get lists what exists and whether it is running. kubectl describe shows the detail plus recent events. kubectl logs shows what the application printed. kubectl explain gives built-in documentation for any field. None of them change anything, so they are safe to run as often as you like.

Each answers a different question, so pick the tab for the one you have:

There are four to cover here: kubectl get, kubectl describe, kubectl logs, and kubectl explain.

First: kubectl get.

## Get (Viewing Resources).

The kubectl get command lists resources. This is usually your first step when checking on deployments, debugging issues, or just seeing what's running.

Safe: Read-only.

Next: kubectl describe.

## Describe (Detailed Info).

When kubectl get shows something's wrong, kubectl describe usually shows why. It combines the object's settings, its current status, and its recent events: short messages the cluster records as things happen to an object.

Read the Events section at the bottom first: failed image pulls, scheduling problems and crashed containers all show up there. Events are kept for about an hour, so an old failure may no longer be listed.

Safe: Read-only.

Next: kubectl logs.

## Logs (Application Output).

The kubectl logs command shows what your application wrote to standard output and standard error: the same thing podman logs or docker logs shows for a container on your own machine.

Safe: Read-only.

Last: kubectl explain.

## Explain (Documentation).

The kubectl explain command prints the documentation for any resource type and any field in it. It reads the schema from your cluster's API server, so the answer matches the Kubernetes version you're actually running.

When you're writing YAML and can't remember a field name, kubectl explain answers faster than a search engine, and for your cluster's exact version.

Safe: Read-only; it only reads the API schema.

Typing kubectl hundreds of times a day is worth shortening. The shortcuts below are optional, and each is one line in your shell's startup file.

A tip: Shortcuts: aliases, tab completion, default namespace.

Shell aliases for the commands you run constantly:

The page covers this for bash or zsh (Linux or Mac) and PowerShell (Windows).

Now, for bash or zsh (Linux or Mac).

There's deliberately no alias for delete: a destructive command should take a little longer to type.

After adding these, run source home slash dot bashrc (or source home slash dot zshrc), then you can use k get pods instead of kubectl get pods.

Now, for PowerShell (Windows).

After adding these, restart PowerShell, then you can use k get pods instead of kubectl get pods.

To reload the profile without restarting, run dot dollar PROFILE.

Enable kubectl autocomplete for tab completion of commands and resource names:

There are three to cover here: bash, zsh, and PowerShell.

First: bash.

After adding, run source home slash dot bashrc or restart your terminal.

Next: zsh.

After adding, run source home slash dot zshrc or restart your terminal. If zsh reports command not found compdef, add autoload dash U Z compinit double ampersand compinit above that line.

Last: PowerShell.

After adding, restart PowerShell or run dot dollar PROFILE.

With autocomplete enabled: Press Tab while typing commands:

kubectl get po plus Tab, then kubectl get pods. kubectl describe pod my-app- plus Tab, then shows matching pod names. kubectl dash N plus Tab, then shows available namespaces.

A default namespace saves typing dash N on every command; Getting kubectl Access sets one, and its Switching Contexts section covers moving between clusters.

## Deployment Commands.

The next commands change what's running. In your own dev namespace the blast radius is your own work, but each one acts the moment you press Enter. The figure shows the rule that keeps changes manageable: the file is the record, and the cluster is made to match it.

In the figure: On the left, deployment dot yaml, kept in Git, says replicas: 3. kubectl apply makes the cluster on the right match the file: 3 Pods. kubectl scale changes the cluster but not the file, so the next apply resets it; it is break-glass only. kubectl delete removes resources with no confirmation.

There are three to cover here: kubectl apply, kubectl delete, and Scaling.

First: kubectl apply.

## Apply (Create or Update Resources).

The kubectl apply command is how you deploy applications. It reads YAML files and creates or updates resources to match what's in the file.

Example YAML that kubectl apply reads:

Note one. The API group and version that defines Deployments.

Note two. A Deployment manages ReplicaSets, which manage Pods.

Note three. Must be unique among Deployments in the namespace.

Note four. How many Pods to keep running.

Note five. The label that connects the Deployment, its Pods and any Service selecting them.

Note six. Pin a version; colon L eh T E S T changes underneath you.

Your First Deployment walks through every field, including resources.

apply also accepts a URL (kubectl apply dash F,), which applies whatever that address serves at that moment. Download and read the file first; then you know what you applied.

How it works: kubectl apply is declarative: it compares the file with what's in the cluster and creates, updates or leaves alone each object to match. Running it twice with the same file changes nothing the second time.

Preview first. kubectl diff shows exactly what apply would change, without changing anything:

The code is on the page.

No output means nothing would change. diff asks the API server to work out the result, so it also catches changes the server itself would make.

In many production clusters nobody runs apply by hand: you commit the file to Git and a GitOps controller applies it. What Is GitOps? explains the pattern.

Caution: Creates or modifies resources. Any change to the Pod template (image, environment variables, resources) replaces the running Pods through a rolling update.

Next: kubectl delete.

## Delete (Remove Resources).

The kubectl delete command removes resources. There's no Are you sure? prompt and no undo.

Deleting one Pod of a Deployment is a quick way to restart just that Pod: its ReplicaSet notices the shortfall and creates a replacement, with a new name. To restart them all, kubectl rollout restart (in the Troubleshooting section) replaces them gradually instead.

Despite its name, all covers only the common workload types (Pods, Services, Deployments, ReplicaSets and a few more), not ConfigMaps, Secrets or PersistentVolumeClaims.

A warning: Check Where You Are.

kubectl delete acts on your current context and namespace, and nothing about being in dev stops it reaching further. If your context points at a production cluster, or you add dash N production, the command deletes there, as far as your permissions allow. Run kubectl config current-context and check your namespace before deleting anything.

DANGER: Permanently deletes resources, with no confirmation prompt.

Last: Scaling.

## Scaling (Adjust Replicas).

Caution: Scaling changes running resources; check your context and namespace first.

Scale by changing replicas in the file and applying it, so the file stays the record of what should run.

Edit deployment dot yaml to change replicas 3 to replicas 5, then:

The command is on the page.

A tip: Break-glass only: kubectl scale.

kubectl scale deployment my-app dash dash replicas 5 changes the cluster directly and leaves the file behind, so the next kubectl apply of the old file sets the count back. Use it only in an emergency, and update the file straight afterwards.

## Troubleshooting Commands.

When something is wrong, these commands find out where. The figure is the order to use them in: first ask whether the latest release finished, then whether the app answers when you reach it directly.

In the figure: A triage tree. First, kubectl rollout status: did the latest release finish? If not, it is a bad release: kubectl rollout undo rolls back, then fix the YAML. If it finished, kubectl port-forward tests whether the app answers directly. If it does not, the app itself is failing: look inside with kubectl logs or kubectl exec. If it does, the app is fine and the problem is in front of it, in the Service or Ingress. Investigation commands are green; rollout undo is amber because it changes the cluster, so commit the fix to your YAML afterwards.

There are three to cover here: kubectl port-forward, kubectl exec, and kubectl rollout.

First: kubectl port-forward.

## Port Forward (Local Access).

The kubectl port-forward command opens a tunnel from a port on your laptop, through the API server, to a Pod in the cluster. Nothing is exposed to anyone else, which makes it the standard way to check an app that has no public address.

Naming the Service saves looking up a Pod name, but the tunnel still goes to one Pod, chosen when the command starts. If that Pod is deleted or replaced, the session ends and you run the command again (kubectl port-forward reference).

When to use this:

Testing an application before creating an Ingress. Accessing an internal service (an admin UI or metrics endpoint) that isn't publicly exposed. Debugging connectivity issues.

Safe: Changes nothing in the cluster; the tunnel exists only while the command runs.

Next: kubectl exec.

## Exec (Shell Into Pod).

The kubectl exec command runs a command inside a running container, much as SSH runs one on a remote server. It's the tool for questions logs can't answer: is the config file really mounted, can this container reach that service?

Danger: Why exec is often restricted.

Many companies restrict kubectl exec, especially in production. Here's why:

You're inside the cluster network: Once you exec into a Pod, you have network access to:

Internal services (databases, APIs, message queues). Other pods in the same namespace. Potentially other namespaces (depending on network policies). Secrets mounted as environment variables or files.

An attacker with exec access can:

Exfiltrate sensitive data from databases. Access internal APIs that should be isolated. Pivot to other systems within the cluster. Read mounted secrets and credentials.

The permission is pods slash exec in RBAC, so it can be granted in dev and withheld in production. A Forbidden error for exec is usually that policy working as intended.

Alternatives to consider:

kubectl logs answers most questions without entering the container. Metrics and traces built into the app answer the rest without anyone logging in. kubectl debug attaches a temporary debugging container to a running Pod (an ephemeral container, stable since Kubernetes 1.25), so the application's own image needs no debugging tools; it needs its own permission, and the Debug Running Pods guide shows it.

Temporary elevated access, through whatever approval process your company uses.

Typical uses, where you have exec access:

Check that config files are mounted where the app expects them. Test network connectivity to another service (with whatever tools the image has). Check environment variables (env). Inspect file permissions.

Caution:

Anything you change in the container's filesystem is lost when the container restarts, and never reaches the file you deploy from. You act with the container's network access and its mounted secrets. exec sessions can be audited; use them in dev and test, and in production only when your company's process allows it.

Last: kubectl rollout.

## Rollout (Manage Deployments).

The kubectl rollout commands watch, list and reverse Deployment updates.

Each change to the Pod template creates a new revision. CHANGE-CAUSE is copied from the Deployment's kubernetes dot io slash change-cause annotation; set it in your file's metadata dot annotations and the history explains itself. Without it the column says none. Older guides use the dash dash record flag to fill it in, but that flag is deprecated (Deployment docs).

restart works by stamping a timestamp annotation onto the Pod template, which is a real change to the Deployment and starts a rollout. It's how Pods pick up a changed ConfigMap or Secret that they read only at startup.

undo and restart change the cluster without changing your file. After an undo, fix the file to match, or the next apply brings the bad version back.

Caution: undo and restart replace running Pods; status and history only read.

## Useful Flags.

These flags work with most kubectl commands: they pick the namespace, change the output format, filter by label, and follow changes live.

There are four to cover here: Namespace, Output Formats, Labels, and Watch.

First: Namespace.

## Namespace.

By default, kubectl commands operate on your current namespace. These flags name another one, if your permissions allow it:

The command is on the page.

Next: Output Formats.

## Output Formats.

Get resources in different formats for parsing, saving, or detailed inspection:

The code is on the page.

Next: Labels.

## Labels.

Labels are key or value pairs attached to resources, and the way Kubernetes objects find each other: Deployments find their Pods by label, and so do Services.

A tip: Understanding Labels.

A Service whose selector matches no Pods is accepted without complaint and sends traffic nowhere, so a label mismatch is one of the first things to check when a Service doesn't answer. Your First Deployment has a diagram of the matching, and Understanding What Happened explains it in full.

Last: Watch.

## Watch.

dash dash watch keeps the command running and prints each change as it happens:

The code is on the page.

Combine flags: You can use multiple flags together, like the expression on the page.

## Command Cheat Sheet.

The ten commands from this article you'll reach for most, with their risk labels:

The page has a table here of eleven tasks. For each one, it gives the command and how safe it is.

## Real-World Workflows.

Three situations that come up every week, and the commands for each, in order.

There are three to cover here: Debugging a Broken Pod, Deploying an Update, and Checking Application Health.

First: Debugging a Broken Pod.

## Debugging a Broken Pod.

When you see a pod with status Crash Loop Back Off, Error, or Image Pull Back Off:

The code is on the page.

Next: Deploying an Update.

## Deploying an Update.

A new version goes out by changing the file, previewing, applying, and watching:

The command is on the page.

Last: Checking Application Health.

## Real-World Pitfalls.

These catch out experienced users as often as new ones, because each command looks harmless when you type it.

There are five to cover here: Wrong Namespace, --all Flag Danger, Label Selectors, kubectl apply Risks, and --previous Flag.

First: Wrong Namespace.

## The Wrong Namespace Trap.

The classic mistake is running a command in the wrong place: the wrong namespace, or the wrong cluster entirely.

You think you're in dev, but your context points at production. This leads to:

Deleting production pods by accident. Deploying test code to production. Scaling down production deployments.

Protection: Show the context in your shell prompt, keep production in a separate kubeconfig file, and check before anything destructive. Getting kubectl Access: Context Safety sets these up.

Next: --all Flag Danger.

## The dash dash all Flag Danger.

Two flags widen a command's reach: dash dash all selects every object of the type, and dash capital eh (short for dash dash all namespaces) extends it to every namespace.

Rule: with get and describe, these flags only widen what you see. With delete, they widen what you destroy.

Next: Label Selectors.

## The dash L Label Selector Trap.

A label selector matches every object carrying that label, including ones another team or tool created with the same common label (app equals web is a frequent collision). The habit from the delete tab applies every time: run the selector with get, read the list, then delete.

Next: kubectl apply Risks.

## The kubectl apply Isn't Always Safe.

kubectl apply is predictable, but a small edit can still disrupt a running app:

Changing anything in the Pod template (image, resources, environment) to every Pod is replaced. Changing a Service's selector, then traffic moves to different Pods, or to none. Applying an old copy of the file, then undoes whatever changed since.

Habit: run kubectl diff dash F before every apply, and read what it says will change.

Last: --previous Flag.

## The Forgotten dash dash previous Flag.

When a Pod is crash-looping, dash dash previous shows the run that actually failed.

## Quick Recap.

The same commands grouped by job, in the order a working session uses them:

The page has a table here of eleven categories. For each one, it gives the command and the purpose.

Look first, change second: get, describe and logs tell you the state before anything you run alters it.
