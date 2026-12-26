---
title: "How DNS Actually Works: Resolution, Records, and TTLs"
---

Substrate. Networking, Reaching a Server. How DNS Actually Works: Resolution, Records, and TTLs.

[pause 1]

It's migration day. You've moved the API to new infrastructure, updated the A record to the new IP, and confirmed it with dig. An hour later, monitoring shows half your traffic still arriving at the old server. Nothing is broken. This is the Domain Name System (DNS) working exactly as designed, and it will keep misbehaving until the machinery underneath makes sense.

In From URL to Endpoint we treated DNS as a single step: a name goes in, an IP comes out. This article opens that box. Everything inside it hangs on four questions about that answer: who gives it, what it contains, how long it lives, and who controls it. Walk those four in order, and waiting for DNS to propagate turns out to be a myth with a precise replacement, and the migration-day mystery above gets an exact explanation and a fix.

## A Name Is a Path Through a Tree.

DNS is not a lookup table on some central server. It's a distributed, hierarchical database: a tree of zones, where each level only knows who to ask about the level below it.

Read api dot example dot com. right to left (that trailing dot is real; it's the root of the tree):

dot (root): Who runs it, 13 root server identities (eh to m), operated by 12 organizations, each served by many machines worldwide; What it knows, Which servers handle each top-level domain (TLD: com, org, io, and so on,).

com: Who runs it, The TLD registry (Verisign for com); What it knows, Which nameservers are authoritative for example dot com.

example dot com: Who runs it, Whoever the domain owner delegates to; What it knows, Every record in the zone: api, www, mail settings, and so on.

Each arrow down the tree is a delegation, expressed as name server (NS) records: I don't know api dot example dot com, but these servers do; go ask them. No single machine holds the whole database, which is exactly why DNS has survived at internet scale since the 1980s.

That's the map. The first of our four questions, who actually gives you an answer, is about the actors who walk it.

## Who Actually Answers: The Resolution Chain.

When your code asks for api dot example dot com, two very different kinds of servers get involved:

A recursive resolver does the legwork: your internet service provider's (ISP's), your cloud provider's, or a public one like 1 dot 1 dot 1 dot 1. It chases the delegation chain on your behalf and caches what it learns. An authoritative server holds the actual records for a zone. It doesn't chase anything; it is the answer.

Your machine finds its recursive resolver through slash etc slash resolv dot conf, with one modern twist. On most current Linux distributions that file names 127 dot 0 dot 0 dot 53, a local caching stub run by systemd-resolved, which forwards to the real resolver. resolvectl status shows the upstream servers it actually uses; on a host without systemd-resolved, slash etc slash resolv dot conf names them directly.

In the figure: DNS resolution. Your app asks for api dot example dot com. The OS stub resolver checks slash etc slash hosts, then its cache; a hit stops there. Otherwise it asks the recursive resolver from slash etc slash resolv dot conf, which does the legwork: it asks a root server, which points to the com TLD servers; the com TLD server points to the authoritative server for example dot com; the authoritative server answers api dot example dot com equals 203.0.113.10. The answer returns down the chain and is cached at every layer for its TTL.

The recursive resolver only walks the full chain on a cache miss. Most queries never leave it; the answer is already cached from someone else's lookup. That cache is what makes DNS fast, and it's also the entire reason your migration-day traffic split in half.

You can watch the full chain yourself:

Dig trace api dot example dot com. trace makes dig act like a recursive resolver: it starts at the root and follows each delegation itself, so no resolver cache shapes the answer. (It asks your local resolver only for the list of root servers.)

Reading the trimmed output top to bottom, you're watching the tree from the previous section answer level by level: the root servers say who handles com; the com TLD servers hand over example dot com's nameservers; and the final line is the authoritative answer: the only record here that came from servers you control.

## The Records You'll Actually Touch.

So much for who answers. Question two, what the answer contains, is the zone itself: a collection of records, and these are the types that matter for putting a service on the internet:

A: Maps, name to IPv4 address; You'll touch it when, Pointing a domain at a server or load balancer.

AAAA: Maps, name to IPv6 address; You'll touch it when, Same, for IPv6.

CNAME (canonical name): Maps, name to another name; You'll touch it when, Aliasing www dot example dot com to example dot com, or a name to a cloud load balancer's hostname.

NS: Maps, zone to its authoritative servers; You'll touch it when, Delegating a domain (or subdomain) to a DNS host.

SOA (start of authority): Maps, zone to its metadata; You'll touch it when, Rarely by hand, but its serial number and negative-cache TTL affect you (more below).

TXT: Maps, name to arbitrary text; You'll touch it when, Proving domain ownership: ACME certificate challenges, SPF (Sender Policy Framework) and DKIM (DomainKeys Identified Mail) for mail.

MX (mail exchanger): Maps, domain to mail servers; You'll touch it when, Setting up email, never your app traffic.

CAA (Certification Authority Authorization): Maps, domain to CAs allowed to issue; You'll touch it when, Limiting which certificate authorities may issue for your names.

Two rules that bite people constantly:

A CNAME cannot coexist with other records at the same name. That's why the zone apex (example dot com itself) usually can't be a CNAME to your load balancer; DNS hosts offer workarounds (ALIAS or ANAME records) precisely because of this rule. TXT records are how machines prove you own a name. When certificate issuance is automated with the ACME (Automatic Certificate Management Environment) DNS-01 challenge, the certificate authority verifies domain ownership through exactly these records.

## TTLs: Why Propagation Is a Myth.

Question three, how long an answer lives, is the one the migration-day mystery hangs on. Every DNS answer carries a TTL (time to live): the number of seconds any cache is allowed to keep serving it. When you wait for DNS to propagate, nothing is being pushed anywhere. You are simply waiting for every cache on the planet that holds your old record to hit its TTL and expire it.

Two things do travel between servers, and neither explains the migration-day split. Inside your DNS host, a changed zone is copied from the primary server to its secondaries (they compare the SOA serial number), usually within seconds. And a change of nameservers at the registrar waits on the TLD's own NS records, which often carry TTLs of a day or two. Record edits, the everyday case, are pure cache expiry.

Dig noall answer api dot example dot com. The second column of the answer (287) is the remaining TTL at this resolver; this record was cached 13 seconds ago with a TTL of 300.

Dig noall answer api dot example dot com. Ask again and it's lower (241). When it hits 0, the resolver re-queries the authoritative server and picks up your change.

This is why your migration split traffic: resolvers that happened to cache the old A record kept serving it until their copy expired. Different resolvers cached it at different times, so the old IP faded out gradually instead of switching cleanly.

Because staleness is just arithmetic on the TTL, the professional playbook follows directly from the mechanism:

Before the change, at least one old TTL in advance, lower the record's TTL (say, from 3600 to 60). The old TTL governs how long the old value can live in caches: with a 3600-second TTL, one hour after you lower it, every cache on the planet holds the 60-second version. Make the cutover. Worst-case staleness is now 60 seconds, not an hour.

After it settles, raise the TTL back up. Low TTLs mean more queries hitting your authoritative servers and slower lookups for clients; they're a migration tool, not a permanent setting.

A warning: NXDOMAIN gets cached too.

Resolvers also cache negative answers (NXDOMAIN, non-existent domain) for a duration set in the zone's SOA record. If you query a subdomain before creating its record, you can cache the failure and then stare at NXDOMAIN for minutes after the record exists. Create first, query second.

## Where Your Records Actually Live.

The last question, who controls the answer, is where add a DNS record involves up to three different parties, and knowing which one owns what saves real confusion:

The registrar is where you bought the domain. Its one DNS job is telling the TLD which nameservers are authoritative for your zone: the NS delegation. You touch it when changing DNS hosts, and almost never otherwise. The DNS host runs the authoritative servers for your zone. This is where records get added and edited. It might be a managed service (Route 53, Cloudflare) or servers you run yourself, typically BIND9, the software that has served much of the internet's DNS for decades.

The zone is the actual data: your A, CNAME, and TXT records, plus the SOA and NS records describing the zone itself.

The registrar and DNS host are often the same company, which hides the distinction until the day you migrate DNS hosts and discover the registrar's NS records are the thing that needed changing.

The same split governs DNSSEC (DNS Security Extensions), which signs a zone's records so resolvers can detect forged answers. The DNS host signs the zone; the registrar publishes a delegation signer (DS) record in the TLD that vouches for those signing keys. Plain DNS has no such check, so a resolver can be fed a forged answer. Enable DNSSEC where your DNS host supports it, and change DNS hosts with care once it's on: a DS record left pointing at the old host's keys makes validating resolvers reject the whole zone. dig dnssec example dot com shows the signatures, and the ad (authenticated data) flag in a validating resolver's reply means they checked out.

## Why This Matters for Platform Work.

The four questions turn DNS from folklore into something you can reason about on a schedule:

Cutovers become schedulable instead of scary. TTL math tells you exactly when a change is fully live, so did DNS propagate yet? becomes the old TTL was 300, it's been 6 minutes, we're done. You know which layer to interrogate. dig against your default resolver shows the cached world; dig trace (or querying the authoritative server directly with dig ns1 dot example-dns dot com) shows the true one. Disagreement between them is a countdown, not a mystery.

DNS is the first dependency of everything else. Monitoring, service discovery, certificate issuance, and every outbound call assume resolution just works, so when DNS wobbles, systems above it fail in ways that point everywhere except DNS. Knowing this layer keeps it on your suspect list.

Running Kubernetes? You already operate all of this.

The cluster DNS your Pods use (CoreDNS) answers authoritatively for the cluster-internal zone where Services get their names, forwards everything else to an upstream resolver, and caches answers on TTLs: this article's machinery in miniature. One addition bites in production: each Pod's slash etc slash resolv dot conf lists cluster search domains with options ndots port 5, so a name with fewer than five dots (api dot example dot com) is first tried against every search domain. That costs several failed lookups per external call; a trailing dot (api dot example dot com.) marks the name as complete and skips them.

## Common Scenarios.

Each of these is one of the four questions in disguise:

'I changed the record, users see the old IP'.

Not broken, just cached. Check the remaining TTL your resolver holds (dig noall answer), and compare against the authoritative answer (dig trace). If authoritative is right, the rollout is just caches expiring on schedule. The lesson for next time: lower the TTL an old-TTL ahead of the change.

'New subdomain works for everyone but me'.

You queried it before the record existed and your resolver cached the NXDOMAIN. Negative caching expires like any other TTL. Or sidestep it: ask a different resolver (dig 1 dot 1 dot 1 dot 1 new dot example dot com) to confirm the record is really live.

'Bought a domain, nothing resolves'.

Records live in a zone, but the tree has to reach that zone. If the registrar hasn't set your DNS host's nameservers in the NS delegation, authoritative servers full of correct records will never be asked. dig trace shows exactly where the chain dead-ends.

## Key Takeaways.

Hierarchy: DNS is a tree of zones; each level delegates down via NS records.

Recursive versus authoritative: Resolvers chase and cache answers; authoritative servers are the answer.

Cache miss path: Root to TLD to authoritative; walk it yourself with dig trace.

TTL: How long caches may serve an answer; the only clock behind propagation.

Cutover playbook: Lower TTL one old-TTL early, then change record, then raise TTL after.

Negative caching: NXDOMAIN answers are cached too; create records before querying them.

Registrar versus DNS host: Registrar owns the delegation (and the DNSSEC DS record); the DNS host's zone owns your records.

DNS stops being spooky the moment you see it as a tree of delegations with caches at every layer. Records don't propagate; caches expire, and TTLs tell you exactly when. Four questions: who answers, with what, for how long, controlled by whom. Every DNS mystery you'll meet, from a stale record at 2am to a brand-new domain that won't resolve, is one of them in disguise.
