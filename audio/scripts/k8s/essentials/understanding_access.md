---
title: "Understanding Your Access"
---

Substrate. Kubernetes, Security Essentials. Understanding Your Access.

[pause 1]

On a shared cluster, sooner or later a command comes back like this:

The page shows it.

Nothing is broken. The cluster checked whether Dana may do this, found no rule that says so, and refused. Kubernetes checks requests from people, pipelines and Pods alike, using role-based access control (RBAC). One group skips the check, and it's covered below.

Every RBAC rule answers one question: who may do what, where. The error above is that question with the answer no, and granting access is writing the same sentence with the answer yes. This article reads the sentence first, then writes one.

What You'll Learn.

By the end of this article, you'll understand:

How to read a Forbidden error, and ask for exactly what's missing. kubectl auth can-i: checking before you're refused. Service accounts: the identity your Pods use, and why it isn't yours. How to write a Role and a RoleBinding that grant only what's needed. Permissions that are bigger than they look.

## Who, What and Where.

Three pieces make up a rule, and each is its own part of the picture:

In the figure: How a Role Binding joins two things. On the left, who: a subject, which is a user, a group or a service account. On the right, what: a Role listing verbs on resources, here get, list and watch on pods. In the middle the Role Binding joins them. All of it sits inside one namespace, payments, which is where. Underneath: no binding means no access.

A Role says what: a list of verbs (get, list, create, delete) on resources (pods, services, secrets). A subject says who: a user, a group, or a service account. A RoleBinding joins the two, inside one namespace, which is where.

Two properties explain most of how RBAC behaves. It's an allow-list: anything not granted is refused. And it only adds: no rule can say except. If two bindings apply to you, you get everything in both, and the only way to take something away is to stop granting it.

Some things don't live in a namespace, such as nodes and namespaces themselves. For those, and for access that should cover every namespace, there are cluster-wide versions: ClusterRole and ClusterRoleBinding. A RoleBinding can also point at a ClusterRole. That grants its rules in the one namespace, and lets a team write a set of permissions once and reuse it.

## Reading the Refusal.

The message contains the whole sentence. Taken apart, Dana's says:

Who: in the message, User dana; meaning, The identity the cluster saw, which may not be the one you expected.

What: in the message, list, pods; meaning, The verb and the resource.

API group: in the message, the expression on the page; meaning, The core group: Pods, Services, Secrets, ConfigMaps. Deployments are in apps.

Where: in the message, payments; meaning, The namespace.

Check the first and last before asking for anything. A wrong context or a missing dash N produces the same error as missing permission, and only you can fix those. This shows who the cluster thinks you are:

The code is on the page.

If the identity and namespace are right, you have a precise request: Please grant payments-dev the list verb on pods in payments. It can be approved as written. I need more access can't.

## Checking Before You're Refused.

kubectl auth can-i asks the same question without attempting the action:

Kubectl auth can-i dash dash list dash N payments. Everything you may do in that namespace. The list starts with a few entries that every signed-in user has.

It exits with an error status when the answer is no, so a pipeline can check its own permissions and stop before it's half finished.

## Your Pods Have Their Own Identity.

You reach the cluster as a user. A Pod reaches it as a service account, and what you may do has no bearing on what your Pod may do.

Every namespace has a service account called default, and a Pod that doesn't name one gets it. Kubernetes then places a token for that identity in the container, under slash var slash run slash secrets slash kubernetes dot io slash serviceaccount. The token is short-lived and renewed automatically. Whoever gets into the container can use it.

default can do almost nothing until someone grants it something. That's the trap: binding a Role to default fixes one app and quietly gives the same access to every other Pod in the namespace that didn't name a service account. So:

The app never calls the Kubernetes API (most don't): set automount Service Account Token false in the Pod spec, and there's no token to steal. The app does call it: give it a service account of its own.

## Granting Access.

Now to write the sentence. A dashboard needs to show the Pods in payments and their logs. Who is the dashboard, what is reading Pods and logs, where is payments:

Note one. An identity for this app alone. The Pod uses it by setting service Account Name dashboard.

Note two. A Role applies only in its own namespace.

Note three. The core group, written as an empty string. For Deployments it would be apps.

Note four. Logs are a separate resource, pods slash log. Being allowed to read Pods doesn't include them.

Note five. The three verbs that make up reading. Nothing here can change anything.

Note six. This can't be edited later. To point a binding at another Role, you delete it and create a new one.

This goes in the config repository with the app's other manifests. That gives every permission in the cluster an author, a reviewer and a date.

Once it's applied, check it from the other side, including something that should be refused:

dash dash as needs permission to impersonate, which administrators have and most people don't. If you're refused here, ask whoever runs the cluster to check.

For people rather than apps, look at the built-in ClusterRoles before writing your own. view reads most things in a namespace and leaves out Secrets, edit changes them, and admin also manages access. Bind them to groups rather than to individuals, so that joining or leaving a team is a change in one place.

## Permissions That Are Bigger Than They Look.

A few grants give away much more than their names suggest. These deserve a second reviewer:

create on Pods, Deployments or Jobs: Running a Pod as any service account in the namespace, and mounting any Secret in it.

list or watch on Secrets: Reading every value: a list returns the contents, not just the names.

create on pods slash exec: A shell in any Pod there, with whatever that Pod can reach.

bind, escalate or impersonate: Giving yourself permissions you were never granted.

star in verbs or resources: Everything that exists today, and everything installed later.

cluster-admin: All of it, everywhere.

The first row is why a namespace is the real boundary. Two apps that must not read each other's credentials belong in different namespaces, however carefully the Roles inside one are written.

Danger: Never give a workload cluster-admin.

It's a common line in install instructions, because it makes every permission error disappear. It also means that a flaw in that one app hands over the whole cluster. If a tool asks for it, look for the list of what it really uses; if there isn't one, start from nothing and add what the errors name.

## The Identity RBAC Never Checks.

Everything so far has one exception. A member of the group system masters is allowed to do anything, and RBAC isn't consulted. No Role can limit it and no binding needs to exist. Many clusters hand out exactly that identity as the first admin kubeconfig, in the form of a client certificate, and Kubernetes can't revoke a certificate before it expires.

So a copy of that file is the whole cluster, for as long as the certificate lasts. kubectl auth whoami tells you whether you're using it: system masters shouldn't appear among your groups.

What to use instead:

For every day: an identity of your own, bound to read access that leaves out Secrets. For changes that need more: elevated access that you ask for, with a reason, and that ends by itself after a few hours. An expiry built into the credential is the safest kind, because the API server enforces it even when nothing else is running.

For emergencies: the system masters file, locked away and used for nothing else.

## Why This Matters for Platform Work.

Access tends to grow. Each grant is made to unblock somebody, and nobody is ever blocked by having too much, so nobody asks for it to be removed. Keeping the rules in Git gives you something to review: a list of who can do what, with the reason in the commit that added it.

When you're the one being asked, grant the verb and the resource in the request, and nothing next to them. Just give them edit saves five minutes, and becomes the reason a stolen laptop can change production.

## Quick Recap.

Here are seven questions and, for each one, the answer.

What's a rule?: Who may do what, where: a subject and a Role, joined by a RoleBinding, in a namespace.

What's the default?: Refused. RBAC only ever adds.

Why was I refused?: The error names all of it. Check identity and namespace first.

Can I do this?: the expression on the page.

Who is my Pod?: Its service account: default, unless you name another.

What does RBAC not cover?: system masters, which is allowed everything. Keep it for emergencies.

What should I grant?: The verb and resource in the request, to an identity used for nothing else.
