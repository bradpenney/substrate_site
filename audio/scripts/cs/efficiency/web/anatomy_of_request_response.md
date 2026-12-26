---
title: "Anatomy of an HTTP Request and Response"
---

Substrate. Computer Science, Web, APIs and Security. Anatomy of an HTTP Request and Response.

[pause 1]

Strip away the libraries and an HTTP request is a few lines of text in a rigid shape: a method, a path, some headers, maybe a body, answered by a status code and the same shape in reverse. Everyday API work touches every part (reading a 404, setting Content-Type, putting JSON in the body), but what each part is for usually goes unexamined, and that gap opens the moment someone defines endpoints for others to build against.

There are only a handful of parts, each with a fixed job, and together they spell out the API contract: the contract is written, quite literally, in these slots. This page takes the request apart piece by piece, then the response and its status codes, and maps the whole thing back onto the contract.

This is the detailed view of each arrow in the request or response lifecycle.

In the figure: A raw HTTP request and response, side by side with a server. The request: POST slash orders HTTP slash 1 dot 1 is the method and path; Host: api dot example dot com, Authorization: Bearer abc123 and Content-Type: application slash json are headers; a blank line ends the headers; the body is product id: 7, quantity: 2. The response has the same shape: HTTP slash 1 dot 1 201 Created is the status; Content-Type: application slash json and Location: slash orders slash 88 are headers; then a blank line and the body id: 88, product id: 7, quantity: 2, status: pending.

## A Request Has Four Parts.

In HTTP/1.1, a request is text with a rigid structure. Here's a real one:

Four parts:

The method (POST): what kind of action is wanted. The path (slash orders): which resource the action targets. The headers (Host, Authorization, Content-Type, Content-Length): metadata about the request. Content-Length gives the body's size in bytes (32 here), so the server knows where the message ends; HTTP clients compute it automatically.

The body (the expression on the page): the data being sent (not every request has one).

The empty line matters: it's how the parser knows the headers are over. On the wire, every line ends with a carriage return and line feed (r n). That's the HTTP/1.1 form; HTTP/2 and HTTP/3 carry the same parts as binary frames, with the method and path sent as pseudo-headers (colon M E T H O D, colon P eh T H), so the anatomy below holds for every version even though the bytes differ.

## Where You Might Have Seen This.

Every request built in Postman is these four parts in a graphical interface: the method dropdown, the URL bar, the Headers tab, and the Body tab. curl dash V shows the same parts as text.

## The Method: What Action.

The method (or verb) tells the server what kind of operation the client intends. Methods map cleanly onto the things any API does to a resource:

GET: Intent, Read; must not change server state; Example, GET slash orders slash 88.

POST: Intent, Create something new; Example, POST slash orders.

PUT: Intent, Replace a resource wholesale; Example, PUT slash orders slash 88.

PATCH: Intent, Modify part of a resource; Example, PATCH slash orders slash 88.

DELETE: Intent, Remove a resource; Example, DELETE slash orders slash 88.

Two properties matter enough to design around:

Safe: GET must not change server state. A GET that deletes something is a contract violation that eventually causes damage, because web crawlers and link prefetchers issue GETs freely. Idempotent: calling it repeatedly has the same effect as calling it once. GET, PUT, and DELETE are idempotent; POST generally isn't (two POST slash orders calls make two orders). This decides whether a client can safely retry after a timeout. The production fix for non-idempotent POSTs is an idempotency key: the client sends a unique key with the request (often in an Idempotency-Key header), and the server recognizes a retry by it and returns the original result instead of acting twice.

A tip: Idempotent is not identical response.

Idempotent means the server state ends up the same, not that every call gets the same response. DELETE slash orders slash 88 typically returns 204 the first time and 404 the second (it's already gone): the resulting state is identical, the status code isn't.

## The Path: Which Resource.

The path names the thing being acted on. Good APIs treat paths as nouns (resources), with the method supplying the verb:

GET slash users slash 42 slash orders: read the orders belonging to user 42. POST slash users slash 42 slash orders: create a new order for user 42.

POST slash create Order works mechanically but fights the design: the verb belongs in the method, not the path. Combine method and path and the result reads as a sentence: DELETE slash orders slash 88 is delete order 88.

## Headers: Metadata About the Message.

Headers are key-value pairs that describe the message without being the message. They're how the request and response negotiate how to talk. The ones that come up constantly:

Content-Type: Direction, both; What it does, Declares the body's format (application slash json) so the other side parses it correctly.

Authorization: Direction, request; What it does, Carries the credential proving who's asking.

Accept: Direction, request; What it does, Send me back this format.

Cache-Control: Direction, response; What it does, How long this response may be reused.

Set-Cookie: Direction, response; What it does, Hands the client a cookie (for example, a session ID).

A request that sends JSON but omits Content-Type application slash json is a common cause of the server rejected my perfectly good body: it sent the data without telling the server how to read it.

## The Body: The Payload.

The body is the actual data. Requests that send data (POST, PUT, PATCH) carry a body; GET and DELETE usually don't. Responses carry a body too: the requested resource, or an error explaining what went wrong. The body's format is whatever Content-Type promised, which for most APIs is JSON.

## A Response Has the Same Shape, Plus a Status Code.

The server answers with a mirror structure, led by the part you read first:

Status code (201 Created): the headline, what happened. Headers (Content-Type, Content-Length, Location): metadata about the answer; Location points at the newly created resource. Body: the resulting resource, or an error.

## Status Codes Come in Families.

There's no need to memorize dozens of codes: learn the five families by their first digit, then a handful of specifics.

1xx: Meaning, Informational; Common codes, (rare).

2xx: Meaning, Success; Common codes, 200 OK, 201 Created, 204 No Content.

3xx: Meaning, Redirection; Common codes, 301 Moved Permanently, 304 Not Modified.

4xx: Meaning, Client error: the request was wrong; Common codes, 400, 401, 403, 404, 429.

5xx: Meaning, Server error: the server failed; Common codes, 500, 502, 503, 504.

The single most useful distinction is 4xx versus 5xx: a 4xx says fix the request (bad input, missing auth, wrong URL), while a 5xx says the server failed; a retry might succeed (safe for idempotent requests). Confusing the two, such as returning 500 when the user simply sent bad input, sends everyone debugging in the wrong direction.

A few worth knowing well:

400 Bad Request: malformed input. 401 Unauthorized: not authenticated (the server doesn't know who's asking), and the response should say how to authenticate in a WWW-Authenticate header. Misnamed; it really means unauthenticated. 403 Forbidden: authenticated but not allowed. (The 401/403 split is exactly authentication versus authorization.)

404 Not Found: no such resource. 429 Too Many Requests: rate-limited, often with a Retry-After header saying when to try again. 500 Internal Server Error: unhandled server-side failure. 502 Bad Gateway, 503 Service Unavailable, 504 Gateway Timeout: common when something in front of the app (a proxy or gateway) got a bad answer from it, has no healthy backend, or gave up waiting; see reverse proxies and API gateways.

## This Is the Contract, Made Concrete.

Recall the three parts of the contract: address, request shape, response shape. The anatomy is those parts:

Address equals method plus path. Request shape equals headers plus body. Response shape equals status code plus headers plus body.

Designing an endpoint comes down to deciding, for each operation: which method and path, which headers and body the client must send, and which status codes and body come back. Written down, those decisions are the contract (and an OpenAPI document is exactly that, in a machine-readable format).

## Why This Matters for Production Code.

Each part of the anatomy carries production weight:

Right method, right semantics. Using GET for reads (safe, cacheable) and POST for creates matters in practice: caches, proxies, and browsers make real decisions based on the method. Honest status codes are an API's error language. Returning 200 OK with open brace error colon dot dot dot close brace in the body forces every client to parse the body to learn it failed, defeating every tool that keys off status. Return 4xx/5xx so failures are visible to monitoring, retries, and humans.

Headers are where security and content negotiation live. Many why won't this request work? mysteries turn out to be a missing or wrong header (Content-Type, Authorization, Accept) rather than a broken body.

## Key Takeaways.

Four request parts: Method, path, headers, body.

Method equals verb: GET or POST or PUT or PATCH or DELETE; mind safe and idempotent.

Path equals noun: Name resources; let the method supply the action.

Headers equals metadata: Content-Type, Authorization, Accept carry the how.

Status families: 2xx ok, 3xx redirect, 4xx your fault, 5xx server's fault.

Anatomy equals contract: Address plus request shape plus response shape, made concrete.

An HTTP message is four parts with fixed jobs (an action, a target, some metadata, and a payload), answered by a status code, more metadata, and a payload. That structure is the vocabulary an API contract is written in, and with the anatomy in hand, designing an endpoint becomes deciding what goes in each slot.
