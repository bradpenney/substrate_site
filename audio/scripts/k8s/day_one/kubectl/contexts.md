---
title: "Contexts and Expiring Logins"
---

Substrate. Kubernetes, Your First Deployment. Contexts and Expiring Logins.

[pause 1]

One cluster rarely stays one cluster. Dev is joined by staging, then production, and every kubectl command goes to whichever one is current. Nothing in the command says which that is, so a delete meant for dev works just as well in production.

This article covers the two things that go wrong after the first day: pointing at the wrong cluster, and being signed out of the right one.

What You'll Learn.

By the end of this article, you'll be able to:

Switch between clusters, and check where you are first. Set up your terminal so that production is hard to mistake for dev. Tell an expired login from a missing permission. Know which credentials renew themselves, and which don't.

## Understanding Contexts.

Once you work with more than one cluster or namespace, the kubeconfig file holds several entries, and kubectl needs to know which one to use. A context is a saved combination of:

Cluster, which Kubernetes cluster to talk to. User, which credentials to use. Namespace, your default workspace in that cluster.

Think of contexts as saved profiles, like browser profiles or AWS CLI profiles. Every setup command you ran to get access added one.

In the figure: A kubeconfig file holding three contexts: company-dev, marked current, company-staging and company-prod. A kubectl delete command follows the current context to the dev cluster and its namespace; the other two are connected only by dotted lines.

## Why Multiple Contexts?

Contexts accumulate over time:

Multiple environments: dev, staging, prod clusters. Multiple teams: frontend-dev, backend-dev, data-platform. Multiple projects: project-a-dev, project-b-dev. Multiple companies: if you're a consultant working with several clients.

A developer with access to three environments and a side project might see:

The star marks your current context: the cluster, identity and namespace every kubectl command will use.

## Switching Contexts.

kubectl config get-contexts lists them, as above. use-context switches, and current-context confirms where you are:

The kubectx tool shortens this, and its companion kubens does the same for namespaces:

## Contexts versus Authentication.

A context only names a cluster and a user; the details live in their own sections of the same file:

The user entry is where the authentication method lives. For EKS it's a command for kubectl to run:

When you switch contexts, you're changing:

Which cluster API server to connect to. Which auth credentials to use (may be same user, different cluster). Which namespace is your default.

Switching contexts doesn't log you in again; each context's user entry still holds a valid way to get a token, unless it has expired.

## Context Safety.

Switching contexts is quick, which is exactly what makes it risky.

The classic accident is running a command against production while believing you're in dev. Every habit below exists to make that mistake visible before it happens.

Check before destructive commands:

Name your contexts clearly:

Good: company-dev, company-PROD. Bad: context1, k8s.

Use namespace in context name:

Good: eks-dev-team-frontend, eks-prod-team-frontend. Makes it obvious at a glance.

Show the current context in your shell prompt with kube-ps1, so it's in front of you on every command:

Keep production in a separate kubeconfig file. The KUBECONFIG environment variable tells kubectl which file to read, so a production terminal can use a different file from your everyday ones. In your everyday terminals:

And only in a terminal opened for production work:

On Windows PowerShell the same idea is the expression on the page in everyday windows and the expression on the page in the production one.

To put the production entry in its own file, run its setup command with the file named: aws eks update-kubeconfig dot dot dot dash dash kubeconfig home slash.kube slash config-prod or az aks get-credentials dot dot dot dash dash file home slash.kube slash config-prod. gcloud container clusters get-credentials writes to whichever file KUBECONFIG names, so run it in the production terminal.

## When Logins Expire.

Every credential expires eventually, each kind on its own clock. Two layers are worth telling apart: the short token kubectl sends with each request, and the longer session (your cloud or company login) that produces new tokens. Tokens renew themselves; sessions are what send you back to a login prompt.

The page has a table here, comparing auth Method, typical Lifespan, what Happens When Expired, and how to Refresh.

What does 'refreshed automatically' mean?

For cloud provider auth, your kubeconfig doesn't hold a token at all. It holds a command, such as aws eks get-token, and kubectl runs it to get a current token (some plugins keep a short cache of their own). As long as your cloud CLI session is valid, the command succeeds and you never see the token change.

OIDC plugins cache the token on disk (oidc-login uses home slash.kube slash cache slash oidc-login) and reuse it until it expires. Certificates have nothing to renew them; the expiry date is written into the certificate itself.

## Common Scenarios.

Three questions come up in the first week with almost every method:

## Quick Recap.

See every context: kubectl config get-contexts.

See the current one: kubectl config current-context.

Switch: kubectl config use-context name.

Set the namespace: kubectl config set-context dash dash current dash dash namespace ns.

Use another kubeconfig in this terminal: export KUBECONFIG equals file.
