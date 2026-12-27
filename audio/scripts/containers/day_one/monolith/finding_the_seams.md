---
title: "Finding the Seams: How to Scope a Microservice"
---

Substrate. Containers, Break Up a Monolith. Finding the Seams: How to Scope a Microservice.

[pause 1]

A monolith's codebase appears full of services: a folder called billing, a package called notifications, a module called reporting. The division looks half done already. But a folder boundary was drawn for convenience while writing code, and a service boundary has to hold up under data, deployment and failure, which most folder boundaries don't.

The four signals below are a working heuristic for telling the two apart, drawn from the design ideas in this article's Further Reading rather than a formal method. The first carries the most weight.

In the figure: Testing a candidate seam, a folder or a module. Signal 1: does it own its own data? No, it queries other modules' tables: distributed-monolith risk, so refactor to events first. Yes: does it clear at least one more signal, change ownership, failure isolation or load shape? Yes: a real seam, a candidate for the first slice. No: leave it in the monolith, for now.

## 1. Data Ownership.

Ask: if this piece became its own service, would it need to read another service's database tables directly to do its job? If so, it isn't a seam yet. It's two things sharing one database, and splitting them into separate deployables adds network calls without separating anything.

Real seam: a notifications module that owns its own delivery log and subscription preferences, and only ever receives events from the rest of the app. It never reaches back into orders or users tables directly.

Not yet a seam: a reporting module that joins orders, inventory and users in SQL queries to build a dashboard. Splitting it off means either copying that data into its own store (real work, not a Dockerfile change) or leaving it permanently dependent on direct access to three other services' data.

## 2. Change Frequency and Ownership.

Ask: does this piece change on its own schedule, by its own team, or always alongside the same other pieces, by the same people? Code that always ships together gains nothing from separate deployment, only the work of coordinating the deployments.

Real seam: the checkout flow, owned by one team, that changes weekly for pricing and promotion logic, while the user-profile module, owned by a different team, changes maybe twice a year.

Not yet a seam: two modules that are always touched in the same pull requests, by the same two developers, because they were never really separate concerns to begin with.

## 3. Failure Isolation.

Ask: if this piece crashes or hangs, does it take down something unrelated to it? Incident history usually answers this better than reasoning does.

Real seam: a nightly bulk-export job that runs in the same process as the web application, and once ran out of memory and took the whole site down with it. That incident is concrete evidence the job needs its own failure boundary.

Not yet established: two pieces that have never failed independently because nobody has tested them. The absence of an incident isn't evidence of isolation; a deliberate test, such as stopping one piece's dependency in a staging environment, is.

## 4. Load Shape.

Ask: does this piece need to scale differently from the rest of the app, with different traffic or a different resource profile (CPU-heavy or memory-heavy, bursty or steady)? If the whole monolith scales together without trouble today, there's no scaling argument for splitting it yet.

Real seam: image or video processing that spikes hard and briefly, sitting inside an otherwise steady, low-CPU web application. Scaling the whole monolith to handle those spikes wastes resources on the parts that never needed it.

A tip: It's About Coherence, Not a Magic Number.

No core count or memory size marks a service as properly sized. A well-scoped service can be resource-hungry (a video transcoder using 32 cores is still one coherent thing), and a monolith can be light and still a monolith (a modest app on 2 cores can still be one process doing five unrelated jobs). What matters is whether the resource profile is coherent, one workload's shape, or a mismatched bundle: a batch job's memory spikes inside an API's steady request load, sharing one container because nobody separated them. Coherent and heavy is fine; mismatched and light is still a signal.

## The Trap: Cutting Along Code Convenience.

The boundary that's easiest to see in the code (a folder, a package, a class hierarchy) often isn't a real one. Split along a boundary that fails the signals above and the result is a distributed monolith: services deployed and scaled separately on paper that still share a database, still change together and still fail together, and now also call each other over the network. That's worse than the original monolith: the coupling remains, with network latency, network failures and more to operate added on top.

A warning: Check Data Ownership First.

The distributed monolith is a well-described failure pattern (Sam Newman's book in Further Reading discusses it), and the usual cause is splitting along a visible code boundary without checking data ownership. If a proposed split fails the first signal, the other three rarely rescue it.

## Scoring a Candidate Seam.

Before committing to split a piece off, check it against all four signals:

Data Ownership.

Can it own its data and only communicate through events or an API, never a direct query into someone else's tables?

Change Ownership.

Does it change on a different cadence, by a different team, than the rest of the monolith?

Failure Isolation.

Has it already caused (or could it plausibly cause) a failure that has nothing to do with its own function?

Load Shape.

Does it have a genuinely different resource or traffic profile than the rest of the app?

A piece that passes data ownership and at least one other signal is a strong candidate; one whose only qualification is its own folder is not. Containerizing the First Slice starts from the strongest candidate, not the most visible one.

## Quick Recap.

Here are four signals and, for each one, the question and the red flag.

Data ownership: question, Can it own its own data?; red flag, Needs direct queries into another module's tables.

Change ownership: question, Different team, different cadence?; red flag, Always modified in the same PRs as other modules.

Failure isolation: question, Does its failure stay contained?; red flag, A crash here has already taken down something unrelated.

Load shape: question, Different scaling needs?; red flag, Scales identically to the rest of the app, always.
