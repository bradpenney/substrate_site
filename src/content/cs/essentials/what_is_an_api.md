---
title: "What Is an API? The Contract Behind Every curl Call"
heading: "What an API Actually Is: The Contract Behind the Curl"
description: "An API is a contract, not a tool. Learn what an API really is, why it's a boundary between systems, and what you're invoking every time you curl."
date: "2026-06-21 12:00"
level: Essentials
---

Most developers call an application programming interface (API) long before they design one. Calling one takes a `curl` command, a token in a header, and some JavaScript Object Notation (JSON) to read in the reply. Then a ticket says "expose an endpoint for the billing team", and you have to decide what goes in it.

That decision is easier if you treat an API as a **contract**: a written promise about what callers can ask for and what they'll get back. This article explains what's in the contract and what stays out of it.

## The One-Sentence Definition

**An API is a contract that defines how one piece of software can ask another to do something, without either side knowing how the other is built.**

It has two halves:

- **The contract** says: "Send me a request shaped like *this*, and I'll send back a response shaped like *that*."
- **Not knowing how the other is built** is what makes the contract useful. The caller can't tell whether your back end is Python, Go, or a mainframe from 1994, so you're free to change it.

## Where You Might Have Seen This

When you run `curl https://api.example.com/users/42` and expect user 42 back as JSON, you're relying on a contract. Nothing in the reply tells you which database or language produced it.

## The Menu, Not the Kitchen

A restaurant works the same way. You order from a **menu**, a fixed list of dishes described in terms you understand, and the food arrives without you ever seeing the kitchen.

- The **menu** is the API: the agreed list of available operations and how to ask for them.
- The **kitchen** is the implementation: the actual code, database, and infrastructure.
- The **waiter** carries your order to the kitchen and the food back, following a fixed set of rules for how to do it. Those rules are the **Hypertext Transfer Protocol (HTTP)**, in practice almost always **HTTPS**, the same rules over an encrypted connection.

:::info[HTTP vs HTTPS]{collapsed}

HTTP is the set of rules for that round trip: how a request and a response are formatted. **HTTPS is the *same* HTTP, carried over an encrypted Transport Layer Security (TLS) connection**, so no one in between can read or tamper with the order on its way to the kitchen and back. Production APIs use HTTPS by default. The menu stays the same either way. [HTTPS for APIs: Where the Connection Gets Secured](/networking/essentials/tls/https_for_apis/) covers where the encryption happens.
:::

The menu hides the kitchen. The restaurant can hire a new chef, switch suppliers, or rebuild the kitchen overnight, and diners won't notice as long as they can still order the same dishes. In software this is called **decoupling**, and it's the main reason to have an API at all.

<figure>
<img src="/images/cs/what_is_an_api/menu_not_kitchen.svg" alt="A caller asks for user 42 through the API, which is the contract: GET /users/{id} returns 200 with id and name, or 404 if absent, and the caller gets JSON back. Behind the API sits the hidden kitchen: code, database, servers and caches. All of it can be rebuilt overnight and callers never notice, as long as the contract holds." loading="lazy">
<figcaption>The contract is the only part callers depend on, so everything behind it can change.</figcaption>
</figure>

## Two Meanings of "API" (and Why People Talk Past Each Other)

People use the word "API" for two related things:

:::grid

- __Library API__

  **The contract inside a single program.**

  When you call `json.loads()` in Python or `array.push()` in JavaScript, you're using a *library API*. The functions, their parameters, and their return values are the contract. Everything happens inside one process on one machine.

- __Web API__

  **The contract between separate programs over a network.**

  When you `curl https://api.stripe.com`, you're using a *web API*. The request crosses a network to a machine you don't control. The rest of this article is about this kind.

:::

:::warning[The classic confusion: `requests.get()` is *both* at once]{collapsed}

When you write `requests.get("https://api.example.com/users/42")`, you're calling the **library API** of the [`requests`](/python/day_one/health_check/) package, an ordinary function inside your own process. That function then makes a **web API** call: it opens a network connection and sends an HTTP request to a machine you don't control.

So a single line of code uses both kinds. If a conversation about "the API" stops making sense, ask which of the two people mean.

**[Is It Still Up?](/python/day_one/health_check/)** in the Python section builds a health-check poller with `requests`.
:::

Both are contracts that hide an implementation. The difference is the network. A library call is fast and rarely fails, while a web API call can be slow, time out, or be read by someone in between, so it needs error handling and security that a function call doesn't.

## The Contract Has Three Parts

When you design a web API, you're making three promises:

| Part of the contract | The promise | Concrete example |
| :--- | :--- | :--- |
| **The address** | "Operations live at predictable locations." | `GET /users/42` reaches user 42 |
| **The request shape** | "Ask in this exact format." | JSON body, a `Content-Type` header, a token |
| **The response shape** | "I'll answer in this exact format." | `200 OK` + a JSON user object, or `404` |

If you've used APIs, you've relied on all three. As the designer, you write them down and then keep them. [The request/response lifecycle](/cs/efficiency/web/client_server_request_response/) and [the anatomy of a request](/cs/efficiency/web/anatomy_of_request_response/) cover each part in detail.

## Why This Matters for Production Code

Thinking of an API as a contract affects how you build and run it:

- **You can change the kitchen freely.** Rewrite the service, swap the database, or move to a new cloud. If the contract holds, no caller breaks, so teams can work independently.
- **Changing the contract breaks other people's software.** Rename a field from `user_name` to `username` and every integration that reads the old name stops working. That's why APIs are *versioned*.
- **The contract is also a security boundary.** Each field and operation you expose is something a caller can reach, so decide who is allowed to reach it. [Authentication vs authorization](/cs/efficiency/web/authentication_vs_authorization/) covers how.

It also settles arguments about where the front end stops and the back end starts: the contract is the line between them. If your team keeps having that argument, the contract probably isn't written down.

## A Tiny Concrete Example

Here is a complete contract, in plain English, for one operation:

- **Address:** `GET /products/{id}`
- **Request:** No body. Include header `Authorization: Bearer <token>`.
- **Response (success):** `200 OK`, JSON `{ "id": 7, "name": "Widget", "price_cents": 1999 }`
- **Response (not found):** `404 Not Found`, JSON `{ "error": "product not found" }`

A front-end developer in another country, working in a different language, can build against those four lines without seeing your code. Everything they're allowed to assume is written there. Whether the service behind it is Python, Go, or Rust is up to you.

## Technical Interview Context

"What is an API?" is a common opening question. "It's how programs talk to each other" is true but thin. A stronger answer covers three points:

- An API is an agreed interface that lets one system use another without depending on its implementation.
- That allows the two sides to be deployed separately and written in different languages.
- A *library* API works inside one process, and a *web* API crosses a network, which adds latency, failures, and security concerns.

## Practice Problems

::::question[Practice Problem 1: Menu or Kitchen?]{collapsed}

Your team rewrites a service from Python to Go for performance. The endpoints, request formats, and response formats are all unchanged. Did the API change?

:::tip[Solution]{collapsed}

**No.** Only the kitchen (the implementation) changed. The addresses, request shapes, and response shapes are identical, so callers can't tell the difference and nothing breaks.
:::

::::

::::question[Practice Problem 2: A Breaking Change in Disguise]{collapsed}

A teammate renames a JSON response field from `created_at` to `createdAt` to match a style guide. The code still compiles and tests pass. Is this safe to ship?

:::tip[Solution]{collapsed}

**No, it's a breaking change.** The contract promised a field called `created_at`, and every client that reads it will find nothing there. Your own tests pass because they were updated along with the code; your callers' code wasn't. Put `createdAt` in a new version of the API and keep the old version working while callers move over.
:::

::::

::::question[Practice Problem 3: Library vs Web]{collapsed}

Calling `json.loads(text)` in Python and calling `GET /parse` on a remote service both "use an API." What's the difference, and why does it matter?

:::tip[Solution]{collapsed}

`json.loads` is a **library API**: a function call inside your own process, effectively instant and reliable. `GET /parse` is a **web API**: the call crosses a network to a machine you don't control. The difference is the **network boundary**. A call across it can be slow, time out, or be refused, so your code has to handle each of those, and the service has to check who is calling.
:::

::::

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **API = contract** | An agreed interface for asking software to do something; the software behind it is separate |
| **Decoupling** | Callers depend on the contract, never the implementation, so the kitchen can change freely |
| **Menu vs kitchen** | The menu (API) hides the kitchen (code, database, servers); HTTP is the waiter |
| **Library vs web API** | Same idea, different distance: a function call vs a network hop |
| **Three parts** | Address, request shape, response shape: the three promises you design |
| **Breaking the contract** | Renaming or removing what callers depend on breaks their software, not just yours |

For the billing team's endpoint, that gives you three questions to answer before writing any code: what are you willing to promise, who is allowed to ask for it, and what stays in the kitchen?

## What's Next

**[Client and Server: The Request/Response Lifecycle](/cs/efficiency/web/client_server_request_response/)** follows one request from the client to the server and back.

## Further Reading

### Related Reading

- [Client and Server: The Request/Response Lifecycle](/cs/efficiency/web/client_server_request_response/): the contract from this article, executed one round trip at a time.
- [Anatomy of an HTTP Request and Response](/cs/efficiency/web/anatomy_of_request_response/): the three contract parts (address, request shape, response shape) made concrete.
- [Authentication vs Authorization in APIs](/cs/efficiency/web/authentication_vs_authorization/): deciding who may open each door the contract exposes.

### External Resources

- [MDN: An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview): the protocol most web APIs ride on.
- [How to design APIs (Stoplight)](https://stoplight.io/api-design-guide): practical guidance on writing contracts that last.
