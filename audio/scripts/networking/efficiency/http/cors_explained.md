---
title: "CORS Explained: The Front-End/Back-End Border"
---

Substrate. Networking, HTTP and Gateways. CORS Explained: The Front-End or Back-End Border.

[pause 1]

An API works perfectly: curl returns 200 OK, and so does Postman. Then a front-end developer wires it into a web app, and the browser console fills with red:

Access to fetch at 'the address on the page from origin 'the address on the page has been blocked by CORS policy.

Nothing about the API changed. curl and Postman still work. Only the browser refuses. This is one of the most confusing things about the front-end or back-end border, because CORS (Cross-Origin Resource Sharing) is a browser rule rather than an API rule, and the two tools developers test with don't enforce it.

This article walks that border in order: what the browser is protecting, why curl is exempt, exactly which server response unblocks the call, and the one thing CORS was never designed to stop.

## The Foundation: The Same-Origin Policy.

Browsers enforce a deep security rule called the Same-Origin Policy (SOP): by default, JavaScript running on one origin may not read responses from a different origin. An origin is the triple scheme plus host plus port, and all three must match.

app dot example dot com: URL it calls, app dot example dot com slash data; Same origin?, Yes.

app dot example dot com: URL it calls, api dot example dot com slash data; Same origin?, No: different host.

app dot example dot com: URL it calls, app dot example dot com slash data; Same origin?, No: different scheme.

app dot example dot com: URL it calls, app dot example dot com port 8443; Same origin?, No: different port.

Why does the browser care? Because it carries your ambient credentials (cookies, sessions) and sends them automatically. Without SOP, any malicious site you visited could run JavaScript that calls bank dot example, ride your logged-in session, and read your balance. SOP is what stops attacker dot example from quietly reading another site's data with your identity. It's one of the foundations of web security.

A tip: Why curl and Postman 'work'.

curl and Postman are not browsers. They have no logged-in user, no ambient cookies to protect, and no Same-Origin Policy. So they happily call any origin, which is exactly why the API works everywhere except the browser. CORS problems are invisible to your usual testing tools, and that's the root of the confusion.

## CORS Is the Permission System That Relaxes SOP.

The Same-Origin Policy is a sensible default, but real apps legitimately need cross-origin calls: a front end on app dot example dot com should be able to call its API on api dot example dot com. CORS is the controlled mechanism for the server to say these specific other origins are allowed to read my responses.

The critical mental shift: CORS is the server granting permission, enforced by the browser. The server attaches headers that say who's allowed; the browser reads those headers and decides whether to let the page's JavaScript see the response. If the headers don't grant permission, the browser blocks the response, even though the request may have already reached your server and run. That last clause matters later, when we get to what CORS can't stop.

In the figure: CORS: the server grants permission and the browser enforces it. Java Script on app dot example dot com calls api dot example dot com, and the browser adds an Origin header. The server handles the request and responds, possibly with Access-Control-Allow-Origin. Back in the browser, if the header allows this origin, the response is handed to the Java Script; if it is missing or mismatched, the browser blocks it with a CORS error. The request already reached the server: CORS only decides whether Java Script may read the response.

## The Header That Unblocks It.

The browser sends an Origin header announcing where the page came from. The server grants access by echoing back an Access-Control-Allow-Origin header:

If Access-Control-Allow-Origin matches the page's origin (or is the wildcard star), the browser releases the response to the JavaScript. If it's absent or doesn't match, the browser throws the CORS error, regardless of the status code. A 200 OK with no CORS header still gets blocked.

This is why the fix is always on the server, never the front end. When the server allows more than one origin, it checks the incoming Origin against an allow-list and echoes back the one that matched, and it must also send Vary Origin. Without that header, a cache or content delivery network (CDN) in front of the API can store the response granted to one origin and replay it to another, which breaks the second origin or grants it access it shouldn't have. The front-end developer can't make the browser ignore CORS; only the server can send the header that grants permission.

## Preflight: The Request You Didn't Know You Made.

Here's the part that mystifies people: sometimes the browser sends an extra request before the real one. For anything beyond a simple request (a PUT or DELETE or PATCH, a custom header like Authorization, or a JSON (JavaScript Object Notation) content type), the browser first sends an OPTIONS preflight to ask permission before sending the real request. Why does JSON count as non-simple? A plain HTML form (which predates fetch) can only send three content types, application slash x-www-form-urlencoded, multipart slash form-data, and text slash plain, so the browser treats those as simple and anything else, including application slash json, as needing permission first.

Only if the preflight is approved does the browser send the actual DELETE. This is why your server must handle OPTIONS on CORS-enabled routes: if OPTIONS returns a 404 or 405, the real request never even fires, and the developer sees a baffling error about a request they never wrote. Access-Control-Max-Age lets the browser cache the approval so it doesn't preflight every call (browsers cap it: Chrome at two hours, Firefox at a day).

A warning: A redirect on the preflight kills the request.

The browser will not follow a 3xx redirect returned to an OPTIONS preflight; it treats it as a CORS failure and stops. This bites surprisingly often when an API redirects slash orders to slash orders (trailing slash): the preflight gets a 301, the browser blocks it, and the real request never fires. Answer the preflight with a 2xx directly on CORS-enabled routes, with no redirect.

In the figure: A CORS preflight. Before a non-simple request, the browser sends OPTIONS slash orders, asking whether it may DELETE with auth. The server answers 204 with Allow-Methods and Allow-Headers: yes. Only then does the real request leave: DELETE slash orders slash 88, answered 200 with Allow-Origin.

## The Headers That Matter.

Six headers do all of CORS's work; one comes from the browser, five from the server:

Origin: Sent by, browser; Purpose, Announces the calling page's origin.

Access-Control-Allow-Origin: Sent by, server; Purpose, Which origin(s) may read the response.

Access-Control-Allow-Methods: Sent by, server; Purpose, Which methods are permitted (preflight).

Access-Control-Allow-Headers: Sent by, server; Purpose, Which request headers are permitted (preflight).

Access-Control-Allow-Credentials: Sent by, server; Purpose, Whether the page may read a response to a request that carried cookies.

Access-Control-Max-Age: Sent by, server; Purpose, How long the browser may cache the preflight approval.

One more header belongs beside them even though CORS doesn't define it: Vary Origin, whenever the allowed origin depends on the request.

A warning: The wildcard trap with credentials.

Access-Control-Allow-Origin star allows any origin. It's convenient, but it cannot be combined with Access-Control-Allow-Credentials true. The browser won't hand the page a credentialed response that was allowed by a wildcard, because that would let any site read data with a user's credentials: the exact attack SOP prevents. For credentialed requests you must echo back the specific requesting origin, not star. This pairing catches almost everyone the first time.

## What CORS Doesn't Stop: Cross-Site Request Forgery.

CORS controls whether a page may read a cross-origin response. It does not stop a simple request from being sent. A form on attacker dot example can still POST to api dot example dot com with application slash x-www-form-urlencoded, the browser attaches the user's cookies, and the server runs the action; the attacker just never sees the reply. That attack is cross-site request forgery (CSRF), and CORS headers were never designed to prevent it.

The defenses are separate and belong on any cookie-authenticated API:

Same Site cookies. Set Same Site equals Lax or Strict explicitly, and the browser leaves the cookie off most cross-site requests. (Chromium-based browsers default to Lax when no attribute is set; Firefox and Safari don't, so never rely on the default.) No state changes on simple requests. Accept only JSON bodies or a custom header on state-changing routes, so every cross-origin call has to pass a preflight first.

CSRF tokens where cookies must work across sites, so each state-changing request proves it came from your own page.

Bearer tokens sent in an Authorization header aren't ambient, so the browser never attaches them on its own; CSRF is a cookie problem. The OWASP CSRF Prevention Cheat Sheet covers the full set.

## Why This Matters for Platform Work.

CORS sits at the boundary between teams, which is why it generates so many tickets:

CORS errors are a server configuration task disguised as a front-end bug. The browser console blames the front end, but the resolution is always a server response header. Knowing this stops the cross-team finger-pointing: the front-end dev is reporting the problem, not causing it.

It explains the works in Postman, fails in the browser report you'll get constantly. Your testing tools don't enforce SOP. The first time someone says your API is broken but only in the app, CORS is the prime suspect. Misconfiguring it is a real security hole. Reflecting any origin back (echoing whatever Origin arrives) or pairing star with credentials can re-open the cross-site door SOP exists to close. CORS is an allow-list: widen access deliberately to known origins, never blanket-allow. And because it governs reads, not sends, it is no substitute for CSRF protection.

## Common Scenarios.

Three reports cover most CORS tickets, and each has a server-side fix:

'Works in Postman, not the browser'.

The request succeeds in Postman or curl but the browser shows a CORS error. The API is missing Access-Control-Allow-Origin for the front end's origin. Postman doesn't enforce SOP, so it never noticed. Fix: configure the server to return the allow-origin header for the front-end's origin. This is the most common CORS report of all.

A mysterious OPTIONS 404.

Logs show an OPTIONS slash orders returning 404 or 405, and the real request never arrives. The route doesn't handle preflight. The browser asked permission, got rejected, and refused to send the actual request. Fix: ensure the framework or gateway answers OPTIONS with the appropriate Access-Control-Allow- star headers (most CORS middleware does this automatically once enabled).

Cookies not being sent cross-origin.

Auth works same-origin but the session cookie isn't sent cross-origin. Two things must align: the client must opt in (the expression on the page) and the server must send Access-Control-Allow-Credentials true with a specific (non-wildcard) Access-Control-Allow-Origin. Without the first, the cookie is never sent. Without the second, it's sent, and the browser withholds the response from the page.

## Key Takeaways.

Same-Origin Policy: Browsers block cross-origin reads by default to protect ambient credentials.

Origin: scheme plus host plus port: all three must match to be same origin.

CORS: The server grants cross-origin permission; the browser enforces it.

curl or Postman exempt: No SOP, then no CORS, then works everywhere but the browser.

Preflight: Browser sends OPTIONS first for non-simple requests; the server must answer it.

Fix is server-side: Access-Control-Allow- star headers from an allow-list, plus Vary Origin; never reflect arbitrary origins with credentials.

Not CSRF protection: CORS governs reading responses; Same Site cookies and CSRF tokens stop forged sends.

CORS feels like the browser fighting you, but it's the browser protecting your users, refusing to let arbitrary sites read with their credentials behind their backs. Once you see that the Same-Origin Policy is the default, CORS is the server's way to relax it on purpose, and curl or Postman simply don't play the game, the red console errors stop being a mystery and become a one-line server header. That's the front-end or back-end border, finally drawn in ink.
