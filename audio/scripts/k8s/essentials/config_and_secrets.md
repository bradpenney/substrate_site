---
title: "ConfigMaps and Secrets: Configuration as a First-Class Object"
---

Substrate. Kubernetes, Core Objects. ConfigMaps and Secrets: Configuration as a First-Class Object.

[pause 1]

A container image should be environment-agnostic. The same myapp v1 dot 4 dot 2 artifact that runs in dev should run in staging and production unchanged: same bytes, same SHA. The only thing that differs is configuration: the database URL, the log level, the feature flags, the API credentials.

Configuration baked into the image breaks that. Promoting to production then means rebuilding, every environment runs a different artifact, and any credential in the image sits in a layer that anyone allowed to pull the image can extract.

ConfigMaps and Secrets keep configuration out of the image. They're objects in the cluster whose contents are injected into a container when it starts: ConfigMaps for non-sensitive settings, Secrets for credentials. This article covers how each is created and consumed, how changes reach running Pods, and what a Secret does and doesn't protect.

What You'll Learn.

By the end of this article, you'll understand:

Why configuration is externalized from the image, and what that buys you operationally. ConfigMaps: defining them declaratively, in Git. Two ways to consume config, environment variables or mounted files, and what each costs. Secrets: what they are, and why base64 isn't encryption.

Update propagation: why an env-var change needs a restart and a mounted file usually doesn't. The security model: who can read a Secret, encryption at rest, and keeping credentials in a secret manager instead of Git.

In the figure: A Config Map, for non-sensitive settings, and a Secret, for sensitive values, can each reach your container two ways. As environment variables, such as LOG LEVEL and DB PASSWORD, which are read once at process start, so a change needs a Pod restart. Or as mounted files, such as slash etc slash config slash app dot yaml and slash etc slash secrets slash db, which the kubelet updates in place, eventually, so an app that re-reads its config picks up changes with no restart.

## Why Externalize Configuration?

The principle predates Kubernetes: it's factor III of the Twelve-Factor App, keep configuration in the environment rather than the code. Kubernetes provides objects to hold it.

This is what you get:

One artifact, every environment: The image you tested is the image you promote; the differences live in ConfigMaps and Secrets.

Config changes without a rebuild: Changing a setting means changing an object and rolling the workload, not building a new image.

Separation of duties: Configuration, credentials and application code can be owned by different people. On a GitOps-managed cluster, settings live in the config repository and credentials in a secret manager.

Auditability: Configuration is a versioned object, not a value buried in an image layer.

ConfigMaps and Secrets are nearly identical mechanically. The split exists so that sensitive values can be handled differently: readable by fewer people, encrypted where the cluster stores them, kept out of Git. That only works if the data goes in the right one; a password in a ConfigMap gets none of it.

## ConfigMaps: Non-Sensitive Configuration.

A ConfigMap is a set of string keys and values that lives in a namespace, up to 1 megabytes in total. It takes the place of the dot env file or config dot yaml that would otherwise be baked into the image.

## Define It Declaratively (the default).

Non-sensitive configuration belongs in version control next to the other manifests, so a ConfigMap is written as YAML:

Note one. Every value is a string. true is quoted because YAML would otherwise read it as a boolean, which the API rejects in data.

Note two. Feature flags are a typical use: change behavior without a rebuild.

Note three. A value can be a whole file. The pipe block scalar keeps the newlines, so app dot properties mounts as a real multi-line file.

Unlike Deployments or Services, a ConfigMap has no spec: data sits directly on the object. That's visible in the real struct: Config Map, core or v1/types.go in the Kubernetes API source.

kubectl create configmap app-config dash dash from literal LOG LEVEL equals info builds the same kind of object from the command line. It leaves nothing in Git for anyone to review or reapply, so it's for scratch experiments only.

## Consuming Config in a Pod.

A ConfigMap's data reaches a container in one of two ways, and the choice decides what happens when the data changes (covered below).

There are two to cover here: As environment variables and As mounted files.

First: As environment variables.

Note one. Map one key to one environment variable, which can have a different name from the key.

Note two. Turn every key into an environment variable at once. Convenient, but it includes keys like app dot properties, which becomes an awkward multi-line variable.

Tradeoff: the simplest option for apps that already read their settings from the environment. But environment variables are set once, when the container starts: a ConfigMap change does nothing until the Pod is replaced.

Second: As mounted files.

Note one. Each key becomes a file: slash etc slash config slash LOG LEVEL, slash etc slash config slash app dot properties, and so on.

Note two. The whole ConfigMap appears as a read-only directory.

Tradeoff: the kubelet updates the files in place when the ConfigMap changes, after a delay. An app that re-reads its configuration file, or watches it, picks up new values without a restart. One exception: a file mounted with sub Path, to place a single key inside an existing directory, is never updated.

## Secrets: Same Mechanics, Different Trust.

A Secret looks almost exactly like a ConfigMap and is consumed the same two ways. The difference is in how the cluster can treat it: access to Secrets can be granted separately from access to everything else, the API server can encrypt them where they're stored, and the kubelet keeps mounted Secrets in memory rather than writing them to the node's disk. Passwords, tokens and TLS keys belong in Secrets.

Those protections are only as good as the access rules around them. Anyone who can get a Secret can read it, and so can anyone who can list or watch Secrets, since a list returns full contents. Less obviously, anyone who can create a Pod in a namespace can read every Secret there: they mount it in a Pod and print it. On a shared cluster, the people allowed to deploy into a namespace are the people who can read its Secrets.

Danger: base64 is encoding, not encryption.

A Secret's values are base64-encoded, so they survive being stored as text. Encoding hides nothing: base64 dash D turns them back into plaintext. Anyone who can read the Secret through the API can read its contents, and so can anyone with access to the cluster's datastore, etcd, or its backups, unless encryption at rest is turned on. On a cluster you run yourself, it's off until an administrator configures it; managed services differ, so check your provider's documentation rather than assume. The protection is in the access rules and that encryption, never in the encoding.

## Creating Secrets.

Everything else in a GitOps repository is committed as a manifest; a Secret's values can't be. Plaintext or base64 Secret values must never reach Git: a committed Secret is a leaked credential for everyone who can clone the repository, and it stays in the history after it's deleted. The production patterns keep the declarative workflow and move the values somewhere else.

There are three to cover here.

First: Production: External Secrets.

In production, nobody writes Secret YAML by hand. A controller such as the External Secrets Operator reads values from a secret manager (HashiCorp Vault, AWS Secrets Manager, Google Secret Manager, Azure Key Vault) and creates the Kubernetes Secret from them. Git holds only an External Secret object, which names where the value is, not the value. The secret manager stays the source of truth: it can rotate the value, and it records who read it.

The other common pattern encrypts the values before they're committed: SOPS (Secrets OPerationS) encrypts the values in the manifest, Flux holds the key that decrypts them, and it decrypts them as it applies the manifest. Either way, Git holds nothing an attacker could use.

Next: Scratch work: imperative.

For experiments on a scratch cluster only: nothing is committed, so nothing can be reviewed or recreated. Reading the values from files keeps them out of your shell history, which dash dash from literal password equals, would not; delete the files afterwards.

Last: The object itself.

This is what the object looks like, whichever tool creates it:

Note one. Opaque is the generic type, for any keys and values. Specialized types are listed below.

Note two. string Data takes plaintext, and the API server base64-encodes it into data when it stores the object. It saves hand-encoding, but the file still holds the credential in plain text.

Like a ConfigMap, a Secret has no spec: type, data and string Data sit directly on the object, as the real struct shows: Secret, core or v1/types.go in the Kubernetes API source. The comment above it states the size limit: the values must total less than Max Secret Size, which is 1 megabytes.

## Consuming Secrets, prefer files over env vars.

Secrets reach a container the same two ways as ConfigMaps, but here the choice decides where a credential can leak to. A file is the safer one:

Note one. Mounted Secret files are owned by root. fs Group makes them group-owned by group 10001 as well, which is how a container running as a non-root user gets to read them.

Note two. The container can't modify the mounted files.

Note three. Read-only for the owner (root) and the group (10001), nothing for anyone else. With 0400 and no fs Group, a non-root container couldn't read its own credentials.

A warning: Why mounted files beat env vars for secrets.

Environment variables leak. kubectl exec pod dash dash env prints them all, every child process inherits them, and crash reporters and debugging tools often capture the whole environment into logs. A mounted file is read only by the code that opens it, and its permissions can be restricted. Mount Secrets as files, and use environment variables only for apps that can't read a credential from a path.

## Secret Types.

Opaque covers most cases. Typed Secrets exist so that other components know which keys to expect, and the API server checks those keys are present:

Opaque: use case, Generic credentials, tokens; key fields, arbitrary keys.

kubernetes dot io slash tls: use case, TLS cert plus key (for example, for Ingress); key fields, tls dot crt, tls dot key.

kubernetes dot io slash dockerconfigjson: use case, Pull from a private registry; key fields, dot dockerconfigjson.

kubernetes dot io slash basic-auth: use case, Basic-auth credentials; key fields, username, password.

kubernetes dot io slash ssh-auth: use case, SSH private key; key fields, ssh-privatekey.

kubernetes dot io slash service-account-token: use case, Long-lived service account token (legacy); key fields, filled in by the cluster.

The last type is a leftover: Pods now receive short-lived service account tokens automatically, which expire and rotate, so a long-lived token Secret is only for tools outside the cluster that can't use anything else.

Registry credentials come up most often: a Pod whose image is in a private registry needs an image Pull Secrets entry naming a dockerconfigjson Secret, or it sits in Image Pull Back Off:

A kubernetes dot io slash dockerconfigjson Secret in the same namespace, created the same way as any other Secret: by External Secrets in production. Often it's attached to the namespace's service account instead, so every Pod gets it without listing it.

## Update Propagation: the Gotcha That Bites Everyone.

What happens when a ConfigMap or Secret changes depends entirely on how it's consumed, and mixing the two up is a common source of I changed the config and nothing happened:

Environment variable: Nothing. Variables are set when the container starts; the running Pod keeps the old value until it's replaced.

Mounted file: The kubelet updates the file, usually within a minute or two: its sync period plus a short cache delay. The app sees the new value if it re-reads the file. Files mounted with sub Path never update.

So a configuration change usually needs new Pods. The quick way to get them is a restart:

Caution (Modifies Resources):

Kubectl rollout restart deployment slash myapp.

This isn't a separate kind of operation: it edits the Deployment, setting a kubectl dot kubernetes dot io slash restarted At annotation on its Pod template. The template changed, so the Deployment rolls out new Pods using its normal rollout strategy, and the new Pods read the current ConfigMap and Secret. Whether users notice depends on that strategy and on the Pods' readiness probes (Health Checks and Probes). On a cluster that Flux manages, it's also a change that exists only in the cluster, not in Git.

A tip: Let the configuration change trigger the rollout.

The declarative fix is to make the Pod template change whenever the configuration does. Kustomize's config Map Generator and secret Generator add a hash of the contents to the object's name (app-config-7h2fk9bc6t) and update every reference to it, so a new configuration is a new name, a changed Pod template, and a normal rollout, recorded in Git. It also means the old Pods keep the old ConfigMap until they're replaced, which makes a rollback clean. Generated objects pair well with immutable true, which stops anyone editing a ConfigMap or Secret in place and saves the kubelet from watching it for changes.

## Common Pitfalls.

The three symptoms that trace straight back to something covered above:

A warning: ConfigMap or Secret not found: Pod stuck in Create Container Config Error.

The Pod references a ConfigMap or Secret that doesn't exist in its own namespace. Both are namespaced objects (see Namespaces), and a Pod can only use the ones in its namespace: a Pod in dev can't mount a Secret from staging. Check the name for typos too, and the key, if the Pod references one.

A warning: Updated the ConfigMap, app still uses the old value.

It's consumed as an environment variable, or as a file mounted with sub Path; neither updates. Let a content-hashed name trigger a rollout, or switch to a whole-directory mount if the app re-reads its file. kubectl rollout restart works as a one-off.

A warning: Treated a Secret as if it were encrypted.

It isn't. If a base64 value ended up somewhere it shouldn't (a committed manifest, a chat message, a log line), treat the credential as compromised and rotate it: issue a new one and revoke the old. Deleting the message or rewriting the Git history doesn't undo a copy someone already has.

## Quick Recap.

Here are seven concepts and, for each one, what to know.

ConfigMap: Non-sensitive string keys and values; committed to Git as YAML.

Secret: Credentials; base64-encoded, not encrypted; values never in Git.

Environment variables: Simple; set once at container start; never update; leak easily.

Mounted files: Updated in place after a minute or two (not with sub Path); permissions can be restricted; preferred for Secrets.

Rolling out a change: A content-hashed name (Kustomize generators) changes the Pod template; rollout restart is the manual way.

Who can read a Secret: Anyone with get, list or watch on Secrets, and anyone who can create Pods in the namespace.

Real protection: Access rules, encryption at rest, and a secret manager as the source of truth.
