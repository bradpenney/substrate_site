---
title: "Handling Kubernetes Secrets Safely: Leaks and Response"
heading: "Handling Secrets Safely"
description: "Where Kubernetes credentials escape (images, Git, logs), how to limit what one leak exposes, and what to do in the first hour after it happens."
date: "2026-12-26 21:37"
reviewed: "2026-12-26"
level: Essentials
---

Credentials rarely leak out of Kubernetes itself. They leak from the places a value passes through on its way in or out: the image it was built into, the repository it was committed to, the log line that printed it. A Secret object protects the value while it sits in the cluster and has no say over any of those.

[ConfigMaps and Secrets](/k8s/essentials/config_and_secrets/) covers the object: how to create one, how a Pod reads it, and who in the cluster can. This article covers the rest of the credential's life, in three stages. First, the places it escapes and how to close them. Then how to limit what one escape is worth. Then what to do when it happens anyway.

:::info[What You'll Learn]
By the end of this article, you'll understand:

- **Three places credentials escape**, and the habit that closes each
- **Blast radius**: why one Secret per consumer turns a bad day into a small one
- **Tripwires** that catch a mistake before anyone else does
- **Rotation**: what to do first when a credential leaks, and why deleting the commit isn't it
:::

## Three Places Credentials Escape

Each of these starts as a convenience.

:::grid

- **Built into the image**

  An `ENV DB_PASSWORD=...` in the Dockerfile, a key copied in with the source, a token used to download a private package during the build.

  Every instruction adds a layer, and layers are permanent. Deleting the file in a later step hides it from the running container, and leaves it in the image for anyone who can pull it.

- **Committed to Git**

  A Secret manifest checked in so that deployments are reproducible. The value is base64, which anyone can decode.

  Every clone, fork and build cache now has it. Removing the file in a new commit leaves it in the history.

- **Printed to a log**

  A debug line that dumps the environment, a crash handler that reports every variable, a script run with `set -x`.

  Logs are copied to places with their own readers and their own retention, usually with far looser access than the Secret had.

:::

### Close the Image

Nothing sensitive belongs in a Dockerfile, a build argument or the build context. The app gets its credentials when it starts, from a Secret.

A build sometimes needs a credential of its own, to fetch a private dependency. A build secret makes it available to one step and keeps it out of every layer:

```dockerfile title="Dockerfile"
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc \
    npm ci  # (1)!
```

1. The file exists only while this step runs. Pass it with `docker build --secret id=npmrc,src=$HOME/.npmrc .`; `podman build` takes the same option.

Build arguments (`ARG`) look like a way to do this and aren't: `docker history` shows their values.

### Close the Repository

Git should hold a *reference* to a credential and never its value. In practice that means one of two patterns, and the first is the better default:

- **A secret manager is the source.** The value lives in Vault or a cloud secret manager. The repository holds an `ExternalSecret` object naming it, and the External Secrets Operator creates the Kubernetes Secret from it. Rotation happens in one place.
- **The value is encrypted before it's committed.** SOPS encrypts the values in a manifest, and Flux decrypts them inside the cluster. Everything stays in Git, at the cost of a decryption key to guard and a commit for every rotation.

Both are described in [ConfigMaps and Secrets](/k8s/essentials/config_and_secrets/).

### Close the Logs

Mount credentials as files rather than environment variables. A process hands its environment to every program it starts, and error reporters collect it by default. A file has to be opened on purpose.

Then keep them out of what the app writes. Never log the whole environment or a whole configuration object, and check what your framework prints when it crashes in debug mode.

## Limit What One Leak Is Worth

Closing those three lowers the odds. The next step assumes that one will leak anyway, and asks how much goes with it.

<figure>
<img src="/images/k8s/handling_secrets/blast_radius.svg" alt="Two ways to arrange the same three credentials. On the left, one Secret called app-secrets holds the database password, the API key and the signing key, and is mounted by three workloads, web, worker and reports. If web is compromised, all three credentials leak and all three workloads need new ones. On the right, each workload mounts its own Secret holding only the credential it uses. If web is compromised, one credential leaks and one workload is affected." loading="lazy">
<figcaption>The same credentials and the same break-in. The difference was decided when the Secrets were created.</figcaption>
</figure>

Three choices set the size of that circle:

- **One Secret per consumer.** A shared `app-secrets` is convenient until any workload that mounts it leaks all of it, and nobody can say which other workloads are affected.
- **Narrow credentials.** The database user in the Secret should have only the rights that workload uses. A leaked read-only login to one schema is a much smaller problem than a leaked owner's.
- **Few readers.** Anyone who can `get`, `list` or `watch` Secrets can read every value in the namespace. So can anyone who can create a Pod there, by mounting the Secret. [Understanding Your Access](/k8s/essentials/understanding_access/) covers how to grant less.

Lifetime works the same way. A credential that expires in an hour is worth little to someone who finds it in last week's log. Where the system on the other end can issue short-lived credentials, prefer them.

## Tripwires

People make mistakes under pressure, and these three catch the common ones early.

- **Scan commits.** A scanner such as `gitleaks` recognizes the shape of keys and tokens. Run it as a pre-commit hook, where it stops the commit, and again in continuous integration, where nobody can skip it. Many Git hosts can also refuse a push that contains a recognized credential.
- **Ignore the obvious files.** Put `.env`, `*.pem`, `*.key` and your local credentials files in both `.gitignore` and `.dockerignore`. The second is the one people forget, and it's what keeps `COPY . .` from putting them in the image.
- **Look without printing.** `kubectl describe` shows a Secret's keys and sizes. `kubectl get -o yaml` prints the values, to your terminal and to whoever is watching your screen.

```bash title="Keys and sizes only (read-only)"
kubectl describe secret db-credentials
# Data
# ====
# password:  16 bytes
```

## When One Leaks: Rotate First

The instinct on finding a password in a commit is to delete the commit. That feels like the fix and changes nothing: the value has been cloned, cached, and possibly collected by one of the bots that watch public repositories for exactly this. **A credential that has been exposed stays exposed until it stops working.**

1. **Replace it at the source.** Issue a new credential in the database, cloud account or service. If the system allows two at once, create the new one, move the workloads, then revoke the old one. If you have any sign of misuse, revoke first and accept the outage.
2. **Update the Secret** through whatever owns it: the secret manager, or the encrypted file in Git. A hand edit to the Secret will be overwritten.
3. **Get the workloads onto it.** Environment variables are read once, at start, so those Pods must be replaced. Mounted files update by themselves within a minute or two, if the app reads them again.
4. **Revoke the old credential,** and confirm that it no longer works.
5. **Find out whether it was used.** Check the service's access logs for the whole time it was exposed, not just since you noticed.
6. **Then clean up.** Remove it from the history or the logs, and close the path it took.

Step 3 is quicker if you've done it before. Rotating a credential on an ordinary Tuesday tells you which workloads were quietly depending on it, while nothing is at stake.

## Why This Matters for Platform Work

The person who sets up a namespace decides most of this before any developer writes a line: whether there's a secret manager, whether scanning is on by default, who can read Secrets. Good defaults make the safe way the easy way.

Two cluster-wide settings are worth checking for yourself, because both fail silently:

- **[Encryption at rest](/k8s/efficiency/secrets_at_rest/).** Unless it's been configured, Secrets are stored readable in `etcd` and in every backup of it. Managed services differ. Look it up for your cluster.
- **Unused tokens.** Every Pod gets a credential for the Kubernetes API unless it opts out, including the many that never call it. `automountServiceAccountToken: false` removes one more thing to leak.

## Practice Exercises

::::question[Exercise 1: Safe to commit?]{collapsed}
A teammate wants to commit this, so that deployments are reproducible. What do you tell them?

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-credentials
data:
  password: c3VwZXJzZWNyZXQ=
```

:::tip[Solution]{collapsed}
It isn't safe. The value is encoded, and one command reads it:

```bash
echo 'c3VwZXJzZWNyZXQ=' | base64 -d
# supersecret
```

The goal is a good one, though. They can have it by committing a reference (an `ExternalSecret` that names the value in a secret manager) or by encrypting the value with SOPS first. If the commit has already been pushed, the password has to be replaced, however quickly it was removed.
:::

::::

::::question[Exercise 2: Shrink the circle]{collapsed}
A Secret called `app-secrets` holds a database password, a payment provider's API key and a token-signing key. Five Deployments mount it. What would you change, and in what order?

:::tip[Solution]{collapsed}
1. Find out which Deployment uses which value. It's usually fewer than you'd expect.
2. Create one Secret per credential, and mount each only where it's used.
3. Give each its own narrow login: the reporting job gets a read-only database user, for example.
4. Remove `app-secrets`, and replace all three values as you go. Everything that ever mounted it could read them.

Start with the signing key. Whoever holds it can create valid tokens for any user, so it has the largest blast radius of the three.
:::

::::

::::question[Exercise 3: The build token]{collapsed}
A Dockerfile has `ARG NPM_TOKEN`, writes it to `.npmrc`, runs `npm ci`, then deletes `.npmrc`. The image has been in a registry for a month. Is the token exposed?

:::tip[Solution]{collapsed}
Yes, in two ways. `docker history --no-trunc` shows the build argument's value. And if the file was written in one `RUN` step and deleted in another, it's still in the earlier layer.

Replace the token first. Then change the build to use `RUN --mount=type=secret`, and rebuild. Old tags still hold the old layers, which is harmless once the token has been revoked.
:::

::::

## Quick Recap

| Stage | What to do |
| :--- | :--- |
| **Images** | Nothing sensitive in the Dockerfile, arguments or context; use build secrets |
| **Git** | A reference to a secret manager, or a SOPS-encrypted value; never plaintext or base64 |
| **Logs** | Mount files rather than environment variables; never print the environment |
| **Blast radius** | One Secret per consumer, narrow credentials, few readers, short lifetimes |
| **After a leak** | Replace, update, roll out, revoke, check for use; clean up last |

## What's Next?

Much of this came down to who can read a Secret. That's one case of a bigger question: how the cluster decides what anyone may do.

**Next:** [Understanding Your Access](/k8s/essentials/understanding_access/): reading a `Forbidden` error, and granting a workload exactly what it needs.

## Further Reading

### Official Documentation

- [Good Practices for Kubernetes Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) - The project's own guidance
- [Encrypting Confidential Data at Rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) - How to check it, and turn it on
- [Build Secrets](https://docs.docker.com/build/building/secrets/) - Credentials a build can use and an image won't keep

### Deep Dives

- [External Secrets Operator](https://external-secrets.io/) - Secrets created from a secret manager
- [gitleaks](https://github.com/gitleaks/gitleaks) - Scanning for commits and pipelines
- [Removing Sensitive Data from a Repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) - The clean-up step, with its limits

### Related Articles

- [ConfigMaps and Secrets](/k8s/essentials/config_and_secrets/) - The object itself, and how Pods read it
- [Securing Your Containers](/k8s/essentials/security_context/) - Limiting whoever gets as far as the mount
- [Writing Your First Dockerfile](/containers/day_one/app/first_dockerfile/) - Layers, and why they matter here
