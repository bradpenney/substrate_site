---
title: "GitOps Environments: One Base, Dev to Production"
heading: "One App, Many Environments"
description: "Run dev, staging and production from one config repo without copies that drift: a Kustomize base with small overlays, one artifact, and promotion by version."
date: "2026-12-28 07:19"
reviewed: "2026-12-28"
level: Essentials
---

Dev, staging and production should run the same application with a few deliberate differences: more replicas here, a different URL there. In practice they drift. Someone raises a memory limit in production during an incident, nobody copies it back, and six months later a release that passed in staging fails in production for a reason no one can see.

The drift comes from keeping three copies. This article keeps one description of the application and writes down only the differences, so that the whole gap between staging and production is a file short enough to read in review. Then it promotes a release through the environments by version number, using the same artifact at every stop. It assumes the pieces from [Flux Resources Explained](/gitops/day_one/flux_resources/): an `OCIRepository` that fetches a versioned artifact and a `Kustomization` that applies it.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Lay out a config repo with one base and an overlay per environment
- Show exactly how two environments differ, before anything is deployed
- Point three clusters at the same artifact, each applying its own overlay
- Promote a release by changing one version, and roll it back the same way
:::

<figure>
<img src="/images/gitops/many_environments/one_artifact.svg" alt="A config repo holds one base and three overlays, dev, staging and prod. A release packages all of it as one signed artifact, version 1.3.0. Three clusters fetch the same artifact: dev follows any new version and applies overlays/dev, staging follows release candidates and applies overlays/staging, and production is pinned to exactly 1.3.0 and applies overlays/prod." loading="lazy">
<figcaption>One artifact goes everywhere. Each cluster chooses which overlay to apply and which version to accept.</figcaption>
</figure>

## The Layout: A Base and Its Differences

Everything the environments share goes in `base`. Each overlay holds only what's different about one of them:

```text title="my-app-config repository layout"
deploy/
├── base/
│   ├── kustomization.yaml
│   ├── deployment.yaml
│   └── service.yaml
└── overlays/
    ├── dev/
    │   └── kustomization.yaml
    ├── staging/
    │   └── kustomization.yaml
    └── prod/
        ├── kustomization.yaml
        └── resources.yaml
```

The base is ordinary Kubernetes YAML, listed in a `kustomization.yaml`. It should be valid on its own, with the smallest sensible settings:

```yaml title="deploy/base/kustomization.yaml"
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - deployment.yaml
  - service.yaml
```

```yaml title="deploy/base/deployment.yaml"
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: my-app
  template:
    metadata:
      labels:
        app.kubernetes.io/name: my-app
    spec:
      containers:
        - name: my-app
          image: registry.company.com/my-app:v4.7.1  # (1)!
          envFrom:
            - configMapRef:
                name: my-app-settings  # (2)!
          ports:
            - name: http
              containerPort: 8080
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: 256Mi
```

1. The image version lives in the base, so every environment gets it from the same line.
2. The base names a ConfigMap that it doesn't define. Each overlay supplies its own.

An overlay starts from the base and changes it:

```yaml title="deploy/overlays/prod/kustomization.yaml"
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: my-app
resources:
  - ../../base  # (1)!
configMapGenerator:
  - name: my-app-settings  # (2)!
    literals:
      - LOG_LEVEL=warn
      - API_URL=https://api.prod.company.com
replicas:
  - name: my-app
    count: 3
patches:
  - path: resources.yaml  # (3)!
```

1. Everything in the base, included by reference. There's no copy to fall behind.
2. Generates the ConfigMap with a hash of its contents in the name, and updates the Deployment to match. Changing a setting changes the name, which makes Kubernetes roll the Pods. A plain ConfigMap would change without the running Pods noticing.
3. A fragment of the Deployment, merged over the base.

```yaml title="deploy/overlays/prod/resources.yaml"
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  template:
    spec:
      containers:
        - name: my-app  # (1)!
          resources:
            requests:
              cpu: 500m
              memory: 512Mi
            limits:
              memory: 1Gi
```

1. The container's name is how Kustomize knows which container to merge into. Leave it out and the patch has nothing to match.

The dev and staging overlays are the first file again, with other values and no patch.

## See the Difference Before It Ships

The point of the layout is that a reviewer can ask what's different about production and get a complete answer. `kubectl` has Kustomize built in, so both sides can be built and compared without touching a cluster:

```bash title="Compare two environments (read-only, no cluster needed)"
diff <(kubectl kustomize deploy/overlays/staging) \
     <(kubectl kustomize deploy/overlays/prod)
```

```diff title="The whole difference between staging and production"
-  API_URL: https://api.staging.company.com
-  LOG_LEVEL: info
+  API_URL: https://api.prod.company.com
+  LOG_LEVEL: warn
-  name: my-app-settings-k4mhkcbfc5
+  name: my-app-settings-ttdh952dfh
-  replicas: 2
+  replicas: 3
-            memory: 256Mi
+            memory: 1Gi
-            cpu: 100m
-            memory: 128Mi
+            cpu: 500m
+            memory: 512Mi
```

If something in that list surprises you, it's a question for the review. If a difference you know about is missing, someone made it by hand, and Flux is about to undo it. Building every overlay in continuous integration (CI) on each pull request also catches the commonest mistake here, a change to the base that breaks an overlay nobody was looking at.

:::tip[What Belongs in an Overlay]
Size, addresses and log levels do. Behaviour mostly doesn't. Each switch that's on in production and off in staging is something staging can't test, so keep that list short and be able to give the reason for every entry.
:::

## One Artifact, Three Clusters

A release of the config repo packages the whole `deploy/` directory, base and all three overlays, as one signed artifact. Staging and production then receive the same bytes, and what passed in staging is what production gets.

Each cluster has its own `OCIRepository` and `Kustomization`, and they differ in two places. The first is **which versions it accepts**:

```yaml title="Staging: follow release candidates"
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 5m
  url: oci://registry.company.com/my-app-config
  ref:
    semver: ">=1.0.0-0"  # (1)!
```

1. The newest version, including pre-releases such as `1.3.0-rc.1`. In a semver range, the trailing `-0` is what lets pre-releases in; `>=1.0.0` alone skips them.

```yaml title="Production: one exact version"
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 5m
  url: oci://registry.company.com/my-app-config
  ref:
    tag: v1.3.0  # (1)!
```

1. Changed on purpose, by a person, in a reviewed pull request. The signature check and registry credentials from [Flux Resources Explained](/gitops/day_one/flux_resources/#ocirepository) belong here too; they're left out to keep the comparison short.

The second is **which overlay it applies**, and it's one line:

```yaml title="Production's Kustomization"
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 10m
  sourceRef:
    kind: OCIRepository
    name: my-app
  path: ./overlays/prod  # (1)!
  prune: true
  wait: true
  timeout: 5m
```

1. Staging's says `./overlays/staging`. Everything else is the same.

These two resources belong to each cluster's own configuration, outside the application's artifact. An artifact that contained its own version pin would have to be released again to be promoted.

## Promotion Is a Version Number

With that in place, a release moves through the environments without being rebuilt or edited on the way:

1. **Dev and staging pick it up.** The config repo releases `v1.3.0-rc.1`. Both clusters accept pre-releases, so both apply it within one interval.
2. **The candidate gets its final name.** It passed, so the pipeline adds the tag `v1.3.0` to the artifact that's already in the registry. Nothing is rebuilt: both tags name the same bytes, with the same signature.
3. **Production's pin moves.** A pull request changes `tag: v1.2.4` to `tag: v1.3.0`. That one line is the deployment, and its review is the approval.

```bash title="Step 2, run by CI: a second name for the same artifact"
flux tag artifact oci://registry.company.com/my-app-config:v1.3.0-rc.1 --tag v1.3.0
```

```diff title="Step 3: the production deployment"
   ref:
-    tag: v1.2.4
+    tag: v1.3.0
```

Rolling back is the same line in the other direction. `v1.2.4` is still in the registry, base and overlays together, so production returns to a combination that's known to have worked and not to half of one.

## Why This Matters for Platform Work

- **Drift becomes visible.** A difference between environments is either in an overlay, where it can be read, or made by hand, where Flux removes it.
- **"It worked in staging" means something.** The artifact is identical, so what's left to suspect is the overlay's few lines and the environment itself.
- **Audits get short answers.** What runs in production, since when, and who approved it are one file's history.

## Common Pitfalls

- **A branch per environment.** It looks natural and turns every promotion into a merge, with conflicts, and with changes that reach production without having been in staging. Use directories on one branch, and versions to promote.
- **A base that names an environment.** Once the base says `prod` anywhere, every other overlay exists to undo it. The base holds what's true everywhere.
- **Secrets in an overlay.** `secretGenerator` with real values puts credentials into Git and into the artifact. Overlays refer to Secrets by name, and External Secrets Operator supplies the values in each cluster.
- **Overlays built on overlays.** Two levels can be followed in your head. With four, nobody can say where a value came from without building it.

## Practice Exercises

::::question[Exercise 1: Where Does It Go?]{collapsed}

Decide between the base and an overlay for each: a readiness probe, the number of replicas, a new environment variable naming the staging database host, a new image version.

:::tip[Solution]{collapsed}
- **Readiness probe:** the base. If it's right, it's right everywhere.
- **Replicas:** the overlays. It's a size.
- **Staging database host:** the staging overlay. The other environments need their own value for the same variable, in theirs.
- **Image version:** the base, so that promoting the artifact promotes the image with it. An image version set per overlay would let production run a combination that staging never tested.
:::

::::

::::question[Exercise 2: The Config That Didn't Take]{collapsed}

A team replaces `configMapGenerator` with a plain `configmap.yaml`. They change `LOG_LEVEL`, release, and Flux reports success, but the Pods still log at the old level. Why?

:::tip[Solution]{collapsed}
The ConfigMap changed and the Deployment didn't, so there was nothing to roll out. Environment variables are read once, when a container starts, and the running containers started before the change.

With the generator, new contents give the ConfigMap a new name. That name is in the Deployment's Pod template, so the Deployment changes too and Kubernetes replaces the Pods.
:::

::::

::::question[Exercise 3: The Emergency Limit]{collapsed}

During an incident, a site reliability engineer (SRE) suspends the production `Kustomization` and raises the memory limit to `2Gi` with `kubectl`. The incident ends. What has to happen, and in what order?

:::tip[Solution]{collapsed}
1. Put `2Gi` in `overlays/prod/resources.yaml`, by pull request, and compare the overlays as usual.
2. Release a new version and move production's pin to it.
3. Resume the `Kustomization`. Flux applies the new version, which now agrees with what's running.

Resuming first would put `1Gi` back while the cause might still be there. And if staging should have caught this, its overlay may need the change too, which is worth asking in the same review.
:::

::::

## Quick Recap

| Piece | What it holds |
|---|---|
| **Base** | Everything that's true in every environment, including the image version |
| **Overlay** | One environment's differences, and nothing else |
| **Artifact** | The base and all the overlays, versioned and signed once |
| **`OCIRepository` `ref`** | Which versions this cluster accepts: a range, or one exact tag |
| **`Kustomization` `path`** | Which overlay this cluster applies |
| **Promotion** | Changing production's tag in a reviewed pull request |

## What's Next

**[Deploying the Edge Stack with GitOps](/gitops/essentials/deploying_the_edge_stack/)**: the same artifact and pin, used for the platform's own services.

## Further Reading

### Official Documentation

- [Kustomize: Bases and Overlays](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/#bases-and-overlays): The layout, in the Kubernetes documentation
- [Flux `OCIRepository`](https://fluxcd.io/flux/components/source/ocirepositories/): Every form `ref` can take, including semver ranges
- [Flux `Kustomization`](https://fluxcd.io/flux/components/kustomize/kustomizations/): `path`, `prune`, `wait` and the rest

### Related Articles

- [Your Flux Workflow](/gitops/day_one/your_flux_workflow/): Who publishes and who deploys
- [Reading Flux Status](/gitops/day_one/reading_flux_status/): Checking that a promotion arrived
- [ConfigMaps and Secrets](/k8s/essentials/config_and_secrets/): Why running Pods don't notice a changed ConfigMap
