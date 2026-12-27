---
title: "Essential Helm Commands"
---

Substrate. Kubernetes, Deploying with Helm. Essential Helm Commands.

[pause 1]

Most of the work with a release happens after it's installed: a new image to roll out, a bad upgrade to undo, a question about what configuration is actually running in a shared environment. Each of those has a helm command, and about a dozen cover all of them. Half of the dozen only read, and are safe to run any time.

The examples use the my-web release of the podinfo chart from Your First Helm Deployment, with its committed values file my-web-values dot yaml.

What You'll Learn.

By the end of this article, you'll know:

The read-only commands for inspecting a release, and which of them can print credentials. The commands that change a release: upgrade, rollback and uninstall. How to preview an upgrade against the cluster before running it. How to see what Helm generated and how it changed between revisions.

When to use Helm and when to switch to kubectl.

In the figure: A decision fan with four branches. To see what's running, use the read-only helm list, helm status and helm get values. To change a release, use helm upgrade, helm rollback or helm uninstall, which change the cluster. To find what Helm did, use the read-only helm history and helm get manifest. To debug the application itself, go back to kubectl: logs, describe and port-forward.

## The Daily Toolbox (Read-Only).

These three commands only read. They change nothing in the cluster and can be run any time.

helm list.

It's the inventory of what's installed in your namespace: each release's name, revision, status, chart version and application version.

The revision number goes up by one with every upgrade and every rollback. Revision 2 means the release has changed once since it was installed.

Other namespaces: dash N namespace lists one other namespace; dash capital eh lists every namespace, but only if your account may read Secrets across the cluster, which developer accounts usually can't.

Safe (Read-Only).

helm status.

It shows the result of the last operation on the release, plus the chart author's NOTES: instructions specific to that chart, such as how to reach the application.

DESCRIPTION says what the last operation was: Install complete, Upgrade complete, Rollback to 1, or the error if it failed.

Safe (Read-Only).

helm get values.

It answers what configuration is actually running? from Helm's own record, not from the file you think you used.

dash dash all adds every chart default underneath your values: the complete configuration the templates were rendered with. dash dash revision 1 shows what an earlier revision used.

Read-only, but may show credentials: a chart that takes a password or token as a value stores it in the release, and helm get values prints it in plain text. Don't run it on a shared screen, and don't paste its output into a ticket without checking.

## Deployment and Management.

These commands change the cluster. Before any of them, confirm which cluster and namespace you're pointed at:

The command is on the page.

There are three to cover here: helm upgrade, helm rollback, and helm uninstall.

First: helm upgrade.

## Upgrade (Apply Changes).

Every change to a release (a new image tag, a different replica count, a new chart version) goes through helm upgrade.

The loop is always the same: edit the values file, commit it, upgrade with the full file:

dash dash install makes one command work whether or not the release exists yet: it installs the first time and upgrades after that. Pipelines use it so the same step runs on every deploy:

The command is on the page.

dash dash rollback on failure goes one step further: if the upgrade doesn't become ready within the timeout, Helm rolls the release back to its last good revision. (Older guides call this dash dash atomic; Helm 4 still accepts that name but warns that it's deprecated.)

A warning: Never use --set.

dash dash set puts configuration on the command line, where it's recorded nowhere but your shell history. If the release has to be rebuilt, upgraded by a teammate, or audited, the setting is lost. Commit every change to the values file before running helm upgrade.

In many clusters you won't run helm upgrade by hand at all. A GitOps controller such as Flux watches a Git repository and runs the upgrade for you through a Helm Release resource: you change the values in a pull request, and merging it is the deploy. What Is GitOps? explains the model.

Next: helm rollback.

## Rollback (Undo a Bad Deploy).

Helm keeps the previous revisions of each release (the last 10, by default), so a bad upgrade can be undone without rebuilding anything.

Check the history first, to pick the revision to return to:

Then roll back:

What actually happens: Helm takes the stored manifests of revision 1 and applies them as a new revision, 3. Kubernetes then applies the difference as it would any other change. Where the Pods themselves change, it replaces them gradually, and whether users notice depends on the application having readiness probes (Health Checks and Probes).

After a rollback, your committed values file still describes the bad revision. Fix the file to match before the next upgrade, or that upgrade will reapply the problem.

Last: helm uninstall.

## Uninstall (Clean Up Everything).

One command removes the release and every resource it created: Deployments, Services, ConfigMaps and the rest. Use it to decommission a release or to clean up after a test.

DANGER (Destructive: removes all release resources):

The command is on the page.

A warning: No undo for uninstall.

The release's history is deleted with it, so helm rollback can't bring it back. The way back is to install again from your committed values file. Check the release name and namespace before you press Enter.

## Troubleshooting and Investigation.

When something's wrong, the first question is what Helm actually did. Three commands answer it, and none of them change anything.

## View Release History.

Every install, upgrade and rollback adds a revision, and helm history lists them, newest last:

The code is on the page.

A failed upgrade shows as failed, with the error in DESCRIPTION. The last deployed or superseded revision before it is usually the one to return to.

## View Generated YAML.

A chart's templates turn your values into Kubernetes YAML, and helm get manifest shows that YAML exactly as it was sent to the cluster. When something is misconfigured, this is the ground truth.

Read-only, but may show credentials: the manifest includes any Secrets the chart created, and their contents are only base64-encoded, not encrypted.

Each document starts with a hash Source line naming the template it came from, which tells you where to look in the chart.

Two common follow-ups: find one resource, and compare two revisions.

A tip: New to pipes and grep?

The pipe sends the output of helm get manifest into grep, which keeps only the lines that match. diff compares two files line by line: less than marks a line from the first file, greater than the same line in the second. Pipes and Redirection in the Linux section covers the pattern, and you'll use it constantly in Kubernetes troubleshooting.

## The Golden Rule: Helm versus kubectl.

Helm and kubectl both talk to the same cluster, so for any task there's a question of which to reach for. The split is consistent:

Helm changes what should exist: the release, its values and its chart version. kubectl investigates what does exist: the running Pods, their logs and their events.

Here is what to use, depending on what you want to do.

Change configuration (replicas, image tag, env vars): use this, Helm; command, helm upgrade my-web chart dash F my-web-values dot yaml.

Undo a broken deploy: use this, Helm; command, helm rollback my-web revision.

Read application logs: use this, kubectl; command, kubectl logs deployment slash my-web-podinfo.

Debug a crashing Pod: use this, kubectl; command, kubectl describe pod pod-name.

Test the application from your machine: use this, kubectl; command, kubectl port-forward deploy slash my-web-podinfo 8080 port 9898.

Check what's running: use this, kubectl; command, kubectl get pods.

The one thing not to do with kubectl is change a release's resources directly (kubectl edit, kubectl scale). Helm's record doesn't include the change, so the next helm upgrade either puts its own value back or stops with a conflict error, depending on how the release was installed. Either way, the change belongs in the values file.

kubectl logs and the Helm workflow.

kubectl logs works the same however the Pod was deployed: Helm has no command for application logs. If reading logs is new, the approach on Reading Logs in the Linux section carries straight over: find the process, read its output, find the first error.

## Quick Recap.

The page has a table here of ten commands. For each one, it gives what it does and whether it is safe.
