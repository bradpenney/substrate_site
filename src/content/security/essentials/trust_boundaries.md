---
title: "Trust Boundaries: Where Your System Must Check"
heading: "Trust Boundaries"
description: "A trust boundary is where data or a request moves from something you trust less to something you trust more. Find yours, and decide what each one must check."
date: "2026-12-28 07:55"
reviewed: "2026-12-28"
level: Essentials
---

A company puts a login page in front of an internal tool. The gateway checks the password, then passes the request on with a header that says who it is: `X-User: alice`. The tool reads the header and shows Alice her records.

Then someone on the internal network sends a request straight to the tool, with a header they typed themselves:

```bash title="Asking nicely"
curl http://records.internal:8000/ -H 'X-User: alice'
# Records for alice: ...
```

There was no password to steal and no bug to exploit. The tool believed something that anybody could say. It was built as if every request came through the gateway, and nothing made that true.

The line between the internal network and the tool is a **trust boundary**: a place where a request passes from something you trust less to something you trust more. Every system has them. Trouble starts at the ones nobody noticed. This article shows how to find them, and what to do at each.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Find the trust boundaries in a system by drawing it
- Decide what has to be checked at each one
- Explain why "it's on the internal network" isn't a check
- Say which common boundaries are weaker than they look
:::

## What Trust Means Here

To trust something, in security, is to depend on it. If it lies or gets broken into, you're harmed, and you have no way to tell. It isn't a compliment. A good design trusts as little as it can.

So a useful question about any part of a system is: **what does it believe without checking?** The tool above believes a header. A web page that builds a database query out of a form field believes the person who filled in the form. A server that runs whatever its build pipeline sends believes the pipeline, and everyone who can change it.

A boundary is where that belief should stop and a check should start.

## Find Them: Draw the System

You only need boxes and arrows. This takes ten minutes on a whiteboard, and it's the first step of what's called **threat modelling**:

1. **Draw the parts:** users, services, databases, queues, pipelines, and other companies' systems.
2. **Draw an arrow** for each request or piece of data that moves, pointing the way it moves.
3. **Group the parts that are controlled by the same people and would fall together.** If one is broken into, are the others lost as well?
4. **Mark every arrow that enters a group.** Those are your trust boundaries.

<figure>
<img src="/images/security/trust_boundaries/map.svg" alt="A small system drawn as boxes in three groups. Outside: a user's browser and another company's service. In the middle: a gateway and an application. Inside: a database. A build pipeline sits to the side and sends images to the application. Four numbered arrows cross from one group into another: the browser to the gateway, the other company to the application, the application to the database, and the pipeline to the application." loading="lazy">
<figcaption>Four arrows cross a line. Each needs a check on the side it arrives at.</figcaption>
</figure>

Most people mark the first arrow and stop. The fourth is the one that gets forgotten: a build pipeline can put any code it likes into production, so it's at least as sensitive as production.

## What to Check

At each marked arrow, the receiving side has four questions to answer:

| Question | Name | Example |
| :--- | :--- | :--- |
| Who is this, and can they prove it? | **Authentication** | A signed token, a client certificate |
| Are they allowed to do this? | **Authorization** | A role, a policy, the owner of the record |
| Does the data make sense? | **Validation** | Type, length, range, format |
| Will we be able to tell later? | **Logging** | Who, what, when, and the answer |

[Authentication and authorization](/cs/efficiency/web/authentication_vs_authorization/) are separate checks, and passing the first doesn't answer the second. A great many real breaches come from the gap: a logged-in user changes `/invoices/1001` to `/invoices/1002`, and gets someone else's invoice.

Three rules make the checks worth having.

**The receiver checks.** Never rely on the sender to have done it. A form that limits a field to 20 characters helps honest users. The server has to check as well, because an attacker doesn't use your form.

**Data stays data.** When something from outside ends up inside a query, a shell command or a web page, make sure that it can't turn into instructions. That one mistake is behind SQL injection, command injection and cross-site scripting. Use the tools that keep them apart, such as query parameters, and don't build commands by joining strings.

**If the check can't run, the answer is no.** When the login service is down, letting everyone in is the wrong way to stay up.

### Fixing the Tool

The records tool needs proof that the header came from the gateway. Any of these would do, and the first two are the ones to choose:

- **The gateway passes on a signed token,** and the tool checks the signature itself. A header is a claim, and a signature is evidence.
- **Both sides use [mutual TLS](/networking/essentials/tls/https_for_apis/#how-mtls-actually-works),** so the tool accepts connections only from something holding the gateway's certificate. The gateway must also delete any `X-User` header that arrives from outside.
- **A [network policy](/k8s/essentials/network_policies/) lets only the gateway connect.** Worth having in any case, but as a second layer. It proves where a packet came from, and nothing about who's asking.

## The Inside Isn't a Safe Place

The tool's mistake has a name of its own: treating the network as proof. It comes from a time when a company had one building, one network, and a firewall at the edge. Being inside meant that you'd come in past the front desk.

It doesn't hold now. One stolen laptop, one vulnerable web application or one malicious package puts an attacker inside. If the inside checks nothing, the first small break-in reaches everything. Moving from one machine to the next like this is called **lateral movement**, and it's how small incidents turn into large ones.

**Zero trust** is the name for designing without that assumption. Every request is checked wherever it comes from, and each part gets only the access it needs. In terms of the drawing, it means making the groups smaller, until each service is a group of its own.

## Boundaries That Are Weaker Than They Look

Some lines in a drawing look solid and aren't:

- **A container.** It shares its [kernel](/linux/efficiency/namespaces_cgroups/) with every other container on the machine, so one kernel bug can cross it. It's a reasonable line between your own services, once they're [locked down](/k8s/essentials/security_context/). To run code from strangers, use virtual machines.
- **A Kubernetes namespace.** On its own it's only a name. It becomes a boundary when you add [access rules](/k8s/essentials/understanding_access/), [network policies](/k8s/essentials/network_policies/) and [Pod security](/k8s/essentials/pod_security_standards/).
- **A test environment.** If staging holds a copy of production data, or a password that also works in production, there's no line between them.
- **The cloud metadata service.** Any program on a cloud server may be able to ask `169.254.169.254` for that server's credentials. If a web application can be talked into fetching an address of the attacker's choice, it will fetch that one. This is **server-side request forgery (SSRF)**, and the application is the one crossing the boundary, on the attacker's behalf.
- **A dependency.** A library runs with all the access that your program has. Installing one is letting its authors in, along with anybody who takes over their account.

## Every Check Trusts Something

Suppose you do it all properly. The tool checks a signature. How does it know which key to check with? The key came in a file. The file came from the build. The build ran on a machine that started from some firmware.

You can move trust to somewhere stronger, but you can't get rid of it. Each chain of checks ends at something that you believe without a check. That end point is called a **root of trust**, and choosing it well is the subject of the next article.

## Practice Exercises

::::question[Exercise 1: The Webhook]{collapsed}
A payment company calls `POST /payment-complete` on your application when a customer has paid, and your application ships the order. What's crossing which boundary, and what should you check?

:::tip[Solution]{collapsed}
A request from the internet is causing goods to be shipped. Anyone who finds the address can send one.

Check the signature that payment companies put on these calls, with the secret they gave you. Reject old timestamps, so that a captured call can't be sent again. Then check that the order exists, that the amount matches, and that it hasn't been shipped already.
:::
::::

::::question[Exercise 2: The Helpful Pipeline]{collapsed}
Your build pipeline runs the tests for every pull request, including ones from strangers to your public repository. It has the credentials for deploying. What's wrong?

:::tip[Solution]{collapsed}
A pull request can change the tests, and tests are code. A stranger can have their code run with your deployment credentials, and send them anywhere.

Put a boundary between the two. Run checks on untrusted changes with no secrets at all, and deploy from a separate job that runs only on reviewed, merged code.
:::
::::

::::question[Exercise 3: Draw One]{collapsed}
Take a system you work on and draw it with the four steps above. Which marked arrow has the weakest check?

:::tip[Solution]{collapsed}
There's no single answer, but there are usual ones. Look for an internal service that doesn't ask who's calling, a shared password between two teams' systems, a backup copied somewhere with looser access, and an administrator's laptop with a permanent credential.

Pick one. Write down what it believes without checking, and what would happen if that were false.
:::
::::

## Quick Recap

| Idea | In one line |
| :--- | :--- |
| **Trust** | What you depend on without checking |
| **Trust boundary** | Where something less trusted reaches something more trusted |
| **How to find them** | Draw it, group what falls together, mark arrows that enter a group |
| **What to check** | Who, whether they may, whether the data makes sense, and keep a record |
| **Who checks** | The receiver, always |
| **Zero trust** | Being on the network proves nothing |

## What's Next

**[Roots of Trust](/security/essentials/root_of_trust/)**: every check depends on something underneath it. Follow the chain down and see where it ends.

## Further Reading

### Guides and Standards

- [Threat Modeling](https://owasp.org/www-community/Threat_Modeling): OWASP's overview, with several methods
- [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final): the reference definition

### Related Articles

- [Authentication vs Authorization](/cs/efficiency/web/authentication_vs_authorization/): the first two checks, in detail
- [Network Policies](/k8s/essentials/network_policies/): drawing these lines between Pods
