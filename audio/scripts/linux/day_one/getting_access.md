---
title: "Getting Access to Linux"
---

Substrate. Linux, First Day on a Server. Getting Access to Linux.

[pause 1]

Working on Linux starts with a terminal session on a Linux machine, and there are two common ways to get one:

Scenario A: someone gave you credentials for an existing server, and you connect to it over the network. Scenario B: you set up a Linux machine of your own to learn on.

Pick your scenario below, complete the setup, then meet us at the validation checkpoint.

Scenario A: SSH to Existing Server.

## Connecting via SSH.

Access to a server usually arrives as a hostname or IP address and a username, in an onboarding document, a ticket, or a chat message. You connect with SSH (Secure Shell), the standard way to open an encrypted terminal session on a remote Linux machine. Every command you type travels over that encrypted connection, and every line of output comes back the same way.

## What You'll Need.

Before you connect, make sure you have:

Hostname or IP address: for example 192 dot 168 dot 1 dot 100 or server dot example dot com. Username: your account name on the server. A credential: either a password, or an SSH key that the server has been told to trust (see the next section).

## Password or Key?

SSH can prove who you are in two ways, and which one you need is the server's choice, not yours. A password works the way it does everywhere else. A key pair is two files you generate on your own machine: the private key never leaves it, and the public key is copied to the server, into a file called home slash.ssh slash authorized keys in your account. When you connect, your machine proves it holds the private key without ever sending it.

Production servers often turn password login off and accept only keys, because a key can't be guessed and isn't typed into anything that might capture it. If your team asked for your public key, create a key pair on your own machine (this works the same in a Linux, macOS, or Windows terminal):

Ssh-keygen dash T ed25519. Creates two files in your dot ssh directory: id ed25519 (the private key) and id ed25519 dot pub (the public key). ed25519 is the modern key type. When it asks for a passphrase, set one: the passphrase encrypts the private key on disk, so a stolen laptop doesn't hand over your server access.

Cat home slash .ssh slash id ed25519 dot pub. Prints the public key, a single line beginning ssh-ed25519. That line is what you send to your team. Never send the file without dot pub: the private key is the credential itself.

Once your public key is on the server, ssh uses the key automatically; you'll be asked for the passphrase, not a server password. The Dev Tools site's SSH article goes further, into the key agent and a config file that saves typing.

In the figure: Your machine holds a private key that never leaves it and a public key that is copied once into authorized keys on the server. The server holds a host key and sends its fingerprint to your machine, to be compared with the one your team publishes.

## Choose Your Platform.

The connection command is the same on every platform; only where you type it differs.

The page has versions of this for Linux or macOS and Windows. This is the one for Linux or macOS.

The SSH client comes pre-installed on macOS and on most Linux distributions. Open a terminal and connect:

Ssh username at hostname.

With real values:

What happens next:

On a first connection, SSH shows the server's fingerprint and asks whether to trust it. Check it before typing yes (how to check). Enter your password, or your key's passphrase, when prompted. Nothing appears on screen as you type; that's deliberate. You're in when the prompt changes to something like jsmith staging.

## First Connection, The Fingerprint Warning.

The first time you connect to a server, on any platform, SSH has no way yet to tell whether the machine answering is the real one:

Every SSH server has a host key that identifies it, and the fingerprint is a short summary of that key. Before typing yes, compare it with the fingerprint your team publishes for the server; an administrator can print it on the server with ssh-keygen dash L F slash etc slash ssh slash ssh host ed25519 key dot pub. If the two match, type yes. SSH saves the key in home slash.ssh slash known hosts and checks it silently on every later connection.

If nobody can give you a fingerprint, typing yes trusts whichever machine answered this first time. That practice is called trust on first use (TOFU). It's common, and it's weaker: an attacker positioned between you and the server on that first connection would go unnoticed. Asking for the fingerprint costs one message.

After that first connection, SSH only warns again if the server's key changes. That happens when a server is rebuilt or its keys are regenerated, and, rarely, when something is impersonating the server (a man-in-the-middle, or MITM, attack). The Host Key Verification Failed entry below covers what to do.

## SSH with a Specific Port.

SSH servers listen on port 22 by default. Some are moved to another port to cut down the automated login attempts that every internet-facing port 22 receives; that reduces noise in the logs but isn't a security control on its own. If your server uses a different port:

Ssh dash P 2222 username at hostname. dash P sets the port number. Your team will tell you if a custom port is required.

## Troubleshooting Common SSH Issues.

Each error message below points at a different layer: the network, the SSH service, or your credential. Expand the one you're seeing:

Scenario B: Set Up Your Own Environment.

## Setting Up Your Own Linux Environment.

A machine of your own is the best place to learn, because you can try anything without consequences for anyone else. Production Linux servers have no graphical desktop, so the most useful practice machine doesn't either: install a server edition and work at the command line from the start. Two server distributions cover the two families this site teaches:

Rocky Linux: a free rebuild of Red Hat Enterprise Linux (RHEL), the family that includes Fedora and AlmaLinux. Ubuntu Server: from the Debian family.

Either one works for everything in Day One. If your company's servers run one of them, practice on that family. Pick the setup that matches your situation:

VirtualBox or VMware (Recommended).

Best for: the closest match to a real server, with snapshots to undo mistakes.

How it works: Linux runs as a virtual machine (VM), a complete computer simulated by software on your existing Windows, Mac, or Linux machine.

Setup time: 30 to 60 minutes.

Get started:

Install VirtualBox (free) or the VMware product for your platform. Download a server image (an ISO file): Rocky Linux or Ubuntu Server. Create a VM from the image and follow the installer: the Rocky Linux installation guide walks through each screen. After installing, connect to the VM over SSH from your own terminal, exactly as in Scenario A. That's how you'll reach real servers, so it's worth practicing here.

Snapshots: save the VM's state before a risky step, roll back in seconds: Needs 4 gigabytes plus of RAM on your machine.

Completely separate from your main operating system: Takes 20 gigabytes plus of disk space.

Works on Windows, Mac, or Linux: Longest initial setup of these options.

Behaves like a real server, SSH included: .

Hardware requirements:

4 gigabytes of RAM minimum (8 gigabytes plus recommended). 25 gigabytes of free disk space. A CPU with virtualization support (almost every CPU from the last decade).

WSL2 (Windows Quick Start).

Best for: Windows users who want a Linux command line in minutes.

How it works: WSL2 runs a real Linux kernel inside Windows, with a full Linux terminal.

Setup time: 5 to 10 minutes.

Get started: follow Microsoft's WSL installation guide. wsl dash dash install installs Ubuntu by default; wsl dash dash list dash dash online shows the other distributions available, which include members of the RHEL family.

Fastest setup: one command: Windows 10/11 only.

No separate VM to manage: Doesn't behave exactly like a server (services and startup differ).

Windows and Linux files reachable from both sides: Terminal only.

Good for development work: .

When to choose this:

You're on Windows and want to start immediately. You mainly need the Linux command line. You can accept that some server behaviors, such as how services start at boot, will differ from a real server.

Cloud Provider.

Best for: a real server on the internet, reachable from anywhere.

How it works: a cloud provider runs a small Linux server for you; many offer a free tier with limits on size and time.

Setup time: 15 to 30 minutes.

Get started: create an account with a provider, launch a small instance running Rocky Linux or Ubuntu Server, and connect over SSH as in Scenario A. Cloud servers almost always use key-based login, so you'll create a key pair as part of setup.

A real server environment: Requires a credit card, even for the free tier.

Reachable from anywhere: Costs start when the free period ends.

Teaches cloud basics too: Needs an internet connection.

No hardware requirements: Exposed to the internet from the moment it starts.

Important: set up billing alerts before launching anything, so the end of a free period doesn't arrive as a surprise charge.

Physical Install.

Best for: a spare computer you can dedicate to Linux.

How it works: Linux is installed directly on the hardware, either as the only operating system or beside an existing one (dual-boot).

Setup time: 1 to 2 hours.

Get started: the same server images and installation guide as the VM tab.

Full native performance: Dual-boot setups can go wrong: back up first.

Real hardware to explore: No snapshots to roll back a mistake.

Puts old hardware to use: Requires compatible hardware.

Best use case: an old laptop or desktop you can dedicate to learning.

A tip: Have a Raspberry Pi?

A Raspberry Pi is a small, inexpensive, low-power computer that runs Linux well, which makes it a good learning machine if you already own one.

Raspberry Pi documentation. A Pi uses the ARM processor architecture rather than the x86 found in most servers. Day-to-day commands are the same on both, and ARM servers are increasingly common in the cloud (AWS Graviton, for example).

## Why We Recommend VMs.

A virtual machine is the closest thing to a real server you can break without consequences:

Snapshots: take one before trying something risky, and roll back if it goes wrong. Safe experimentation: nothing you do inside the VM affects your main machine. Server behavior: services, startup and SSH work exactly as they do in production. Professional relevance: engineers use VMs every day to test changes before they reach real servers.

Every option leads to the same Linux command line, though. Pick what fits your situation.

## Validation Checkpoint.

Whichever path you took, three read-only commands confirm the environment works:

What these commands tell you:

whoami: your username (here, jsmith), your identity on this system. pwd: your current location in the filesystem (here, your home directory, slash home slash jsmith), which is where every login starts. ls: what's in the current directory. An empty result is fine; it just means your home directory has nothing in it yet.

If all three run without errors, you're in and the environment works.

## Quick Recap.

Connecting to a server: ssh username at hostname, with dash P for a non-standard port.

Asked for your public key: ssh-keygen dash T ed25519 with a passphrase, then send the dot pub line only.

First-connection prompt: Compare the fingerprint with your team's before typing yes.

Connection refused: The server answered but nothing listens on that port: check the port, and ssh dash V.

Connection timeout: Nothing answered: check VPN and network access.

Permission denied (publickey): Your public key isn't on the server for that username yet.

Host key verification failed: Confirm the rebuild with your team before ssh-keygen dash capital R.

No server yet: A Rocky Linux or Ubuntu Server VM, reached over SSH from your own terminal.
