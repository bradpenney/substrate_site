---
title: "Handling Secrets Safely"
---

Substrate. Kubernetes, Security Essentials. Handling Secrets Safely.

[pause 1]

Credentials rarely leak out of Kubernetes itself. They leak from the places a value passes through on its way in or out: the image it was built into, the repository it was committed to, the log line that printed it. A Secret object protects the value while it sits in the cluster and has no say over any of those.

ConfigMaps and Secrets covers the object: how to create one, how a Pod reads it, and who in the cluster can. This article covers the rest of the credential's life, in three stages. First, the places it escapes and how to close them. Then how to limit what one escape is worth. Then what to do when it happens anyway.

What You'll Learn.

By the end of this article, you'll understand:

Three places credentials escape, and the habit that closes each. Blast radius: why one Secret per consumer turns a bad day into a small one. Tripwires that catch a mistake before anyone else does. Rotation: what to do first when a credential leaks, and why deleting the commit isn't it.

## Three Places Credentials Escape.

Each of these starts as a convenience.

Built into the image.

An ENV DB PASSWORD equals, in the Dockerfile, a key copied in with the source, a token used to download a private package during the build.

Every instruction adds a layer, and layers are permanent. Deleting the file in a later step hides it from the running container, and leaves it in the image for anyone who can pull it.

Committed to Git.

A Secret manifest checked in so that deployments are reproducible. The value is base64, which anyone can decode.

Every clone, fork and build cache now has it. Removing the file in a new commit leaves it in the history.

Printed to a log.

A debug line that dumps the environment, a crash handler that reports every variable, a script run with set dash X.

Logs are copied to places with their own readers and their own retention, usually with far looser access than the Secret had.

## Close the Image.

Nothing sensitive belongs in a Dockerfile, a build argument or the build context. The app gets its credentials when it starts, from a Secret.

A build sometimes needs a credential of its own, to fetch a private dependency. A build secret makes it available to one step and keeps it out of every layer:

The file exists only while this step runs. Pass it with docker build dash dash secret id equals npmrcsrc equals HOME slash dot npmrc dot; podman build takes the same option.

Build arguments (ARG) look like a way to do this and aren't: docker history shows their values.

## Close the Repository.

Git should hold a reference to a credential and never its value. In practice that means one of two patterns, and the first is the better default:

A secret manager is the source. The value lives in Vault or a cloud secret manager. The repository holds an External Secret object naming it, and the External Secrets Operator creates the Kubernetes Secret from it. Rotation happens in one place. The value is encrypted before it's committed. SOPS encrypts the values in a manifest, and Flux decrypts them inside the cluster. Everything stays in Git, at the cost of a decryption key to guard and a commit for every rotation.

Both are described in ConfigMaps and Secrets.

## Close the Logs.

Mount credentials as files rather than environment variables. A process hands its environment to every program it starts, and error reporters collect it by default. A file has to be opened on purpose.

Then keep them out of what the app writes. Never log the whole environment or a whole configuration object, and check what your framework prints when it crashes in debug mode.

## Limit What One Leak Is Worth.

Closing those three lowers the odds. The next step assumes that one will leak anyway, and asks how much goes with it.

In the figure: Two ways to arrange the same three credentials. On the left, one Secret called app-secrets holds the database password, the API key and the signing key, and is mounted by three workloads, web, worker and reports. If web is compromised, all three credentials leak and all three workloads need new ones. On the right, each workload mounts its own Secret holding only the credential it uses. If web is compromised, one credential leaks and one workload is affected.

Three choices set the size of that circle:

One Secret per consumer. A shared app-secrets is convenient until any workload that mounts it leaks all of it, and nobody can say which other workloads are affected. Narrow credentials. The database user in the Secret should have only the rights that workload uses. A leaked read-only login to one schema is a much smaller problem than a leaked owner's.

Few readers. Anyone who can get, list or watch Secrets can read every value in the namespace. So can anyone who can create a Pod there, by mounting the Secret. Understanding Your Access covers how to grant less.

Lifetime works the same way. A credential that expires in an hour is worth little to someone who finds it in last week's log. Where the system on the other end can issue short-lived credentials, prefer them.

## Tripwires.

People make mistakes under pressure, and these three catch the common ones early.

Scan commits. A scanner such as gitleaks recognizes the shape of keys and tokens. Run it as a pre-commit hook, where it stops the commit, and again in continuous integration, where nobody can skip it. Many Git hosts can also refuse a push that contains a recognized credential. Ignore the obvious files. Put dot env, star.pem, star.key and your local credentials files in both dot gitignore and dot dockerignore. The second is the one people forget, and it's what keeps COPY dot dot from putting them in the image.

Look without printing. kubectl describe shows a Secret's keys and sizes. kubectl get dash O yaml prints the values, to your terminal and to whoever is watching your screen.

## When One Leaks: Rotate First.

The instinct on finding a password in a commit is to delete the commit. That feels like the fix and changes nothing: the value has been cloned, cached, and possibly collected by one of the bots that watch public repositories for exactly this. A credential that has been exposed stays exposed until it stops working.

Replace it at the source. Issue a new credential in the database, cloud account or service. If the system allows two at once, create the new one, move the workloads, then revoke the old one. If you have any sign of misuse, revoke first and accept the outage. Update the Secret through whatever owns it: the secret manager, or the encrypted file in Git. A hand edit to the Secret will be overwritten.

Get the workloads onto it. Environment variables are read once, at start, so those Pods must be replaced. Mounted files update by themselves within a minute or two, if the app reads them again. Revoke the old credential, and confirm that it no longer works. Find out whether it was used. Check the service's access logs for the whole time it was exposed, not just since you noticed.

Then clean up. Remove it from the history or the logs, and close the path it took.

Step 3 is quicker if you've done it before. Rotating a credential on an ordinary Tuesday tells you which workloads were quietly depending on it, while nothing is at stake.

## Why This Matters for Platform Work.

The person who sets up a namespace decides most of this before any developer writes a line: whether there's a secret manager, whether scanning is on by default, who can read Secrets. Good defaults make the safe way the easy way.

Two cluster-wide settings are worth checking for yourself, because both fail silently:

Encryption at rest. Unless it's been configured, Secrets are stored readable in etcd and in every backup of it. Managed services differ. Look it up for your cluster. Unused tokens. Every Pod gets a credential for the Kubernetes API unless it opts out, including the many that never call it. automount Service Account Token false removes one more thing to leak.

## Quick Recap.

Here are five stages and, for each one, what to do.

Images: Nothing sensitive in the Dockerfile, arguments or context; use build secrets.

Git: A reference to a secret manager, or a SOPS-encrypted value; never plaintext or base64.

Logs: Mount files rather than environment variables; never print the environment.

Blast radius: One Secret per consumer, narrow credentials, few readers, short lifetimes.

After a leak: Replace, update, roll out, revoke, check for use; clean up last.
