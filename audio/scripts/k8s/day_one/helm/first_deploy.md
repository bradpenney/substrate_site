---
title: "Your First Helm Deployment"
---

Substrate. Kubernetes, Deploying with Helm. Your First Helm Deployment.

[pause 1]

Helm doesn't deploy files one at a time; it installs a chart as a release. A release is one named installation of a chart in one namespace, with its own settings and its own history. The same chart can be installed several times side by side, as web-a and web-b for example, and each is upgraded, rolled back and removed separately. This article installs a release, changes it, undoes the change, and removes it.

Charts reach you from two places: your own team's build pipeline, or a third party that publishes one. The steps before helm install differ between the two; everything after it is the same.

What You'll Learn.

By the end of this article, you'll be able to:

Install a chart from your team's pipeline or from a third-party OCI registry, pinned to an exact version. Configure it with a small, committed values file that holds only what you change. Confirm it's running with helm and kubectl, and wait for readiness at install time. Upgrade and roll back a release, and keep your values file in step with what's running.

Remove the release and know what goes with it.

In the figure: A route map. You need to deploy something, and the route forks by where the chart comes from. For your own app, the chart comes from your CI pipeline as a directory or.tgz file, and you set your values such as the image tag and replica count. For a third-party tool, the chart comes from the vendor's repository; you export its default values with helm show values and edit them. Both routes rejoin at helm install with your values file, then verify with helm list and kubectl get all, ending at a running release.

## Which Scenario Are You In?

Pick the tab that matches where your chart comes from. Both install into your current namespace, so check that first.

A warning: Check Your Namespace First.

helm install deploys into your current namespace unless you pass dash N. Before running any install command, confirm you're in the right place:

If nothing prints, you're in the namespace called default. For a refresher, see Verifying Your Connection.

Scenario 1: The CI CD Chart.

Your situation: your team's CI CD (continuous integration and delivery) pipeline, in Jenkins, GitLab or GitHub Actions, builds your application's container image and packages a Helm chart for it. You need to deploy that application to a development namespace.

What you have: a chart directory containing Chart dot yaml, values dot yaml and a templates folder (or the same thing packaged as a dot tgz file), and usually a values file per environment beside it.

## Examine values.yaml.

A chart's templates turn settings into Kubernetes YAML; its values dot yaml holds the default for every setting. To deploy, you change values, never templates. Keep the chart's defaults as they are, and put what differs in development in its own file, committed to version control next to the chart:

Note one. How many copies of the application to run.

Note two. Where the pipeline pushed the image.

Note three. The exact version the pipeline built; never latest, so every install of this file runs the same code.

Note four. What the container reserves on a node. Resource Requests and Limits explains how to choose these numbers.

Which keys exist (replica Count, image dot tag, resources) depends on the chart: they're whatever its templates read. The chart's own values dot yaml lists them all.

A warning: Edit the File, Then Commit.

Commit values-dev dot yaml before running helm install. Every deployment should be reproducible from your repository, by a teammate or a pipeline, with no settings that live only on your machine.

## Install the Release.

From the directory that contains the chart:

Caution (Modifies Resources):

dash dash wait makes Helm wait until the new resources are ready (Pods running and passing their readiness checks) before reporting success, up to the dash dash timeout. Without it, STATUS deployed only means the cluster accepted the YAML.

Scenario 2: The Vendor Chart.

Your situation: you need to run software someone else packages: a web application, a cache such as Redis, a monitoring tool such as Prometheus. The project or vendor publishes a chart for it.

What you have: a chart address from the project's installation instructions. This article uses podinfo, a small demonstration web application whose chart is published at oci slash slash ghcr dot io slash stefanprodan slash charts slash podinfo (an OCI registry address, as covered in Getting Helm Access).

## Find the Available Settings.

Every chart has different settings. Export the chart's defaults to a file so you can read them, pinning the chart version you mean to install:

Safe (Read-Only):

podinfo-defaults dot yaml is over 400 lines, most of them comments describing each setting. It's reference material: you don't install from it.

dash dash version matters. Without it, Helm installs whichever chart version is newest at that moment, so the same command can install different software next week.

## Customize, Commit, and Deploy.

Write a new file containing only the settings you're changing, copied from the defaults with your values in place, and commit it to version control. A short file makes it obvious, in every later review, what you changed from the chart's defaults:

Note one. The chart's default is 1.

Note two. Text the podinfo web page displays; it makes each change easy to see.

A warning: Never Use --set.

helm install dash dash set key equals value puts configuration on the command line, so it exists nowhere but your shell history. If the release has to be rebuilt, upgraded by a teammate, or audited, there's no record of it. Put every setting in a committed values file.

Caution (Modifies Resources):

The chart version, the values, and the install command are all written down, so anyone can repeat this install exactly.

The NOTES come from the chart's author. Run the port-forward line they suggest and open 127 dot 0 dot 0 dot 1 port 8080: the page shows Deployed with Helm. Press Ctrl C to stop forwarding.

## Verifying the Deployment.

Check the release from both sides: Helm's record of what it installed, and Kubernetes' view of what's running.

## Check Helm Status.

helm list shows each release's revision and status:

Safe (Read-Only):

deployed means the last operation on the release succeeded. With dash dash wait, that includes the resources becoming ready; without it, it only means Kubernetes accepted them.

## Use kubectl to Investigate.

The chart created ordinary Kubernetes objects, and kubectl shows them the same way it shows anything else. Essential kubectl Commands covers the commands in depth.

Safe (Read-Only):

The names start with the release name, my-web, which is how most charts keep two releases of the same chart from colliding. kubectl get all doesn't actually list every kind of object (ConfigMaps, Secrets and Ingresses are left out), so helm get manifest my-web, covered in Essential Helm Commands, is the complete list of what the release created.

## Updating and Rolling Back.

Every change to a release goes through the same loop: edit the values file, commit it, then upgrade.

## Upgrading.

Change replica Count to 3 in my-web-values dot yaml, commit it, then run the same command as the install, with upgrade in place of install:

Caution (Modifies Resources):

Pass the full values file every time. Helm builds each upgrade from the chart's defaults plus the values you supply on that command; what you passed last time isn't merged in. (Only an upgrade with no values at all reuses the previous ones.) An upgrade with a file containing only replica Count 3 would quietly drop your ui dot message.

## Rolling Back.

If an upgrade breaks something, Helm can return the release to any earlier revision. Start with the history to find the revision you want:

Safe (Read-Only):

Then roll back to it:

Caution (Modifies Resources):

A rollback doesn't erase revision 2. It creates revision 3, a copy of revision 1, and Kubernetes applies the difference like any other change: here it scales back to two Pods; a change to the Pods themselves, such as a new image, would roll out as a rolling update. Your values file still says replica Count 3, though: change it back and commit it before the next upgrade, or that upgrade will reapply the change you just undid.

## Cleaning Up.

helm uninstall removes a release and the resources it created, in one command.

DANGER (Destructive):

There's no undo. The release's history goes too, so helm rollback can't bring it back; reinstalling from your committed values file can. A chart can also mark individual resources to survive an uninstall (the keep resource policy), so check with kubectl get all afterwards if a chart may have done that.

## Common Pitfalls.

Four problems account for most first-week Helm surprises.

A warning: Release Already Exists.

Running helm install with a release name that's already in use in the namespace fails:

Fix: to change the existing release, use helm upgrade. To start again, helm uninstall it first.

A warning: Deployed But Pods Aren't Running.

helm list shows deployed, but the application isn't responding. Without dash dash wait, Helm reports success as soon as Kubernetes accepts the YAML, before any Pod has started.

Fix: install and upgrade with dash dash wait dash dash timeout 5m, so a failure to become ready fails the command. For a release that's already in this state, check kubectl get pods; for a Pod in Crash Loop Back Off or Error, kubectl logs pod-name usually says why.

A warning: Values Change Not Taking Effect.

You edited the values file and ran helm upgrade, but nothing changed. The usual causes:

The upgrade command didn't include dash F with your file. The key is misspelt. A chart only reads the keys its templates use, and anything else is ignored. Some charts ship a schema that rejects unknown keys: podinfo's rejects ui dot mesage, but not a misspelt top-level key such as replica Cont.

The setting is right but belongs to something that only changes on restart, such as a ConfigMap the application reads at startup.

Fix: helm get values my-web shows the values Helm actually applied. Compare it with your file.

A warning: Release Not in helm list.

helm list shows nothing, but you know the release exists. helm list only shows releases in your current namespace.

Fix: helm list dash N namespace checks another namespace; helm list dash capital eh checks every namespace your account can see.

## Quick Recap.

Deploy: Command, the expression on the page; Why It Matters, Creates a release from a pinned chart, and waits until it's ready.

Customize: Command, Edit and commit your values file; Why It Matters, Declarative, reproducible configuration.

Verify: Command, helm list, then kubectl get pods; Why It Matters, Helm's record, then what's actually running.

Update: Command, the expression on the page; Why It Matters, Applies changes; always pass the full file.

Rollback: Command, helm rollback name revision; Why It Matters, Returns to an earlier revision as a new one.

Delete: Command, helm uninstall name; Why It Matters, Removes the release, its resources and its history.
