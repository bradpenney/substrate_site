---
title: "Getting kubectl Access"
---

Substrate. Kubernetes, Your First Deployment. Getting kubectl Access.

[pause 1]

Connecting to a company cluster takes three things: the kubectl tool, a credential that proves who you are, and a small configuration file that ties the two to the right cluster. This article sets up all three, then checks that they work. Most of the information comes from your platform team (the people who run the cluster), so start by collecting it:

Kubernetes Onboarding Checklist.

Required:

Cluster name, Which Kubernetes cluster to connect to (for example dev-cluster). Your namespace, The partition of the cluster where you can deploy (for example dev-yourteam). Authentication method, How you prove who you are: a cloud provider's command-line tool, a browser login through your company's identity provider, or a certificate.

Connection instructions, The commands to run, or a link to internal documentation.

Depends on your company's setup:

Cluster region, For cloud providers (for example us-west-2, europe-west1). VPN requirements, Whether you must be on the company VPN (virtual private network) to reach the cluster. Registry credentials, For pulling images from private container registries. Resource limits, How much CPU and memory your namespace is allowed to use.

Support channel, Where to ask for help.

Missing something? These four questions cover it:

Which cluster should I connect to? Which namespace am I assigned? How do I authenticate to the cluster? Do I need to be on the VPN?

With modern setups, your credential is issued to you personally, usually by your company's existing login system. That matters for two reasons. The cluster's audit log (its record of who did what) names you, not a shared account. And when your company account is disabled, your cluster access goes with it. The credential still deserves care: the files kubectl stores can act as you, so treat them like a password.

What You'll Learn.

By the end of this article, you'll be able to:

Install kubectl on your operating system (macOS, Linux, or Windows). Understand which authentication method your company uses (cloud provider, OIDC, or certificates). Connect to your company's Kubernetes cluster with your own credentials. Verify your access, your namespace and what you're permitted to do.

Switch between multiple Kubernetes contexts (dev, staging, prod). Troubleshoot common connection problems.

## What You're Connecting To.

A Kubernetes cluster is a group of servers that Kubernetes runs as one system. Someone else operates it; you deploy your applications into it.

An analogy that holds up reasonably well:

The cluster is a shared server. Your namespace is your home directory. kubectl is your SSH (Secure Shell) client: the tool you connect with.

Two separate mechanisms shape what you see. Namespaces divide the cluster into named partitions, and kubectl works in one namespace at a time (your default, unless you name another with dash N). RBAC (role-based access control, the cluster's permission system) decides what you're allowed to do in each one. On a typical company cluster, a developer's permissions cover their own namespace and little else. So when kubectl get pods answers No resources found, that only means nothing is deployed in your namespace yet. Other teams' applications are running in theirs, and RBAC, not the namespace itself, is what keeps you out of them.

In the figure: On the left, you run kubectl on your laptop; your kubeconfig file says which cluster to reach and who you are. The request passes an identity check, done by cloud IAM, Microsoft Entra ID, OIDC or a certificate. On the right, your company's cluster holds four namespaces: dev-yourteam is lit and holds your Pods, while team-payments, team-search and kube-system are dimmed, reachable only where role-based access control grants access.

## Installing kubectl.

kubectl (pronounced kube-control or kube-cuttle) is the command-line tool for talking to Kubernetes. Any recent release works, because kubectl is supported within one minor version of the cluster, older or newer (version skew policy). A 1.38 kubectl talks to 1.37, 1.38 and 1.39 clusters. Pick the tab for your operating system; if you work inside WSL2 (the Windows Subsystem for Linux), use the Linux tab.

The page has versions of this for macOS, Linux, and Windows. This is the one for macOS.

Using Homebrew (the usual macOS package manager), which picks the right build for Apple Silicon or Intel and keeps kubectl updated:

Brew install kubectl.

Verify installation:

A tip: Installing without Homebrew.

Download the binary for your chip, then check it against the published checksum before running it. A checksum proves the file you received is the file the Kubernetes project published.

stable dot txt holds the current stable version number, so this always fetches the latest release.

Prints kubectl OK when the file matches. If it prints FAILED, delete the file and download again; don't run it.

Intel Mac? Replace darwin slash arm64 with darwin slash amd64 in both URLs.

## What If I Can't Install kubectl?

Company laptops are often locked down. When the steps above are blocked, one of these usually applies:

No Admin or Sudo Access.

Solution: Install to your home directory, which needs no extra rights.

Linux or Mac: Use the Don't have sudo access? section above. Windows: The PowerShell method already installs to env USERPROFILE bin without Administrator rights.

Corporate Security Blocks kubectl.

Solution: Contact your platform or IT team.

Your company may provide:

A pre-approved kubectl package. A company-managed software portal. Developer virtual machines with kubectl already installed.

Ask: Is there an approved way to install kubectl?

Using a Managed Development Environment.

Solution: kubectl might already be there.

If your company provides:

Browser-based development environments (such as GitHub Codespaces). A jump host (a server you log in to first, which can reach the cluster). Developer virtual machines.

Check first: Run kubectl version dash dash client in that environment's terminal; it may already be installed.

Can't Install Anything.

Solution: A graphical interface your company already runs.

Ask your platform team whether they provide one of these:

Headlamp, A web interface for Kubernetes, maintained by the Kubernetes project (the older Kubernetes Dashboard project has been archived). Rancher, A multi-cluster management platform with a web interface. OpenShift Console, Built into OpenShift clusters. Lens, A desktop application, which may be on your company's approved-software list.

These cover exploring and simple deploys. The rest of Day One uses kubectl, because every other tool is built on the same API it uses.

If none of these fit, your platform team has met the problem before; ask them.

## Using OpenShift? Use oc Instead.

OpenShift clusters come with their own command-line tool. If your company doesn't use OpenShift, skip to Getting Your Credentials.

OpenShift Users: Read This First.

If your company uses Red Hat OpenShift, you'll usually use the oc command in place of kubectl.

oc includes the standard kubectl commands, so every command in this series works the same way with oc in front.

What's OpenShift?

OpenShift is Red Hat's Kubernetes distribution, in the way Ubuntu is a Linux distribution. It adds its own pieces on top, such as a web console, built-in image builds and stricter security defaults, but the core is standard Kubernetes.

Do I use oc or kubectl?

Ask your platform team, or check their instructions:

If they mention OpenShift or oc login, then use oc. If they mention EKS (AWS), GKE (Google), or AKS (Azure) to use kubectl. Not sure? If your instructions included installing oc, or your login page says OpenShift, you're on OpenShift.

Installing oc:

The page has versions of this for macOS, Linux, and Windows. This is the one for macOS.

Brew install openshift-cli.

Using oc with this guide:

Throughout this series, wherever you see kubectl, you can type oc:

kubectl get pods to oc get pods. kubectl apply dash F file dot yaml, then oc apply dash F file dot yaml. kubectl describe pod my-pod, then oc describe pod my-pod.

oc also has OpenShift-specific commands (oc new-app, oc new-project) that kubectl doesn't, but Day One doesn't need them. The examples use kubectl throughout.

## Getting Your Credentials.

kubectl needs to know:

Where the cluster is: the address of its API server, the single front door that every kubectl command talks to. Who you are: your own credential, not a shared one. Which namespace to use by default.

kubectl reads all three from a kubeconfig file:

Linux or Mac: home slash.kube slash config. Windows: USERPROFILE.kube config (or env USERPROFILE.kube config in PowerShell).

You rarely write this file by hand. The setup command your platform team gives you writes it, with your personal credential (or instructions for fetching one) inside.

## Which Method Does Your Company Use?

What your platform team's instructions asked you to install tells you which method your company uses:

In the figure: A decision fan. What your platform team's setup instructions handed you decides which tab below to read: a cloud CLI to install (aws, gcloud or az) leads to the Cloud Provider tab for EKS, GKE or AKS; a login page in your browser leads to the OIDC slash SSO Login tab; certificate files ending.crt and.key lead to the Certificate-Based Auth tab; and just a kubeconfig file leads to the Shared Config File tab, marked red as an anti-pattern: ask for your own credentials.

AWS EKS.

You know it's AWS if:

Instructions mention EKS or Elastic Kubernetes Service. You were told to install AWS CLI (aws). You have AWS IAM access or AWS SSO login.

to Use the Cloud Provider (AWS EKS) tab below.

Google Cloud GKE.

You know it's GKE if:

Instructions mention GKE or Google Kubernetes Engine. You were told to install gcloud. You have a Google Cloud project assigned.

to Use the Cloud Provider (GKE) tab below.

Azure AKS.

You know it's AKS if:

Instructions mention AKS or Azure Kubernetes Service. You were told to install Azure CLI (az). You sign in with a Microsoft Entra ID account (formerly called Azure Active Directory).

to Use the Cloud Provider (AKS) tab below.

Company SSO (Okta, Entra ID, Google).

You know it's SSO (single sign-on, one company login for many systems) if:

Instructions mention logging in through a browser. You were given a URL or portal to visit. You log in with your company account and a second factor (2FA: a code or prompt on your phone).

to Use the OIDC or SSO Login tab below.

Still not sure? Ask your platform team: What authentication method does our Kubernetes cluster use?

## How Your Company Authenticates.

Company clusters authenticate in one of these ways. Read the tab that matches your instructions:

Cloud Provider (Most Common).

Why it matters: Your company's cloud identity becomes your Kubernetes identity. That's AWS IAM (Identity and Access Management) on AWS, a Google account on Google Cloud, and Microsoft Entra ID on Azure. There's no separate Kubernetes password, the credential refreshes itself, and access is managed in one place. It's the usual setup on the managed services (EKS, GKE, AKS).

If your cluster runs on AWS, Google Cloud, or Azure, the cloud's command-line tool fetches short-lived Kubernetes credentials for you.

AWS EKS:

Your platform team should tell you the cluster name and region. If they didn't, here's how to find it:

Sign in to AWS first, then write the cluster entry. Companies commonly sign people in through IAM Identity Center, which is what aws sso login talks to:

Aws sso login. Opens a browser for your company login. Your platform team's instructions may use a named profile (aws sso login dash dash profile dev).

Replace my-cluster and us-west-2 with your cluster's name and region.

What just happened?

aws eks update-kubeconfig asked the EKS API for the cluster's connection details. It added an entry for the cluster to home slash.kube slash config, alongside any you already have. The entry tells kubectl to run aws eks get-token for each command, so every request carries a fresh token proving your AWS identity.

Your AWS identity also needs to be granted access inside the cluster. That's a one-time step for your platform team (EKS calls it an access entry), and without it you'll see Unauthorized.

Google Cloud GKE:

Your platform team should tell you the cluster name and zone or region. If they didn't:

GKE needs one extra piece first: gke-gcloud-auth-plugin, the small program kubectl calls to get your Google token. Without it, every command fails with executable gke-gcloud-auth-plugin not found (Google's instructions):

One-time install. If you installed the Google Cloud CLI through apt or dnf, install the package google-cloud-cli-gke-gcloud-auth-plugin instead.

Gcloud auth login. Opens a browser for your Google login.

Replace the name and region with yours. For a zonal cluster (one that lives in a single zone), use dash dash zone us-central1-a in place of dash dash region.

What just happened?

gcloud container clusters get-credentials asked the GKE API for the cluster's connection details. It added an entry for the cluster to home slash.kube slash config. The entry tells kubectl to call gke-gcloud-auth-plugin for each command, which hands over a token for your Google identity.

Every kubectl request now carries that token, so the cluster sees you, not a shared account.

Azure AKS:

Your platform team should tell you the cluster name and resource group. If they didn't:

Microsoft recommends signing in to AKS with Microsoft Entra ID. On a cluster set up that way (your instructions will say), kubectl needs kubelogin, a helper that fetches your Entra ID token (Microsoft's instructions):

Az aks install-cli. One-time install of kubectl and kubelogin together. Skip it if both are already installed.

Az login. Opens a browser for your company login.

Replace the name and resource group with yours. Don't add dash dash admin unless your platform team tells you to: it fetches an all-powerful credential instead of your own.

Kubelogin convert-kubeconfig dash L azurecli. Tells kubectl to reuse your az login session for its tokens, so you don't sign in twice.

What just happened?

az aks get-credentials asked the AKS API for the cluster's connection details and added an entry to home slash.kube slash config. kubelogin convert-kubeconfig set that entry to call kubelogin on each command, which turns your Azure CLI session into a token for the cluster. Every kubectl request now carries your own Entra ID identity.

Why this is better.

Your identity: audit logs show what you did, not what shared-user did. Short-lived tokens: a stolen token stops working within minutes to an hour or so, depending on the provider. Revocation: when your cloud account is disabled, your kubectl access ends with it. Nothing long-lived to leak: the kubeconfig holds a command to run, not a password.

OIDC or SSO Login.

Why it matters: Single sign-on means one company login for Kubernetes, email and internal tools. Access follows group membership in your identity provider (the system that holds company accounts, such as Okta or Entra ID): IT adds or removes you from a group, and the change reaches Kubernetes the next time your token is refreshed. A browser login with a second factor is also much harder to steal than a long-lived file.

If your company uses Okta, Entra ID, or Google Workspace, you authenticate through a browser login. The standard behind it is OIDC (OpenID Connect), which lets the cluster trust tokens issued by your company's identity provider.

Common tools your company might use:

kubelogin (Entra ID).

On AKS with Microsoft Entra ID, the Cloud Provider tab's setup is the whole job: az aks install-cli installs kubelogin, and kubelogin convert-kubeconfig dash L azurecli makes kubectl reuse your az login session.

If you need kubelogin without the Azure CLI's installer:

Brew install Azure slash kubelogin slash kubelogin. Type the full Azure slash kubelogin slash kubelogin name. A plain brew install kubelogin installs a different tool with the same name, the generic OIDC plugin in the next tab.

What happens: with dash L azurecli, no browser opens when you run kubectl. Each command asks the Azure CLI for a token from the session az login created, so you sign in again only when that session ends. Other login modes (dash L devicecode, dash L interactive) do prompt in the terminal or browser; your platform team's instructions will say which mode they expect.

Teleport.

If your company uses Teleport, an access gateway that sits in front of the cluster, you log in with its client, tsh.

Install tsh from Teleport's downloads page, choosing the version your platform team names (the client should match the server's major version). Teleport recommends against the Homebrew package, which it doesn't maintain.

Your platform team will provide:

The Teleport proxy address (for example teleport dot company dot com). The name of the cluster to connect to.

Login flow:

What happens: tsh fetches a short-lived certificate, valid for as long as your company's Teleport policy allows, and updates your kubeconfig to use it. When it expires, tsh login again.

Generic OIDC (Okta, Google, and so on).

If your company uses Okta, Google Workspace, or another OIDC provider:

Your platform team should provide:

The kubectl plugin or tool to install. The issuer URL (the address of your identity provider). The client ID registered for the cluster.

The common pattern, with the kubectl oidc-login plugin:

Brew install kubelogin. This kubelogin is the generic OIDC plugin from int128/kubelogin, not Microsoft's. Without Homebrew, kubectl krew install oidc-login installs the same plugin through krew, the kubectl plugin manager.

Your platform team supplies both values. The setup command checks the login works and prints the kubeconfig entry to add.

Kubectl get pods. The first command opens a browser for the company login; later commands reuse the cached token.

Company-specific tools:

Some companies build internal tools. Your instructions might look like:

General OIDC Flow:

Run the login command, or your first kubectl command. A browser opens automatically. Log in with your company account and second factor. Browser shows Success! You can close this window. The token is cached (for the oidc-login plugin, in home slash.kube slash cache slash oidc-login).

The token is valid for a period your company sets, usually hours. When it expires, you're prompted to log in again.

What just happened?

Your identity provider (Okta, Entra ID, Google) verified who you are. It issued a time-limited token stating your identity and group memberships. The cluster is configured to trust tokens from that provider. Every kubectl command carries the token, so audit logs show your own username.

Why this is better.

Your identity: the audit trail shows your actual user account. Central access control: permissions follow group membership in one place, and changes apply when the token refreshes. Token expiry: a lost laptop's cached tokens stop working on their own. Single sign-on: the same login for Kubernetes and your other company tools.

Certificate-Based Auth.

Why it matters: A client certificate needs no external identity provider, so it works on clusters that can't reach one, including air-gapped clusters (networks with no connection to the internet). The trade-off is that you hold a private key, and the cluster can't cancel a certificate once it's issued.

Some companies, mostly with self-hosted clusters, issue each person an X.509 client certificate (the same certificate standard websites use for HTTPS).

When you'd see this:

Self-hosted Kubernetes clusters (not managed cloud services). Environments where OIDC integration isn't available. Clusters set up with kubeadm, the standard installer, before a central login was added.

How certificates work:

The cluster has a Certificate Authority (CA): a key it uses to sign certificates it will trust. Your platform team (or you, in the CSR tab) produces a certificate and private key, signed by that CA. The certificate's Common Name (CN) field holds your username, and its Organization (O) fields become your groups.

The cluster accepts any unexpired certificate signed by its CA. Certificates expire on a date your company chooses. kubeadm's default for the certificates it issues is one year.

Danger: A certificate can't be revoked.

Kubernetes does not support certificate revocation. If your private key leaks, whoever holds it can act as you until the certificate expires, and the only fast fix is for the platform team to remove the permissions granted to the certificate's username and groups. That is why the key needs the care described below, and why short certificate lifetimes matter.

Common workflows:

Automated Tool (Easiest).

If your platform team provides a script or command-line tool:

This is the easiest option: the tool handles every step.

Self-Service Portal.

Visit internal portal (for example, k8s-certs dot company dot com). Log in with company credentials. Request certificate for cluster dev or prod. Download yourname dot crt and yourname dot key. Configure kubectl:

dash dash embed certs true copies the certificate and key into the kubeconfig file instead of pointing at their paths. The kubeconfig then holds your private key, so it needs the same protection the key does.

Use the namespace your platform team assigned. Leaving it as default sends your work into the cluster's catch-all namespace.

CSR Workflow (Advanced).

With a Certificate Signing Request (CSR), you generate the private key yourself, so it never leaves your machine. That makes it the most secure of the three workflows. You send only the request, which contains your public key and your name:

Openssl genrsa dash O U T yourname dot key 2048. Creates your private key. It stays on this machine.

CN becomes your Kubernetes username and O becomes a group, so use exactly the values your platform team gives you.

Send yourname dot csr to your platform team through whatever channel they name. They sign it and return yourname dot crt. Then configure kubectl with the commands in the Self-Service Portal tab.

What just happened? (applies to all three workflows).

You now hold a certificate tied to your username, plus the private key that proves it's yours. Every kubectl command uses them to prove who you are. Kubernetes audit logs show the certificate's Common Name (your username). When the certificate expires, commands fail and you need a new one.

Certificate renewal:

Certificates expire by design. When yours expires:

You'll see an error like the expression on the page. Request a new certificate using the same process. Update your kubeconfig with the new certificate. Set a calendar reminder a week before the next expiry date. openssl x509 -enddate -noout dash I N yourname dot crt prints it.

A warning: Protect Your Private Key.

yourname dot key works like a password: never share it. Keep it out of project directories, where it can end up in a Git commit. Don't email it or paste it into chat. Restrict it to your own user: chmod 600 yourname dot key. If it leaks, tell your platform team at once. Because the certificate can't be revoked, they need to remove its permissions straight away.

Shared Config File (Anti-Pattern).

Why it's a problem: With a shared credential, everyone appears as the same user in the audit log, so nobody can tell who did what. And when one person leaves, or one laptop is compromised, the credential has to be replaced for everyone. Cloud IAM and OIDC remove both problems.

If your platform team sent you a kubeconfig file to copy, it works, but understand what you're holding:

Danger: Two more risks of a shared file.

Copies spread: the file ends up on laptops, in home directories and in Git repositories, and every copy works. It rarely expires: a static token or certificate keeps working until someone replaces it by hand.

If your company uses this method, it's worth asking your platform team whether a move to cloud IAM or OIDC is planned.

While you use it:

Treat the file like a password. Never copy it into a project directory, where it can be committed to Git by accident. Never paste it into chat or a ticket. Ask whether you can have access under your own identity instead.

## Credential Lifecycle: What Happens Over Time?

Every credential above expires eventually, on a different clock. Two layers are worth telling apart: the short token kubectl sends with each request, and the longer session (your cloud or company login) that produces new tokens. Tokens renew themselves; sessions are what send you back to a login prompt.

The page has a table here, comparing auth Method, typical Lifespan, what Happens When Expired, and how to Refresh.

What does 'refreshed automatically' mean?

For cloud provider auth, your kubeconfig doesn't hold a token at all. It holds a command, such as aws eks get-token, and kubectl runs it to get a current token (some plugins keep a short cache of their own). As long as your cloud CLI session is valid, the command succeeds and you never see the token change.

OIDC plugins cache the token on disk (oidc-login uses home slash.kube slash cache slash oidc-login) and reuse it until it expires. Certificates have nothing to renew them; the expiry date is written into the certificate itself.

## Common Scenarios.

Three questions come up in the first week with almost every method:

## Understanding Contexts.

Once you work with more than one cluster or namespace, the kubeconfig file holds several entries, and kubectl needs to know which one to use. A context is a saved combination of:

Cluster, which Kubernetes cluster to talk to. User, which credentials to use. Namespace, your default workspace in that cluster.

Think of contexts as saved profiles, like browser profiles or AWS CLI profiles. Every setup command above added one.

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

A warning: Take care with production contexts.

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

## Verifying Your Connection.

Four read-only checks confirm the setup, each building on the one before: the cluster answers, you're in the right namespace, you can read it, and you can deploy to it.

## Step 1: Check cluster connection.

kubectl cluster-info makes one authenticated request and prints the API server's address:

## Step 2: Check your namespace.

Your context's default namespace decides where every command without dash N lands:

grep namespace keeps only the lines containing namespace, so your default namespace is easy to spot.

What's dash dash minify?

The dash dash minify flag shows only your current context's configuration (cluster, user, namespace). Without it, kubectl config view dumps your entire kubeconfig with all clusters and contexts, which can be overwhelming. Use dash dash minify when troubleshooting to see just what's active right now.

If nothing prints, the context has no namespace set, and kubectl falls back to the one called default. That's rarely where your team deploys, so set the namespace your platform team assigned:

## Step 3: Try listing pods.

Listing Pods proves the cluster accepts your identity and lets you read the namespace:

No resources found is success: you reached the cluster, it accepted your identity, and you're allowed to look in this namespace. It's empty because nothing is deployed yet.

## Step 4: Check what you're allowed to do.

kubectl auth can-i asks the cluster whether your identity may perform an action, without performing it. It's read-only, and it answers the question the next article depends on:

Kubectl auth can-i create deployments. Can you deploy in your own namespace? This should say yes before you start the next article.

The same question for a system namespace. no is the expected, healthy answer.

Kubectl auth can-i dash dash list. Lists everything you may do in the current namespace. The output is long, but it's the authoritative answer to what can I do here?

If a step fails, the next section explains each error.

## Common Connection Problems.

Each error message says which layer failed: the network, your identity, or your permissions.

## Understanding Your Access.

Permissions are set per company, so kubectl auth can-i dash dash list is the authoritative answer for your cluster. The lists below are what a typical developer role looks like.

## What You Can Do.

In your own namespace, a typical developer role allows:

Creating Pods, Deployments and Services. Viewing logs. Deleting resources in the namespace. Scaling Deployments.

## What You Can't Do.

Outside it, the same role usually stops you:

Accessing other teams' namespaces. Changing cluster-wide resources. Accessing production (unless explicitly granted). Creating namespaces.

Those limits are what make a shared cluster workable: a mistake in your namespace stays in your namespace.

## The kubectl Cheat Sheet.

These are the commands Day One uses most, grouped by how much care they need. Essential kubectl Commands covers each in detail.

Safe (Read-Only), Use these freely to explore:

Caution (Modifies Resources), Double-check before running:

exec runs a command inside a live container, with the container's access to its data and secrets, so treat it as a change, not a read. Many images include sh but not bash.

DANGER (Destructive), Always verify context and namespace:

A label selector can match far more than you expect. Run the same selector with kubectl get pods dash L app equals my-app first and read the list.

## Quick Recap.

The commands from this article, in the order you'll first need them:

Install kubectl: brew install kubectl (macOS).

Verify connection: kubectl cluster-info.

List pods: kubectl get pods.

Check a permission: kubectl auth can-i create deployments.

Switch context: kubectl config use-context name.

Set namespace: kubectl config set-context dash dash current dash dash namespace ns.
