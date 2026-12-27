---
title: "SSH Mastery: Beyond Simple Connections"
---

Substrate. Dev Tools, Living in the Terminal. SSH Mastery: Beyond Simple Connections.

[pause 1]

Platform teams routinely manage dozens of servers across several environments, some reachable only through a jump host. Typed by hand, every connection looks like ssh dash I home slash dot ssh slash prod-key dot pem ec2-user at 10 dot 0 dot 4 dot 122, and every private host takes two logins. The Secure Shell (SSH) client configuration removes nearly all of that.

SSH is the primary interface for remote platform work. This page covers connecting directly and through a jump host, setting up key-based authentication safely, the home slash dot ssh slash config file that turns long commands into short aliases, connection reuse, and three shortcuts worth knowing. Port forwarding gets a short treatment here; SSH Tunnels Explained in the Networking section covers it in depth.

## Installation.

Every major platform ships the OpenSSH client:

The page covers this for Linux, macOS, and Windows.

For Linux, the commands are on the page.

Now, for macOS.

OpenSSH comes with macOS. Check the version with:

Ssh dash capital V.

Now, for Windows.

Windows 10 (version 1809 and later) and Windows 11 include the OpenSSH client as an optional feature, installed by default on current builds. If ssh isn't found, add it from an elevated PowerShell:

The command is on the page.

Alternatively, use the client bundled with Git for Windows or WSL.

## The Basics: Direct and Jump-Host Connections.

ssh user at hostname connects you to hostname as user, prompting for a password or falling back to a key your agent already knows about. Point at a specific key file with dash I when it isn't:

The command is on the page.

Some servers aren't reachable directly, such as a database host that only accepts connections from inside the network. The route in is a jump host (also called a bastion host): one hardened, publicly reachable machine that every connection into the private network passes through. dash capital J chains the two hops into a single command instead of logging into the jump host and running ssh again from there:

The command is on the page.

The rest of this page removes the need to type either of those in full.

## Setting Up Key-Based Auth.

Set up once, a key pair replaces the password prompt and is more secure: a password can be guessed or phished, while a key proves possession of something the server can verify without ever seeing it. The verification is a cryptographic signature, not a shared secret; SSH: Signatures as Login in the Computer Science section explains the mechanism.Setting one up is three commands:

Generates a new key pair. ed25519 is the modern choice: smaller and faster than RSA at equivalent security. Set a passphrase when prompted; it encrypts the private key on disk, so a copied laptop backup or stolen file isn't a working credential.

Ssh-add home slash dot ssh slash id ed25519. Loads the key into the running agent, so the passphrase is typed once per session instead of on every connection.

Ssh-copy-id user at host. Copies the public key to the server's home slash dot ssh slash authorized keys, the one-time step that enables key login from then on. The public key was never a secret, so this is safe over any network, provided the host key check below was done properly.

Two related steps complete the setup:

Verify the host key on first connection. The first ssh to a new server shows its key fingerprint and asks whether to trust it. Typing yes without checking it defeats SSH's protection against impersonation; compare the fingerprint with one published by the server's owner (cloud consoles show it, and on the server ssh-keygen dash L F slash etc slash ssh slash ssh host ed25519 key dot pub prints it). A later REMOTE HOST IDENTIFICATION HAS CHANGED warning means stop and find out why, not delete the line from known hosts.

Disable password logins on servers you run. Once key login works, set Password Authentication no (and Kbd Interactive Authentication no) in slash etc slash ssh slash sshd config, check it with sudo sshd dash T, and reload sshd while keeping the current session open, so a mistake can still be fixed.

With authentication settled, the config file gives control over how each host connects: a short name instead of an IP, a specific key per server, jump hosts folded in.

## The Secret Weapon: home slash dot ssh slash config.

The SSH config file turns both patterns above, direct and jump-host, into named aliases with their own settings, so ssh prod-db or ssh internal-svc is all that needs typing.

Proxy Jump jump-host. Routes the connection through another host: the config-file equivalent of the dash capital J flag from the last section.

For each setting, ssh uses the first value it finds, reading top to bottom. A Host star block at the top would override every specific host below it (a User set there wins over prod-db's own), so general defaults go last. ssh dash capital G prod-db prints the settings a host actually resolves to.

The internal-svc entry does real work: the client connects to the jump host first, then rides that connection to the private host on the other side, all in one ssh internal-svc command.

In the figure: Proxy Jump across three networks. From your laptop, ssh internal-svc first opens an SSH connection to jump-host, the one machine reachable from outside. The session to internal-svc, 192.168.1.50 on the private subnet, rides inside that first connection and is encrypted end to end: the jump host forwards the bytes but cannot read them.

The second connection, to internal-svc, travels inside the first one, to the jump host. Only the jump host needs network access to both sides. None of this requires a manual two-step login; Proxy Jump folds the hop into the one command. (dash capital L, dash capital R, and dash capital D forwarding work the same way for non-SSH traffic; see SSH Tunnels Explained in the Networking section.) Identity File in the prod-db entry points at the key you set up in the last section, so each alias remembers which key goes with which host.

## Why SSH Mastery Matters for Platform Work.

Production networks are deliberately hard to reach: private subnets, bastions, and firewalls that allow only SSH. A well-kept config file makes that restricted network as easy to work in as a local one, without weakening any of the restrictions.

## Common Scenarios.

Three configurations come up constantly:

There are three to cover here: Local Port Forwarding, Agent Forwarding, and Persistent Connections (ControlMaster).

First: Local Port Forwarding.

Reach a remote service (a database or a web UI) as if it were running locally:

Ssh dash capital N dash capital L 5432 localhost port 5432 prod-db.

Point a local database client at localhost port 5432, and SSH carries the traffic to port 5432 on prod-db (dash capital N opens the tunnel without a remote shell). SSH Tunnels Explained covers which address each end listens on and how to keep tunnels safe.

Next: Agent Forwarding.

Agent forwarding (ssh dash capital eh) lets a remote session use the keys in the local agent, for example to git clone from the server. The private key never leaves the laptop, but anyone with root on that server can use the agent to authenticate as you for as long as the session is open.

Don't copy private keys to the server. Prefer Proxy Jump for reaching hosts behind a bastion: it needs no forwarding at all, because authentication to the inner host happens from the laptop. For Git on a server, use a read-only deploy key or a fetch over HTTPS with a scoped token.

If dash capital eh is unavoidable, use it only on hosts you trust, and add keys with ssh-add dash C so each use asks for confirmation.

Last: Persistent Connections (ControlMaster).

Each new SSH connection repeats the key exchange and authentication, a noticeable pause when a script runs many commands against one host. Connection multiplexing reuses one connection:

ssh doesn't create the socket directory; without it, connections fail with cannot bind to path. Keep it private: anyone who can use the socket can run commands on the remote host as you.

The first connection stays open in the background for 10 minutes after the last session closes, and later connections to the same host start instantly. Append this to the end of the file, with the other Host star defaults.

## Essential SSH Shortcuts.

Everything above covers connecting. These three come up less often, and each solves a specific problem: recovering from a session that's stopped responding, moving a file without separate file-transfer access, and letting a colleague reach something running locally.

The Escape Sequence.

A session to a frozen or unreachable server won't respond to exit. The escape sequence is handled by the local ssh client, so it closes the connection with no response needed from the far end.

Press Enter first, so the tilde starts a fresh line, then type tilde immediately followed by dot. Nothing echoes to the screen, which is expected. (the expression on the page lists the other escapes.)

SCP and SFTP.

File transfer uses the same credentials and home slash dot ssh slash config aliases as the SSH session, with no separate server or authentication to manage.

Scp local-script dot sh user host slash tmp. Sftp user at host.

scp is a one-line copy; sftp opens an interactive session for browsing and moving several files. Since OpenSSH 9.0, scp itself uses the SFTP protocol underneath.

Remote Port Forwarding (dash capital R).

It lets someone else reach a service running on your laptop, through a server they already have access to. Use it with caution: this exposes a local port.

Ssh dash capital R 9000 localhost port 3000 shared-host.

By default the server binds port 9000 to its own loopback address, so only users logged into shared-host can reach it. This is one of the SSH forwarding modes; SSH Tunnels Explained in the Networking section covers the others and the one idea underneath all of them.

## Key Takeaways.

Here are seven features and, for each one, the flag or setting and the purpose.

Local Tunnel: flag or setting, dash capital L; purpose, Access remote service locally.

Jump Host: flag or setting, dash capital J or Proxy Jump; purpose, Connect through an intermediary host.

Agent Forwarding: flag or setting, dash capital eh; purpose, Use local keys on a remote host; risky on untrusted servers, prefer Proxy Jump.

Host key check: flag or setting, First-connection prompt; purpose, Verify the fingerprint; never blind yes.

Config order: flag or setting, First value wins; purpose, Put Host star defaults last.

Config File: flag or setting, home slash dot ssh slash config; purpose, Alias and simplify connections.

Kill Session: flag or setting, Enter tilde dot; purpose, Emergency disconnect.
