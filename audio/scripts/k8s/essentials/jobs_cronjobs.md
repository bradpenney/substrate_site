---
title: "Jobs and CronJobs: Batch and Scheduled Tasks"
---

Substrate. Kubernetes, Workloads. Jobs and CronJobs: Batch and Scheduled Tasks.

[pause 1]

A Deployment exists to keep something running forever. A schema migration, a nightly report or a batch of image resizing has the opposite goal: run, finish, stop. For a Job, not finishing is the failure. Its settings answer three questions: how many times does it need to succeed, on what schedule, and what happens when it doesn't?

## Jobs versus Deployments.

Deployment.

Purpose: Keep an application running forever.

Behavior: Restarts Pods if they exit.

Success: Pod stays Running.

Job.

Purpose: Run a task to completion.

Behavior: Creates Pods, waits for a successful exit.

Success: Pod exits with status 0.

In the figure: Two lifecycles. A Deployment's Pod runs, exits, and is restarted every time, because it should never stop. A Job's Pod runs and succeeds, and the Job is complete; the finished Pod stays so you can read its logs. If the Job's Pod fails, it is retried, up to backoff Limit, which is 4 in this example.

A Deployment treats the container exited as a failure to fix; a Job treats a clean exit as success. Underneath, both are a controller creating Pods from a template; only the definition of done is inverted.

## Job Anatomy.

Before the three questions, the base case: what run once, then stop looks like as a manifest.

Note one. The Pod template. There's no replicas field, because a Job isn't holding a count steady.

Note two. Calculate π to 2000 digits, then exit.

Note three. Required for Jobs: Never or On Failure. Always (the Pod default) would restart the container after it finished, so it could never be done.

Note four. Allow up to 4 retries before marking the Job failed.

template, backoff Limit, and the completion or parallelism fields covered below all live on one real Go struct: Job Spec, batch or v1/types.go in the Kubernetes API source.

That's a Job that succeeds exactly once. The first question, how many times it needs to succeed, is answered by two more fields: completions and parallelism.

## Job Patterns.

completions and parallelism combine into four shapes, depending on how many successes you need and how many can run at once:

Single Completion (default).

One Pod, run once, done. Schema migrations, one-off setup.

Sequential.

Run the task 5 times, one after another.

Parallel.

Need 10 successes; run 3 Pods at a time until you get there.

Work Queue.

No fixed count: Pods pull work from a queue and exit when it's empty. The application, not the Job spec, decides when the work is done.

## Real-World Example: Database Migration.

The first question, in the case most teams meet: a schema change to the application's database (a managed service, outside the cluster) that must run once, and must succeed before the new version of the application starts.

Note one. The same image as the application, which already contains the migration code.

Note two. Run the migration, then exit.

Note three. Don't restart the container on failure; retries are handled by backoff Limit instead.

Note four. Retry up to 3 times if the migration fails.

By hand, the sequence is apply, wait, read:

The order matters: the migration must finish before the new Deployment rolls out, or new Pods query a schema that doesn't exist yet. Because the new code then runs against the migrated schema while old Pods are still draining, migrations that can run before the code change ships (adding a column rather than renaming one) keep a rolling update safe.

Under GitOps, Flux applies the migration too, and enforces the order. The Flux guide to running Jobs puts the migration Job in its own Flux Kustomization with wait true, so Flux waits for it to complete, and force true, because a Job's template can't be changed: a new image tag means Flux deletes the old Job and creates a new one, which runs the migration again. The application's Kustomization lists the migration's in depends On, so the new Deployment is applied only after the migration succeeds, and not at all if it fails.

## CronJobs: Scheduled Jobs.

The second question is the schedule, and a CronJob answers it directly: it creates an ordinary Job from a template, on a timer. Here it runs a nightly housekeeping command from the application's own image:

Note one. Standard cron syntax: minute, hour, day of month, month, day of week. 0 2 star star star is 2 AM daily.

Note two. The time zone the schedule is read in. Without it, the schedule follows the control plane's clock, which is usually UTC.

Note three. Don't start a new run while the last one is still going (below).

Note four. A complete Job spec, nested: the CronJob stamps it out on schedule.

Note five. Keep the last 3 successful Jobs, for their logs.

Note six. Keep the last failed Job, for debugging.

schedule, job Template, concurrency Policy and the history limits are all fields on Cron Job Spec, batch or v1/types.go, a much smaller struct than Job Spec, since a CronJob is a thin scheduling wrapper around one.

Unlike the migration Job, a CronJob stays in the cluster permanently, so it's managed like a Deployment: in Git, reconciled by Flux. kubectl apply here is for learning, as the GitOps note in Deployments explains.

Here are six schedules and, for each one, the meaning.

star star star star star: Every minute.

0 star star star star: Every hour.

0 2 star star star: 2 AM daily.

0 0 star star 0: Midnight every Sunday.

star slash 15 star star star star: Every 15 minutes.

0 9-17 star star 1-5: Hourly, 9 AM–5 PM, weekdays.

crontab.guru translates a cron expression into words, which is worth doing before committing one.

## Concurrency Policy.

A schedule creates a problem a one-off Job never has: what happens if the previous run is still going when the next one is due?

There are three to cover here: Allow, Forbid, and Replace.

First: Allow (default).

Runs may overlap. Fine only when runs are independent and safe to run at the same time.

Next: Forbid.

Skips the new run if the previous one is still active. Use it when overlap would cause a real problem: two exports writing the same file, two cleanups deleting the same rows.

Last: Replace.

Stops the running Job and starts the new one. Use it when only the latest run's result matters.

Blast radius: Allow is the API's default, but it's the wrong default for most work. On a job that assumes it runs alone, such as a cleanup that takes a lock, a slow run plus the next scheduled one means two Jobs racing over the same rows. Set Forbid unless you've confirmed concurrent runs are safe.

## Suspend, Resume, and History.

Concurrency policy handles overlap. To stop the schedule entirely without deleting the CronJob, set suspend true in its manifest and apply it: no new Jobs are created, and any running Job still finishes. Setting it back to false resumes the schedule. As a one-off on a cluster you apply by hand:

Under Flux, a patch like this is reverted at the next reconcile, so the change belongs in Git.

## Job Failure Handling.

The last question is what happens when a Job doesn't finish. Three fields on the Job answer it:

Note one. Allow up to 6 retries, with exponential backoff between them (10s, 20s, 40s, up to 6 minutes). With On Failure, a retry restarts the container in the same Pod; with Never, it's a new Pod, which keeps the failed Pod's logs readable.

Note two. Fail the Job if it's still running after 10 minutes, retries included: a safety net against a task that hangs instead of failing. This wins over backoff Limit.

Note three. Delete the Job, and its Pods, 24 hours after it finishes, so completed Jobs don't pile up. (A CronJob's Jobs are cleaned up by its history limits instead.)

## Troubleshooting.

Each of those failure modes leaves a trace in a different place.

## Job Never Completes.

The Pod is running, but the completion count never goes up:

Likely causes: the process never exits (stuck in a loop, or a long-running server started by mistake), or it's blocked waiting on something external. kubectl logs job slash my-job is the first move. Setting active Deadline Seconds turns a hang like this into a visible failure.

## Job Fails Repeatedly.

The opposite problem: it exits, but never successfully.

Read the failed Pods' logs (kubectl logs pod-name; with On Failure, add dash dash previous), not just the Job's events: the Job only knows that a Pod failed, not why.

## CronJob Not Running.

Common causes: the schedule string is wrong, the time zone isn't the one you assumed, the CronJob is suspended, or concurrency Policy Forbid is skipping runs because the previous one never finished. Starting a run by hand separates schedule problems from application problems:

Caution (Modifies Resources): runs the job now.

## Quick Recap.

Here are nine concepts and, for each one, the explanation.

Job: Runs Pods to completion, not forever.

completions: How many successful Pods are needed.

parallelism: How many Pods run at once.

backoffLimit: Retries allowed on failure.

CronJob: Creates Jobs on a schedule.

concurrencyPolicy: Allow (the default), Forbid (usually right), or Replace for overlapping runs.

timeZone: The zone a CronJob's schedule is read in; without it, usually UTC.

activeDeadlineSeconds: A hard time limit that turns a hang into a failure.

Migrations under Flux: Their own Kustomization with wait and force; the app's depends On it.
