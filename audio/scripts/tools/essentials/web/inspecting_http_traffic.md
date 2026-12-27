---
title: "Seeing API Traffic: curl -v and the Network Tab"
---

Substrate. Dev Tools, Reading Data. Seeing API Traffic: curl -v and the Network Tab.

[pause 1]

Curling an API, reading the JSON, checking the status code, moving on: that's the routine. But when something's wrong (a 401 that's hard to explain, a request that works in curl but not the browser, a redirect that wasn't expected), the body of the response tells you almost nothing. The answer is in the parts you usually don't look at: the headers, the handshake, the redirects, the preflight.

This page assumes basic curl and is about learning to see: using curl and the browser's DevTools to make the hidden parts of a request visible. It covers the diagnostic flags, a verbose transcript line by line, flags for specific layers, the browser's Network tab, and the credential leaks these tools make easy.

If the concepts underneath (methods, headers, status families) are fuzzy, the Anatomy of an HTTP Request and Response in the Computer Science section is the companion read. Here we make those parts observable on real traffic.

## Quick Start: The Flags That Reveal Everything.

Three curl flags turn a silent request into a full transcript, and between them they answer most what did the API actually say? questions without leaving the terminal.

Curl dash V api dot example dot com slash orders. dash V (verbose) shows the entire conversation: DNS, TLS handshake, request headers sent (greater than), response headers received (less than), then the body.

Curl dash I api dot example dot com slash orders. dash I includes the response headers above the body: lighter than dash V when only the response side matters.

Api dot example dot com slash orders. dash W (write-out) prints just the fields asked for (here only the status code), which suits scripts and health checks.

## Reading a Verbose Request, Line by Line.

The power of dash V is that it labels who said what. Lines starting with star are curl's own notes (connection, TLS), greater than is what curl sent, and less than is what the server returned. Trimmed output from curl 8.18, with the token redacted:

DNS resolved the host, and curl is connecting to port 443.

The TLS handshake succeeded: TLS 1.3, with a hybrid post-quantum key exchange (X25519MLKEM768). If TLS were broken, the transcript would stop here, before any HTTP.

The certificate the server presented: useful for spotting hostname mismatches, or which hop terminates TLS.

The request line curl sent: method, path, protocol. curl negotiates HTTP/2 over HTTPS when the server supports it (HTTP/2 header names arrive in lowercase).

The headers curl sent: confirm the Authorization header actually went out. In real output the token appears in full, here and again in curl's HTTP/2 notes.

The status line: 401, an authentication failure.

The response header that explains why: invalid token. This line is invisible without dash V or dash I, and it's the actual answer.

Only now, the body, which on its own says less than the headers did.

The body said token expired, but the headers (WWW-Authenticate, the 401 status) told the real story. Most API debugging happens above the body, in four layers that come before it:

In the figure: The five layers of an HTTP request as curl dash V shows them, each with a line from the example: 1, DNS lookup, Trying 203 dot 0 dot 113 dot 10 port 443; 2, TLS handshake and certificate, Server certificate: CN equals api dot example dot com; 3, the headers curl sent, marked, such as Authorization: Bearer abc123; 4, the status and headers received, marked, such as WWW-Authenticate: Bearer error equals invalid token, the real answer: a 401 and why; 5, the response body, error:token expired, which is all a plain curl shows.

dash V shows every layer; a plain response only ever shows the last one.

Danger: Verbose output contains your credentials.

curl dash V prints every request header, including Authorization and Cookie, in plain text, and dash dash trace writes them to a file. Redact tokens before pasting a transcript into a ticket, chat, or AI assistant, and never run dash V in a CI job whose logs others can read. Pass tokens from a variable or a file (dash capital H headers dot txt), not literally on the command line, where shell history and ps can see them.

## Inspecting Specific Layers.

Different problems hide in different layers, so match the flag to the question:

Confirm what you're sending.

Why it matters: a common cause of auth doesn't work is a header that never left, often because dollar TOKEN was empty.

Check the greater than lines: did your header actually go out, spelled correctly?

Follow redirects.

Why it matters: a silent 301/302 can drop headers, and turns a POST into a GET.

Curl dash V dash capital L example dot com slash api.

dash capital L follows redirects; dash V shows each hop, including an http, then https upgrade. curl drops Authorization when a redirect changes the host, the port or the scheme, so even an http, then https upgrade on the same host loses it; dash dash location trusted overrides that, and sends the credential to whatever host the redirect names.

Send a real POST.

Why it matters: reproduce a write the way the app does it.

dash dash json (curl 7.82 or more) sends the body as a POST with Content-Type application slash json and Accept application slash json. Plain dash D sends Content-Type application slash x-www-form-urlencoded, a common cause of a valid JSON body being rejected.

Measure the timing.

Why it matters: separate slow DNS or TLS from a slow app.

Each value is cumulative seconds since the start: name resolution, TCP connect, TLS done, first response byte (TTFB), and total. The gap between tls and ttfb is the server's own processing time plus one network round trip.

## The Browser's Network Tab: Seeing What curl Can't.

curl shows the request you construct. Some problems only exist in a real browser: most famously CORS and the automatic requests browsers make on their own. For those, open DevTools, then Network (F12 in the Chrome or Firefox browser).

What the Network tab shows that curl won't:

Every request the page made, including ones your code didn't explicitly write (analytics, redirects, and crucially OPTIONS preflight requests the browser sends before cross-origin calls). CORS failures, with the blocked request marked and the missing Access-Control-Allow- star header named in the console.

The full request or response per row: click any request to see its headers, payload, status, timing, and response, the GUI equivalent of curl dash V.

A tip: The 'works in curl, fails in the browser' workflow.

When an API works in curl but fails in the browser, the most common cause is CORS, a browser-only rule curl doesn't enforce (others are cookies withheld by Same Site, mixed HTTP or HTTPS content, and browser extensions). Reproduce it in the Network tab: look for a red request, check the Console for the CORS message, and look for a preceding OPTIONS request. Together they point to a server CORS-header problem, not a curl-reproducible bug. Right-click any request to Copy as cURL to turn a browser request back into a terminal command to iterate on.

When neither tool can see the traffic (another program's requests, a service talking to a database, or a protocol below HTTP), the next tools are an intercepting proxy such as mitmproxy for HTTP(S) a program sends through it, and packet capture with tcpdump or Wireshark for everything on the wire (encrypted payloads stay unreadable without the session keys).

## Why This Matters for Platform Work.

Reading the full conversation pays off in three ways:

It collapses guesswork during incidents. The API is broken becomes a precise question: did DNS resolve? did TLS negotiate? what status and headers came back? Each is one flag away, so you bisect instead of speculate. It distinguishes layers fast. curl dash V failing at the TLS line is a certificate problem; a clean handshake but a 401 is an auth problem; a 502 is a gateway or backend problem. The fix for a TLS error is never dash K (dash dash insecure), which turns off certificate checking and hides exactly the problem being diagnosed; point curl at the right CA with dash dash cacert instead.

It bridges the front-end or back-end divide. When a front-end dev reports a failure you can't reproduce in curl, the Network tab is the shared ground where you see their browser's view (preflights, CORS, dropped credentials) and fix the right thing.

## Common Scenarios.

Three scenarios account for many of the requests worth inspecting:

Mysterious 401.

The body just says unauthorized. Run curl dash V and read two things: the greater than lines (did your Authorization header actually send, and is it spelled right?) and the less than WWW-Authenticate header (the server's reason: expired, malformed, wrong scheme). The cause is almost always in those header lines, not the body.

Headers vanish after a redirect.

Auth works against the final URL but fails against the public one. curl dash V dash capital L reveals a 301/302 in between, and curl drops the Authorization header when the redirect changes the host, port or scheme (browsers do too when the origin changes). Fix the client to call the final URL directly.

Browser-only failure.

curl returns 200, the app shows an error. Open DevTools to Network, find the red request, read the Console. A CORS message plus a preceding OPTIONS confirms a server-side CORS config issue, invisible to curl by design.

## Key Takeaways.

curl dash V: Full transcript: DNS, TLS, sent headers (greater than), received headers (less than), body.

curl dash I: Response headers above the body; lighter than dash V.

curl dash W: Print just the fields you ask for (status code, timings); script-friendly.

Credentials in output: dash V and Copy as cURL include tokens and cookies; redact before sharing.

Never dash K: Fix the CA with dash dash cacert instead of disabling verification.

Read the headers: Most API failures are explained above the body, not in it.

Network tab: Sees browser-only traffic: preflights, CORS, dropped credentials.

Copy as cURL: Turn a real browser request into a terminal command you can iterate on.

Speaking curl is the easy part; this is about listening as well as talking. The headers, the handshake, the redirects, the preflights: they're all right there the moment dash V gets added or the Network tab opens. Reading the whole conversation instead of just the body is what turns an API running on faith into a system that can actually be seen.
