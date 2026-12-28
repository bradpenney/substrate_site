---
title: "Who Did That? Reading the Audit Log"
---

Substrate. Kubernetes, Security Essentials. Who Did That? Reading the Audit Log.

[pause 1]

A ConfigMap that production depends on is gone. Nobody remembers deleting it, and kubectl get events has nothing to say. The cluster can tell you who removed it, when, and from which address, but only if it was keeping an audit log at the time.

Every change to a cluster goes through the API server, and the audit log is the API server's record of those requests. A cluster you run yourself doesn't keep one until you ask it to. This article turns it on, decides what it should record, and then uses it to answer the questions that come up after something has gone wrong. It assumes you know how access is granted.

What You'll Learn.

By the end of this article, you'll be able to:

Read an audit event: who asked, for what, and what the answer was. Write a policy that records enough to investigate, without recording your Secrets. Find who deleted an object, who read a Secret, and who was granted more access. Say what the audit log can't show you.

In the figure: A person, a program in a Pod and a controller each send requests to the API server. The API server answers each one and writes one line to the audit log for it, saying who asked, what for, from where, and whether it was allowed. The log is then shipped to storage outside the cluster.

## One Event.

The log is a file of JavaScript Object Notation (JSON), with one event on each line. This is what the API server wrote when a user named alice tried to read a Secret she has no access to, with a few fields left out:

The code is on the page.

Most investigations need four of those fields: user, verb, object Ref and response Status dot code. A refused request is recorded as well as a successful one, so the log shows what somebody tried to do.

The annotations are worth a look too. When a request is allowed, authorization dot k8s dot io slash reason names the exact binding that allowed it:

The page shows it.

## Decide What to Record.

A policy file tells the API server how much to keep about each request. There are four levels:

None: Nothing.

Metadata: Who, what, when, from where, and the answer.

Request: The same, and the object that was sent.

Request Response: The same, and the object that came back.

It's tempting to record everything at the highest level. Don't: the body of a request to create a Secret is the Secret. Here is part of an event from a policy that used Request for everything:

The code is on the page.

That's base64, which hides nothing. Everyone who can read the logs could now read the password. This policy keeps Secrets at Metadata, and saves full bodies for the changes where you'll want them:

Note one. Each request can be logged when it arrives and again when it's answered. The second has everything the first has, so skip the first.

Note two. Controllers renew their leases every few seconds, all day. These lines would bury the others.

Note three. Who touched a credential, and never what was in it. ConfigMaps are here because people put passwords in them by mistake, and serviceaccounts slash token because its response is a working token.

Note four. Changes to who may do what. Here you want the whole object, to see exactly what was granted.

Note five. Everything else. Without this last rule, a request that matches nothing above isn't logged at all.

The first rule that matches wins. Put the exceptions at the top and the general rule at the bottom. If rule 5 came first, the other four would never be used.

A warning: A new kind of object can hold credentials too.

A custom resource with a password in its spec isn't a Secret, so the third rule doesn't cover it. The last rule keeps it safe here because Metadata never records a body. If you raise that rule to Request, first list every resource in the cluster that might carry a credential.

## Turn It On.

How you do this depends on who runs the control plane.

You run it. Give the API server the policy and somewhere to write. These flags belong in the same configuration, kept in Git, that sets its other flags:

The page shows it.

The last three delete old logs, by age in days, by number of files, and by size in megabytes, so that the log can't fill the disk. The policy is read when the API server starts, so a change to it needs a restart. If the API server runs as a Pod, both paths must also be mounted into it. Do this on every control plane machine: each one logs only the requests it answered.

A cloud provider runs it. You choose from what the provider offers, and the defaults differ:

Amazon EKS sends nothing until you turn on the audit log type, which then goes to CloudWatch. Google GKE always records changes. Reads, including reads of Secrets, are in the Data Access logs, which are off until you enable them. Azure AKS needs a diagnostic setting that collects the kube-audit category.

## Get It Off the Machine.

A log that stays on the control plane can be deleted by anyone who takes over the control plane, and that's the day you'd need it. Send it somewhere else as it's written, to storage that the cluster can add to and can't erase. Whatever already collects your application logs can usually read this file too. Restrict who can read it: even without Secret values, it's a map of everything in the cluster and who uses it.

## Ask It Questions.

These use jq on the file itself. In a log system the query language changes, but the fields are the same.

Who deleted it?

Who has been reading Secrets?

Look at the last line. A web application's service account listed every Secret in the cluster, and was allowed to. list returns the values, not just the names, so treat all of them as exposed.

Who gave it that access?

Someone fixed a permission problem by making the application a cluster administrator. The role and the subject are in the log because the policy keeps full bodies for this group.

In the figure: Three audit events read backwards. The latest: the service account payments slash web listed every Secret and got 200. Its reason field names a binding called temp-fix. The earlier event: a user named admin created temp-fix, which granted cluster-admin to payments slash web.

## Worth an Alert.

Most of the log is only read after an incident. A few events are rare enough, and serious enough, to tell someone about at once:

A new ClusterRoleBinding to cluster-admin. It should come from your GitOps controller. Anyone else is a surprise. An allowed request from system anonymous, other than for health checks. Nobody logged in, and it worked. A service account listing Secrets across all namespaces, unless it's one you know does that, such as External Secrets Operator.

A run of 403s from one service account. Applications ask for the same few things every day. One that starts asking for everything may have somebody else at the keyboard. exec into a production Pod. Match on object Ref dot subresource being exec.

## What It Can't Show You.

What happened inside a container. The log shows that somebody ran kubectl exec, and the command they started it with. What they typed after that never went through the API as separate requests. For that you need a tool that watches the Node itself.

Who was behind a shared credential. If five people use one administrator kubeconfig, all five are admin. The log is only as good as the identities you hand out.

Who really asked, when a controller did the work. A person creates a Deployment, and a controller creates the Pods. The Pods' events name the controller. Follow the owner back to the Deployment, and look for who changed that. With GitOps the answer is one step further on: the log names Flux, and the commit names the person.

## Quick Recap.

Here are six questions and, for each one, where to look.

Who?: user dot username, and impersonated User if someone acted as another user.

Did what, to what?: verb and object Ref.

Was it allowed?: response Status dot code, and the authorization dot k8s dot io slash reason annotation.

What did it grant?: request Object, if the policy records bodies for that resource.

Which rule applies?: The first one that matches.

What level for Secrets?: Metadata, never higher.
