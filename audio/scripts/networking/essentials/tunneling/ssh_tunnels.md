---
title: "SSH Tunnels: One Connection Carrying Another"
---

Substrate. Networking, Reaching a Server. SSH Tunnels: One Connection Carrying Another.

[pause 1]

A database is listening on localhost inside a private subnet, and the one approved way in is SSH to a jump host in that subnet. Opening the database to the network would widen its exposure for one engineer's afternoon of debugging. This is what a tunnel is for: reaching the database through the access you already hold, without opening anything new.

The word tunnel gets used loosely (a VPN tunnel, an SSH tunnel, a Proxy Jump tunnel), as if each were a different kind of connection. Here, it means one thing. This article starts from the one idea underneath, applies it through four SSH (Secure Shell) flags, then covers where each forwarded port listens and how to use tunnels without creating the exposure they were meant to avoid.

## The One Idea.

An SSH connection between your client and a server is already an encrypted, authenticated channel. A tunnel reuses that channel to carry other traffic: traffic that didn't ask to be encrypted, or traffic that has no other way to reach its destination. No second, separate connection gets opened for it.

In the figure: An SSH tunnel. Traffic from your machine, a database client, a browser or a second SSH session, rides inside an existing encrypted, authenticated SSH connection to an SSH server that can reach both sides, and continues from there to a destination you cannot reach directly. A direct connection is blocked by the firewall; the tunnel reuses the path SSH already has.

Nothing about the traffic itself changes. A PostgreSQL client still speaks the PostgreSQL wire protocol; a second SSH session is still SSH. What changes is the path it travels: inside a channel you already have, instead of a new one you'd otherwise need.

## Four Names for the Same Trick.

SSH exposes that one idea through four flags, each solving a different shape of I can't reach this directly. Each card says why you'd reach for it, then shows the command:

Local Forwarding (dash capital L).

Why it matters: A remote service, made to answer on your own machine as if it were local.

Ssh dash capital L 5432 localhost port 5432 db-host.

Point a local client at localhost port 5432; SSH carries the traffic to db-host, which connects to its own localhost port 5432. The destination in the middle is resolved from the server's side, not yours.

Remote Forwarding (dash capital R).

Why it matters: The reverse: a service running on your machine, made reachable from the remote server.

Ssh dash capital R 8080 localhost port 3000 remote-host.

A process on remote-host that connects to its own localhost port 8080 reaches your local port 3000.

Dynamic Forwarding (dash capital D).

Why it matters: Turns the tunnel into a full SOCKS proxy (the Socket Secure protocol) instead of one fixed port: each connection names its own destination, and the remote side makes it.

Ssh dash capital D 1080 remote-host.

Point a browser or curl dash dash socks5 hostname at localhost port 1080.

ProxyJump (dash capital J).

Why it matters: The traffic riding inside the tunnel is a second SSH connection, relayed through the first to reach a host that isn't directly reachable.

Ssh dash capital J user at jump-host user at 10 dot 0 dot 4 dot 122.

SSH Mastery in the Dev Tools section covers the config-file version (Proxy Jump) and jump-host setup in full.

The first three carry other protocols through SSH. Proxy Jump carries more SSH through SSH: same mechanism, one layer recursive.

## Where the Forwarded Port Listens.

Every forwarding flag opens a listening port somewhere, and which machine holds it is the part people get wrong. The figure puts the three forwarding flags side by side:

In the figure: Three SSH forwarding flags side by side. With ssh dash capital L 5432:db-internal:5432 jump-host, the port opens on your laptop at 127 dot 0 dot 0 dot 1 port 5432; traffic rides the SSH connection to jump-host, which connects onward to db-internal:5432. With ssh dash capital R 9000:localhost:3000 shared-host, the port opens on shared-host at 127 dot 0 dot 0 dot 1 port 9000; a process on shared-host connects to it, and the traffic rides back through the SSH connection to localhost:3000 on your laptop. With ssh dash capital D 1080 remote-host, a SOCKS proxy opens on your laptop at 127 dot 0 dot 0 dot 1 port 1080, and remote-host connects onward to whatever host the client names.

By default, every one of those ports binds to the loopback address (127 dot 0 dot 0 dot 1), so only processes on that same machine can connect. That default is a safety feature:

dash capital L and dash capital D listen on your laptop's loopback, so nobody else on your network can use your tunnel. Prefixing an address (dash capital L 0 dot 0 dot 0 dot 0 port 5432,) or adding dash G opens the port to your whole network; don't, unless that is the point. dash capital R listens on the server's loopback unless the server's sshd config sets Gateway Ports. So ssh dash capital R 8080 localhost port 3000 remote-host is reachable by processes on remote-host, not by anyone who can reach remote-host over the network. Server administrators usually leave Gateway Ports off for exactly this reason.

Port numbers on your side are yours to choose. If something already listens on local 5432, forward dash capital L 15432 localhost port 5432 and point the client at 15432.

## Using Tunnels Safely.

A tunnel moves traffic around the network controls your organization put in place, so the first check is policy, not the command line. Tunneling through an approved jump host to a system you're authorized to reach is ordinary engineering; using a tunnel to reach something you aren't authorized to reach is the same security violation by a different route. Before opening one, confirm the access is permitted, and prefer the approved path when one exists.

Then a few habits keep a legitimate tunnel from becoming the exposure:

Verify the host key on first connection. The fingerprint SSH shows the first time is the only thing proving you reached the real jump host; compare it with the one your team publishes rather than typing yes on reflex. Use keys with a passphrase, held in ssh-agent. A tunnel is only as trustworthy as the login that carries it.

Use dash capital J, not agent forwarding (dash capital eh), to reach hosts behind a jump host. With dash capital eh, anyone with root on the jump host can use your agent to log in as you for as long as you're connected. dash capital J never exposes the agent or the key on the intermediate host.

Treat dash capital R as publishing a service. Whatever you forward is reachable by every process on the remote host (and the wider network if Gateway Ports is on), with none of your laptop's firewall in front of it. Close tunnels you aren't using. For a tunnel with no shell, dash capital N skips the remote command, dash F backgrounds SSH after authentication (so a password prompt still works), and dash O Exit On Forward Failure equals yes makes SSH exit instead of silently running without the forward.

## Common Scenarios.

Each scenario below is one flag applied to a common request:

A Database With No Public Access.

The database only accepts connections from inside its own subnet, and that is the right design. If you're authorized to SSH into a jump host inside that subnet, local forwarding gets you a connection without changing the database's exposure:

The client believes it's talking to localhost. Every byte is actually crossing the SSH connection to jump-host first, which connects onward to db-internal. The hop from jump-host to db-internal is outside the tunnel, so it needs its own TLS (sslmode equals verify-full for PostgreSQL) if the database supports it.

Showing Someone a Local Build.

A teammate needs to see something running on your laptop, and it isn't deployed anywhere yet. Remote forwarding puts a port on a shared host in front of it:

Ssh dash capital N dash capital R 9000 localhost port 3000 shared-host.

Anyone logged in to shared-host can now curl localhost port 9000 and see your localhost port 3000, without you deploying anything. Close it (Ctrl plus C in that terminal) when the demo ends: until then, every user and process on that host can reach your dev server.

Routing Traffic From a Specific Location.

Sometimes outbound traffic has to originate from a specific network: testing what a service looks like from a particular region or office, say. Dynamic forwarding turns one SSH connection into a proxy for anything that supports SOCKS:

dash dash socks5 hostname sends the name through the proxy, so remote-host does the DNS lookup too. Plain dash dash socks5 resolves the name on your laptop first, which defeats the point when the service answers differently by location.

## Why This Matters for Platform Work.

All four flags turn the access you already hold into the access a task needs:

A tunnel reaches a system without widening its exposure. When you're authorized to reach a host inside the boundary through SSH, dash capital L gives you a working connection without opening the database or the service to the network, which is a smaller change than a firewall exception for one person's debugging session.

dash capital J chains without leaving key material lying around. A jump host that never sees your traffic in the clear, and never holds your private key or your agent, is the difference between we hop through a jump host and we hop through a jump host safely. The connection to the final target is still end-to-end from your machine.

Dynamic forwarding is a debugging tool, not just an escape hatch. Routing a single curl through dash capital D to see what a service looks like from another network's vantage point is often faster than standing up test infrastructure in that location. Every one of these is a normal SSH connection underneath. Nothing here needs special server-side software, a VPN (virtual private network) client, or admin rights beyond SSH access itself, which is why it works in locked-down environments, and why the policy check above matters.

## Key Takeaways.

The page has a table here, comparing flag, direction, listens on (by default), and carries.

Four flags, one idea: an SSH connection is a channel, and a channel can carry more than the shell session it was opened for. Once that clicks, dash capital L, dash capital R, dash capital D, and dash capital J stop being four things to memorize and become one trick, aimed at whichever direction the problem points, with the database from the opening reached through access you already held.
