---
title: "What an API Actually Is: The Contract Behind the Curl"
---

Substrate. Computer Science, Web, APIs and Security. What an API Actually Is: The Contract Behind the Curl.

[pause 1]

Calling APIs is routine: curl an endpoint, click Send in Postman, copy a bearer token into a header, watch a JSON (JavaScript Object Notation) blob come back. Making it work isn't the hard part. The ground shifts the moment someone asks for one to be designed (expose an endpoint for the billing team), and what's actually being exposed, the thing being asked for, turns out to be surprisingly hard to pin down.

Using an API and knowing what an API fundamentally is are different skills, and this page is about the second.

The short version: an API is a contract, not a piece of software. Once that clicks, everything downstream (how it's secured, where the front end stops and the back end begins, why it returns the status codes it does) stops being muddy.

## The One-Sentence Definition.

An API (Application Programming Interface) is a contract that defines how one piece of software can ask another piece of software to do something, without either side knowing how the other is built.

Read that again with the emphasis on contract and without knowing how the other is built. Those two ideas are the whole concept.

The contract says: Send me a request shaped like this, and I promise to respond shaped like that. The without knowing part is what makes it useful: the caller doesn't care if your back end is Python, Go, a mainframe from 1994, or three microservices in a trench coat. It only cares that the contract holds.

## Where You Might Have Seen This.

Running curl api dot example dot com slash users slash 42 and trusting that user 42 comes back as JSON is relying on a contract: the database, the language, and the server stay invisible.

## The Menu, Not the Kitchen.

The most useful mental model for an API is a restaurant menu.

When you sit down at a restaurant, you don't walk into the kitchen, inspect the fridge, and instruct the chef on knife technique. You read a menu: a defined list of things you're allowed to order, described in a way you understand. You place an order. Food comes out.

The menu is the API: the agreed list of available operations and how to ask for them. The kitchen is the implementation: the actual code, database, and infrastructure. The waiter carries your order to the kitchen and the food back, following a fixed set of rules for how to do it. That rulebook is HTTP, the Hypertext Transfer Protocol (in practice almost always HTTPS, the same rules over an encrypted connection).

HTTP versus HTTPS.

HTTP is the set of rules for that round trip: how a request and a response are formatted. HTTPS is the same HTTP, carried over an encrypted Transport Layer Security (TLS) connection, so no one in between can read or tamper with the order on its way to the kitchen and back. Production APIs use HTTPS by default, but it changes nothing about the menu itself, only how the messages travel. (Where that encryption actually happens is its own topic, covered in HTTPS for APIs: Where the Connection Gets Secured; here, HTTPS equals HTTP plus encryption.)

The entire point of the menu is that it hides the kitchen. The restaurant can fire the chef, switch suppliers, or rebuild the kitchen overnight. As long as the menu still works, the diner never notices. That decoupling is not a side effect of an API. It is the API.

In the figure: A caller asks for user 42 through the API, which is the contract: GET slash users slash id returns 200 with id and name, or 404 if absent, and the caller gets JSON back. Behind the API sits the hidden kitchen: code, database, servers and caches. All of it can be rebuilt overnight and callers never notice, as long as the contract holds.

## Two Meanings of API (and Why People Talk Past Each Other).

A lot of the muddiness around APIs comes from one word meaning two related things:

Library API.

The contract inside a single program.

When you call json dot loads in Python or array dot push in JavaScript, you're using a library API. The functions, their parameters, and their return values are the contract. Same process, same machine, a function call away, with no network involved.

Web API.

The contract between separate programs over a network.

When you curl api dot stripe dot com, you're using a web API. The request crosses a network to a machine you don't control. This is the kind teams get asked to design, and the kind the rest of this page is about.

A warning: The classic confusion: requests dot get is both at once.

Here's where people trip. When you write requests dot get https slash slash api dot example dot com slash users slash 42, you're calling the library API of the requests package: an ordinary function call inside your own process. But that function's entire job is to make a web API call: it opens a network connection and sends an HTTP request to a machine you don't control.

So is requests dot get an API call? has two correct answers: yes, the library API you're invoking, and yes, the web API it invokes on your behalf. The library API is the steering wheel; the web API is the road. Most wait, which API do you mean? confusion is exactly this: a local function call that wraps a remote one.

Want to see that library API in action? Is It Still Up? in the Python section builds a real health-check poller with requests.

Both are APIs because both are contracts that hide an implementation. The difference is distance: a library API is a function call away; a web API is a network away. That distance is where everything interesting (and everything insecure) lives, but the core idea is identical.

## The Contract Has Three Parts.

Designing a web API means designing three promises, and most confusing API debates turn out to be about one of them:

The address: The promise, Operations live at predictable locations.; Concrete example, GET slash users slash 42 reaches user 42.

The request shape: The promise, Ask in this exact format.; Concrete example, JSON body, a Content-Type header, a token.

The response shape: The promise, I'll answer in this exact format.; Concrete example, 200 OK plus a JSON user object, or 404.

Anyone who has used APIs knows these instinctively. Designing one means writing them down on purpose and not breaking them later. (The deep dives, the request or response lifecycle and the anatomy of a request, unpack each part.)

## Why This Matters for Production Code.

Treating an API as a contract rather than some code that returns JSON changes how you build and operate it:

You can change the kitchen freely. Rewrite the service, swap the database, move to a new cloud: as long as the contract holds, no caller breaks. This is why APIs enable teams to move independently. Breaking the contract breaks other people's software. Renaming a field from user name to username isn't a tidy-up; it's a breach. Someone's integration depends on the exact word. This is why APIs get versioned instead of casually edited.

The contract is your security boundary. Every field you expose is a door you've agreed to open. How do I secure this endpoint? really means which doors does my contract open, and to whom? the subject of authentication versus authorization.

The reason the front-end or back-end split feels muddy is almost always that the contract is implicit. Make it explicit and the fog lifts.

## A Tiny Concrete Example.

Here is a complete contract, in plain English, for one operation:

Address: GET slash products slash id. Request: No body. Include header Authorization Bearer token. Response (success): 200 OK, JSON the expression on the page. Response (not found): 404 Not Found, JSON open brace error colon product not found close brace.

That's it. That short list is an API. A front-end developer in another country, using a different language, can build against it without ever seeing your code, because the contract told them everything they're allowed to assume. Whether you write the kitchen in Python, Go, or Rust is your business, not theirs.

## Key Takeaways.

API equals contract: An agreed interface for asking software to do something, not the software itself.

Decoupling: Callers depend on the contract, never the implementation, so the kitchen can change freely.

Menu versus kitchen: The menu (API) hides the kitchen (code or DB or servers); HTTP is the waiter.

Library versus web API: Same idea, different distance: a function call versus a network hop.

Three parts: Address, request shape, response shape: the three promises you design.

Breaking the contract: Renaming or removing what callers depend on breaks their software, not just yours.

Once you stop seeing an API as code that returns JSON and start seeing it as a contract that hides a kitchen, the design questions answer themselves. What should I expose? Only what you're willing to promise. How do I secure it? Decide who's allowed through each door in the contract. Where does the front end stop? Exactly at the contract: everything past it is your kitchen, and no one else's business.
