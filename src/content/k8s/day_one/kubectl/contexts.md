---
title: "kubectl Contexts: Switch Clusters Without Accidents"
heading: "Contexts and Expiring Logins"
description: "Move between dev, staging and production with kubectl contexts, avoid running a command on the wrong cluster, and know why a login stopped working."
date: "2026-02-08 15:51"
level: Day One
split_from: "k8s/day_one/kubectl/access"
---

:::tip[Part of Day One: Getting Started]
This article picks up where [Getting kubectl Access](/k8s/day_one/kubectl/access/) left off. You need `kubectl` installed and connected to at least one cluster.
:::

One cluster rarely stays one cluster. Dev is joined by staging, then production, and every `kubectl` command goes to whichever one is current. Nothing in the command says which that is, so a delete meant for dev works just as well in production.

This article covers the two things that go wrong after the first day: pointing at the wrong cluster, and being signed out of the right one.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Switch between clusters, and check where you are first
- Set up your terminal so that production is hard to mistake for dev
- Tell an expired login from a missing permission
- Know which credentials renew themselves, and which don't
:::

## Understanding Contexts

Once you work with more than one cluster or namespace, the kubeconfig file holds several entries, and `kubectl` needs to know which one to use. A **context** is a saved combination of:

- **Cluster** - which Kubernetes cluster to talk to
- **User** - which credentials to use
- **Namespace** - your default workspace in that cluster

Think of contexts as saved profiles, like browser profiles or AWS CLI profiles. Every setup command you ran to [get access](/k8s/day_one/kubectl/access/) added one.

<figure>
<img src="/images/k8s/contexts/three_parts.svg" alt="A kubeconfig file holding three contexts: company-dev, marked current, company-staging and company-prod. A kubectl delete command follows the current context to the dev cluster and its namespace; the other two are connected only by dotted lines." loading="lazy">
<figcaption>Nothing in the command names a cluster. The current context decides.</figcaption>
</figure>

### Why Multiple Contexts?

Contexts accumulate over time:

- **Multiple environments:** dev, staging, prod clusters
- **Multiple teams:** frontend-dev, backend-dev, data-platform
- **Multiple projects:** project-a-dev, project-b-dev
- **Multiple companies:** if you're a consultant working with several clients

A developer with access to three environments and a side project might see:

```bash title="Example: Multiple contexts for different environments"
kubectl config get-contexts
# CURRENT   NAME                    CLUSTER         AUTHINFO       NAMESPACE
# *         company-dev             eks-us-west-2   aws-iam        my-team-dev
#           company-staging         eks-us-west-2   aws-iam        my-team-staging
#           company-prod            eks-us-east-1   aws-iam        my-team-prod
#           side-project            gke-cluster     gcp-iam        default
```

The `*` marks your **current context**: the cluster, identity and namespace every `kubectl` command will use.

### Switching Contexts

`kubectl config get-contexts` lists them, as above. `use-context` switches, and `current-context` confirms where you are:

```bash title="Switch to a different context"
kubectl config use-context company-staging
# Switched to context "company-staging"

# Verify you're in the right place
kubectl config current-context
# company-staging
```

The `kubectx` tool shortens this, and its companion `kubens` does the same for namespaces:

```bash title="Install and use kubectx for easier context switching"
# Install kubectx (macOS; other systems: https://github.com/ahmetb/kubectx)
brew install kubectx

# List contexts
kubectx

# Switch with shorter command
kubectx company-staging

# Switch back to previous context
kubectx -
```

### Contexts vs Authentication

A context only *names* a cluster and a user; the details live in their own sections of the same file:

```yaml title="Context configuration in kubeconfig"
contexts:
- name: company-dev
  context:
    cluster: eks-us-west-2    # What cluster
    user: aws-iam              # Which auth method/user
    namespace: my-team-dev     # Default namespace
```

The user entry is where the authentication method lives. For EKS it's a command for `kubectl` to run:

```yaml title="User authentication configuration in kubeconfig"
users:
- name: aws-iam
  user:
    exec:                      # Cloud provider auth: run a command for a token
      apiVersion: client.authentication.k8s.io/v1beta1
      command: aws
      args:
        - eks
        - get-token
        - --cluster-name
        - my-cluster
```

**When you switch contexts**, you're changing:

1. Which cluster API server to connect to
2. Which auth credentials to use (may be same user, different cluster)
3. Which namespace is your default

Switching contexts doesn't log you in again; each context's user entry still holds a valid way to get a token, unless it has expired.

### Context Safety

Switching contexts is quick, and that makes it easy to run a command on the wrong cluster.

The classic accident is running a command against production while believing you're in dev. Every habit below exists to make that mistake visible before it happens.

1. **Check before destructive commands:**

   ```bash title="Always verify your context before deleting"
   kubectl config current-context   # check first
   kubectl delete deployment my-app # then run the command
   ```

2. **Name your contexts clearly:**
   - Good: `company-dev`, `company-PROD`
   - Bad: `context1`, `k8s`

3. **Use namespace in context name:**
   - Good: `eks-dev-team-frontend`, `eks-prod-team-frontend`
   - Makes it obvious at a glance

4. **Show the current context in your shell prompt** with [`kube-ps1`](https://github.com/jonmosco/kube-ps1), so it's in front of you on every command:

   ```bash title="Show Kubernetes context in shell prompt (Homebrew install)"
   brew install kube-ps1
   # Then add these two lines to ~/.zshrc or ~/.bashrc:
   source "$(brew --prefix)/opt/kube-ps1/share/kube-ps1.sh"
   PS1='$(kube_ps1)'$PS1
   ```

5. **Keep production in a separate kubeconfig file.** The `KUBECONFIG` environment variable tells `kubectl` which file to read, so a production terminal can use a different file from your everyday ones. In your everyday terminals:

   ```bash title="Everyday terminals (Linux/Mac)"
   export KUBECONFIG=~/.kube/config-dev    # dev and staging only
   ```

   And only in a terminal opened for production work:

   ```bash title="Production terminal only (Linux/Mac)"
   export KUBECONFIG=~/.kube/config-prod
   ```

   On Windows PowerShell the same idea is `$env:KUBECONFIG="$env:USERPROFILE\.kube\config-dev"` in everyday windows and `$env:KUBECONFIG="$env:USERPROFILE\.kube\config-prod"` in the production one.

   To put the production entry in its own file, run its setup command with the file named: `aws eks update-kubeconfig ... --kubeconfig ~/.kube/config-prod` or `az aks get-credentials ... --file ~/.kube/config-prod`. `gcloud container clusters get-credentials` writes to whichever file `KUBECONFIG` names, so run it in the production terminal.

## When Logins Expire

Every credential expires eventually, each kind on its own clock. Two layers are worth telling apart: the short **token** `kubectl` sends with each request, and the longer **session** (your cloud or company login) that produces new tokens. Tokens renew themselves; sessions are what send you back to a login prompt.

| Auth Method | Typical Lifespan | What Happens When Expired | How to Refresh |
|-------------|------------------|---------------------------|----------------|
| **AWS EKS** | 15 minutes (refreshed automatically) | Invisible: `kubectl` runs `aws eks get-token` for a fresh token | If commands fail, sign in to AWS again: `aws sso login` |
| **Google GKE** | About 1 hour (refreshed automatically) | Invisible: `kubectl` calls `gke-gcloud-auth-plugin` for a fresh token | If commands fail, sign in again: `gcloud auth login` |
| **Azure AKS** | About 1 hour (refreshed automatically) | Invisible: `kubectl` calls `kubelogin` for a fresh token | If commands fail, sign in again: `az login` |
| **OIDC/SSO** | Hours (set by company policy) | Commands fail with `Unauthorized`, or a browser opens | Re-run the login command (for example `tsh kube login`, or the browser login) |
| **Certificates** | Fixed expiry date, often months (no automatic refresh) | Commands fail with `Unauthorized` | Request a new certificate from the platform team or portal |
| **Shared config** | Often never expires | Keeps working until someone replaces it | Platform team distributes a new file |

:::info[What does 'refreshed automatically' mean?]{collapsed}

For cloud provider auth, your kubeconfig doesn't hold a token at all. It holds a command, such as `aws eks get-token`, and `kubectl` runs it to get a current token (some plugins keep a short cache of their own). As long as your cloud CLI session is valid, the command succeeds and you never see the token change.

OIDC plugins cache the token on disk (`oidc-login` uses `~/.kube/cache/oidc-login/`) and reuse it until it expires. Certificates have nothing to renew them; the expiry date is written into the certificate itself.
:::

### Common Scenarios

Three questions come up in the first week with almost every method:

:::question[I closed my laptop for the weekend - will `kubectl` still work?]{collapsed}

**Cloud provider auth (AWS, Google Cloud, Azure):** Only if your cloud session survived. Session length is a company setting: AWS IAM Identity Center sessions, for example, [default to eight hours](https://docs.aws.amazon.com/singlesignon/latest/userguide/user-interactive-sessions.html). After a weekend, expect to run `aws sso login` (or `gcloud auth login`, or `az login`) once.

**OIDC/SSO:** Probably not; tokens usually last hours. Log in again when prompted.

**Certificates:** Yes, until the certificate's expiry date.
:::

:::question[I got an 'Unauthorized' error]{collapsed}

**First, check which auth method you're using:**
```bash title="Check your authentication method"
kubectl config view --minify | grep -E 'user:|exec:|client-certificate'
```

**If you see `exec:` (cloud provider or OIDC plugin):**

- Check your cloud CLI login: `aws sts get-caller-identity`, `gcloud auth list`, or `az account show`
- Sign in again if needed: `aws sso login`, `gcloud auth login`, `az login`, or your company's OIDC login command

**If you see `client-certificate`:**

- Check the expiry date with `openssl x509 -enddate -noout -in yourname.crt`; if it has passed, request a new certificate

If none of these explains it, your identity may not have been granted access to the cluster yet. That's a question for your platform team.
:::

:::question[Do I need to re-run the setup command every day?]{collapsed}

**No.** Setup commands like `aws eks update-kubeconfig` are **one-time**: they write the kubeconfig entry. After that:

- **Cloud provider:** keep your cloud CLI signed in
- **OIDC:** log in again when tokens expire
- **Certificates:** renew when the certificate expires

Re-run the setup command only when the cluster's details change or you set up a new machine.
:::

## Practice Exercises

::::question[Exercise 1: Where am I?]{collapsed}
Without changing anything, find out which cluster and namespace your next `kubectl` command would go to, and list the other contexts you could switch to.

:::tip[Solution]{collapsed}
```bash title="Check before you act (read-only)"
kubectl config current-context
kubectl config view --minify | grep namespace
kubectl config get-contexts
```

If the second command prints nothing, no namespace is set and commands go to `default`.
:::

::::

::::question[Exercise 2: Two different refusals]{collapsed}
On Monday morning, `kubectl get pods` says `You must be logged in to the server (Unauthorized)`. After you fix that, the same command says `Forbidden`. What does each one tell you?

:::tip[Solution]{collapsed}
`Unauthorized` means the cluster doesn't know who you are. After a weekend, that's usually an expired session: sign in again.

`Forbidden` means it now knows who you are, and your role doesn't allow this here. Check that you're in the right context and namespace before asking for more access.
:::

::::

## Quick Recap

| Task | Command |
|------|---------|
| **See every context** | `kubectl config get-contexts` |
| **See the current one** | `kubectl config current-context` |
| **Switch** | `kubectl config use-context <name>` |
| **Set the namespace** | `kubectl config set-context --current --namespace=<ns>` |
| **Use another kubeconfig in this terminal** | `export KUBECONFIG=<file>` |

## What's Next?

You can reach each cluster, and see which one you're on before you act.

**Next:** [How a Kubernetes Cluster Is Built](/k8s/essentials/architecture/): what is on the other end of each of those addresses.

## Further Reading

### Official Documentation

- [Organizing Cluster Access Using kubeconfig Files](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) - The file's format, and how several are merged
- [Configure Access to Multiple Clusters](https://kubernetes.io/docs/tasks/access-application-cluster/configure-access-multiple-clusters/) - A walkthrough with three contexts

### Deep Dives

- [kubectx and kubens](https://github.com/ahmetb/kubectx) - Faster switching between contexts and namespaces
- [kube-ps1](https://github.com/jonmosco/kube-ps1) - The current context in your prompt

### Related Articles

- [Namespaces](/k8s/essentials/namespaces/) - What the namespace in a context separates
- [Understanding Your Access](/k8s/essentials/understanding_access/) - What decides whether you're allowed
