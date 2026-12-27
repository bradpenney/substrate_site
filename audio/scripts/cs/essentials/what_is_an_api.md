---
title: "What an API Actually Is: The Contract Behind the Curl"
---

Substrate. Computer Science, Web, APIs and Security. What an API Actually Is: The Contract Behind the Curl.

[pause 1]

Most developers call an application programming interface (API) long before they design one. Calling one takes a curl command, a token in a header, and some JavaScript Object Notation (JSON) to read in the reply. Then a ticket says expose an endpoint for the billing team, and you have to decide what goes in it.

That decision is easier if you treat an API as a contract: a written promise about what callers can ask for and what they'll get back. This article explains what's in the contract and what stays out of it.

## The One-Sentence Definition.

An API is a contract that defines how one piece of software can ask another to do something, without either side knowing how the other is built.

It has two halves:

The contract says: Send me a request shaped like this, and I'll send back a response shaped like that. Not knowing how the other is built is what makes the contract useful. The caller can't tell whether your back end is Python, Go, or a mainframe from 1994, so you're free to change it.

## Where You Might Have Seen This.

When you run curl api dot example dot com slash users slash 42 and expect user 42 back as JSON, you're relying on a contract. Nothing in the reply tells you which database or language produced it.

## The Menu, Not the Kitchen.

A restaurant works the same way. You order from a menu, a fixed list of dishes described in terms you understand, and the food arrives without you ever seeing the kitchen.

The menu is the API: the agreed list of available operations and how to ask for them. The kitchen is the implementation: the actual code, database, and infrastructure. The waiter carries your order to the kitchen and the food back, following a fixed set of rules for how to do it. Those rules are the Hypertext Transfer Protocol (HTTP), in practice almost always HTTPS, the same rules over an encrypted connection.

HTTP versus HTTPS.

HTTP is the set of rules for that round trip: how a request and a response are formatted. HTTPS is the same HTTP, carried over an encrypted Transport Layer Security (TLS) connection, so no one in between can read or tamper with the order on its way to the kitchen and back. Production APIs use HTTPS by default. The menu stays the same either way. HTTPS for APIs: Where the Connection Gets Secured covers where the encryption happens.

The menu hides the kitchen. The restaurant can hire a new chef, switch suppliers, or rebuild the kitchen overnight, and diners won't notice as long as they can still order the same dishes. In software this is called decoupling, and it's the main reason to have an API at all.

In the figure: A caller asks for user 42 through the API, which is the contract: GET slash users slash id returns 200 with id and name, or 404 if absent, and the caller gets JSON back. Behind the API sits the hidden kitchen: code, database, servers and caches. All of it can be rebuilt overnight and callers never notice, as long as the contract holds.

## Two Meanings of API (and Why People Talk Past Each Other).

People use the word API for two related things:

Library API.

The contract inside a single program.

When you call json dot loads in Python or array dot push in JavaScript, you're using a library API. The functions, their parameters, and their return values are the contract. Everything happens inside one process on one machine.

Web API.

The contract between separate programs over a network.

When you curl api dot stripe dot com, you're using a web API. The request crosses a network to a machine you don't control. The rest of this article is about this kind.

A warning: The classic confusion: requests dot get is both at once.

When you write requests dot get https slash slash api dot example dot com slash users slash 42, you're calling the library API of the requests package, an ordinary function inside your own process. That function then makes a web API call: it opens a network connection and sends an HTTP request to a machine you don't control.

So a single line of code uses both kinds. If a conversation about the API stops making sense, ask which of the two people mean.

Is It Still Up? in the Python section builds a health-check poller with requests.

Both are contracts that hide an implementation. The difference is the network. A library call is fast and rarely fails, while a web API call can be slow, time out, or be read by someone in between, so it needs error handling and security that a function call doesn't.

## The Contract Has Three Parts.

When you design a web API, you're making three promises:

The address: the promise, Operations live at predictable locations; concrete example, GET slash users slash 42 reaches user 42.

The request shape: the promise, Ask in this exact format; concrete example, JSON body, a Content-Type header, a token.

The response shape: the promise, I'll answer in this exact format; concrete example, 200 OK plus a JSON user object, or 404.

If you've used APIs, you've relied on all three. As the designer, you write them down and then keep them. The request or response lifecycle and the anatomy of a request cover each part in detail.

## Why This Matters for Production Code.

Thinking of an API as a contract affects how you build and run it:

You can change the kitchen freely. Rewrite the service, swap the database, or move to a new cloud. If the contract holds, no caller breaks, so teams can work independently. Changing the contract breaks other people's software. Rename a field from user name to username and every integration that reads the old name stops working. That's why APIs are versioned.

The contract is also a security boundary. Each field and operation you expose is something a caller can reach, so decide who is allowed to reach it. Authentication versus authorization covers how.

It also settles arguments about where the front end stops and the back end starts: the contract is the line between them. If your team keeps having that argument, the contract probably isn't written down.

## A Tiny Concrete Example.

Here is a complete contract, in plain English, for one operation:

Address: GET slash products slash id. Request: No body. Include header Authorization Bearer token. Response (success): 200 OK, JSON the expression on the page. Response (not found): 404 Not Found, JSON open brace error colon product not found close brace.

A front-end developer in another country, working in a different language, can build against those four lines without seeing your code. Everything they're allowed to assume is written there. Whether the service behind it is Python, Go, or Rust is up to you.

## Key Takeaways.

Here are six concepts and, for each one, what it means.

API equals contract: An agreed interface for asking software to do something; the software behind it is separate.

Decoupling: Callers depend on the contract, never the implementation, so the kitchen can change freely.

Menu versus kitchen: The menu (API) hides the kitchen (code, database, servers); HTTP is the waiter.

Library versus web API: Same idea, different distance: a function call versus a network hop.

Three parts: Address, request shape, response shape: the three promises you design.

Breaking the contract: Renaming or removing what callers depend on breaks their software, not just yours.

For the billing team's endpoint, that gives you three questions to answer before writing any code: what are you willing to promise, who is allowed to ask for it, and what stays in the kitchen?
