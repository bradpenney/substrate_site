---
title: "Monolith to Microservices: The Partial-Migration Stage"
heading: "Living With a Partial Migration"
description: "Operating a monolith and its extracted services together for the long term: a service map, pinned versions, timeouts and credentials on every call, and knowing when to stop."
date: "2026-07-14 11:15"
level: Day One
---

Months into a migration, the monolith is typically still there, with a few extracted services beside it, each moved out the way [the first one was](/containers/day_one/monolith/first_slice/): a candidate that passed the [four signals](/containers/day_one/monolith/finding_the_seams/), given an interface, containerized, proven at parity and cut over. Many migrations never reach a day when the last piece leaves the monolith.

That isn't necessarily a stalled project. Full decomposition is a goal many teams stop pursuing once the mixed state works, and the [strangler fig](https://martinfowler.com/bliki/StranglerFigApplication.html) approach Martin Fowler describes is gradual by design, with old and new code running side by side throughout. What keeps the mixed state safe is operating it deliberately, as a system in its own right, rather than as an embarrassing stop on the way somewhere else.

The figure shows such an estate. The sections below give each box and arrow in it an owner and a rule:

<figure>
<img src="/images/containers/living_with_partial_migration/estate.svg" alt="The estate during a partial migration. Users reach the core monolith, pinned at 2.4. It calls notifications, pinned 1.3, and exports, pinned 2.1, synchronously, each call with a timeout and a fallback; it sends events to reporting, pinned 0.9. A service map, kept current, describes every box and arrow." loading="lazy">
<figcaption>Pinned versions on every box, a stated contract on every arrow.</figcaption>
</figure>

## What the Mixed State Actually Needs

### Know Where Everything Lives

A long-running migration often reaches a point where nobody is sure whether a given feature still lives in the monolith or in an extracted service. A short map kept current (a wiki page or spreadsheet listing each service, what it owns, and who owns it) prevents that. Without it, debugging starts in the wrong codebase.

### Keep the Versioning Discipline Consistent

Knowing where a feature lives is half the picture; knowing which version is running is the other half. The rules from [Sharing It With Your Team](/containers/day_one/app/sharing_with_your_team/) (a new tag for every build, and digests for exact references) apply to every extracted service, with more at stake, because several independently versioned pieces now have to work together. A monolith on `2.4` calling a notifications service on `:latest` has a version nobody can name in the middle of its call path.

### Treat New Network Calls as New Failure Modes

Pinned versions say what's running, not what happens when one service can't reach another. Every synchronous call from the monolith to an extracted slice (the simpler option from [Containerizing the First Slice](/containers/day_one/monolith/first_slice/#give-the-slice-an-interface)) is a dependency that didn't exist before. Inside one process, a function call either works or raises an error at once. Over a network it can also hang, time out, or partly succeed. So every synchronous call out of the monolith needs a timeout and a decided behavior for "the service didn't answer", such as queueing the work to retry. Further patterns build on that: retrying with increasing delays between attempts (backoff), and circuit breakers, which stop calling a failing service for a while so it can recover. The minimum is that an unavailable slice never hangs the monolith.

Each arrow also carries a credential, the token or certificate the slice uses to check its caller. Those expire or need replacing if they leak, so the service map should record which credential each connection uses and who rotates it.

### Revisit the Seams You've Already Cut

A timeout handles a slice that's briefly unreachable. A slice that's permanently tangled up with another is a different problem, caught only by going back to the signals that justified the split. The four signals from [Finding the Seams](/containers/day_one/monolith/finding_the_seams/) aren't a one-time judgment. A service extracted before its real usage was clear sometimes proves too fine-grained, coupled so tightly to another that the two always change together: the change-ownership signal failing after the fact. Merging two over-split services back together is a legitimate result of revisiting the signals.

### Decide When to Stop

Revisiting old seams and declining new ones are the same discipline. Not every remaining piece of the monolith benefits from becoming a service. A core that's tightly coupled inside, scales evenly, and belongs to one team with no need to deploy its parts separately can be a sound permanent shape: a smaller monolith. The four signals that justified the first slice are the test for every later one, and "we've extracted services before" isn't a reason on its own.

## Watch Out For

Three pressures wear the mixed state down over time:

- **A deadline to "just finish it".** A rushed extraction that skips the [parity check](/containers/day_one/monolith/first_slice/#prove-parity-before-you-cut-over) brings back the risk the one-slice-at-a-time approach exists to avoid.
- **A stale service map.** A map accurate at three services and never updated at eight misleads, which is worse than having no map and knowing it.
- **Extracting because extraction is what the team now does.** Re-run the four signals every time. A piece that fails them doesn't become a good candidate because the team has become good at the mechanics.

## Practice Exercises

::::question[Exercise 1: Diagnose the Silent Failure]{collapsed}
The monolith calls the notifications service synchronously to trigger shipping emails. One day, the notifications service is slow (not down, just slow, taking 45 seconds to respond instead of 200ms). Customers report checkout hanging. What's missing from the integration?

:::tip[Solution]{collapsed}
A timeout. Without one, the monolith's call waits as long as the service takes, or until some much longer default, and because the call sits in the checkout flow, checkout waits too. The fix is a short, explicit timeout plus a decided fallback: record the email to send later and let checkout finish, so a slow downstream service doesn't become the monolith's outage.
:::

::::

::::question[Exercise 2: Decide Whether to Merge Back]{collapsed}
Two services, extracted eight months apart, have ended up being modified in the same pull request almost every time either changes, and one frequently calls the other synchronously to get data it needs to do its own job. Using the four signals from Finding the Seams, what does this suggest?

:::tip[Solution]{collapsed}
The change-ownership signal now fails in practice, however it looked at extraction: the two change together, which is the pattern that signal exists to catch. One also needs synchronous access to the other's data, a data-ownership warning sign. Together they make the pair a candidate for merging back into one service. Reversing an earlier extraction is a correction, made with the same signals that justified it.
:::

::::

## Quick Recap

| Practice | Why It Matters |
|---|---|
| Keep a current service ownership map | Prevents debugging in the wrong codebase |
| Pin versions on every extracted service | Same discipline as [sharing a single app](/containers/day_one/app/sharing_with_your_team/), now multiplied |
| Timeout every synchronous call out of the monolith | A slow dependency shouldn't become the monolith's outage |
| Record and rotate the credential on every connection | Each service checks its caller, and credentials age |
| Re-run the four signals before extracting the next piece | "We've done this before" isn't a justification on its own |
| Allow merging services back together | Revisiting a signal that now fails is a correction, not a failure |

## What's Next

Running many containers across several machines is what Kubernetes does, and [What Is Kubernetes?](/k8s/day_one/what_is_kubernetes/) on Exploring Kubernetes starts there.

## Further Reading

### Related Articles

- [Containerizing the First Slice](/containers/day_one/monolith/first_slice/) — the extraction process this article assumes is ongoing
- [Finding the Seams](/containers/day_one/monolith/finding_the_seams/) — the same four signals, revisited here for services already extracted
- [Martin Fowler: Circuit Breaker](https://martinfowler.com/bliki/CircuitBreaker.html) — the pattern for not calling a failing service
- [Day One Overview](/containers/basics/) — see both Day One pathways
