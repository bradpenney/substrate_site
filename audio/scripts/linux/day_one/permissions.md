---
title: "Understanding Your Permissions"
---

Substrate. Linux, First Day on a Server. Understanding Your Permissions.

[pause 1]

Every account on a Linux server has a privilege level, and that level decides how much damage a mistake can do. On company servers, access is deliberately tight: one wrong command run with administrator rights can take down a production service. Knowing your level before you start also explains most of the Permission denied errors you'll meet.

This article works through three questions in order: how Linux decides who may touch a file, which level of access your own account has, and what to do when the answer is not enough.

## Understanding Linux Permission Hierarchy.

Linux accounts sit on three steps, from least to most powerful:

In the figure: Three steps of increasing power. A regular user, with a dollar sign prompt, can touch only their own files: the safest default. A regular user with sudo becomes root for one command, after authenticating. root, uid 0, with a prompt, has no restrictions and can change or break anything. Power and risk rise together.

The middle step isn't a separate kind of account. You're always logged in as either a regular user or root; sudo (short for superuser do) lets a regular user run a single command as root, after confirming their own password. That one-command-at-a-time elevation is what escalating privileges means, and it's why sudo is the step to treat with the most care.

## The Three Permission Levels.

The same three levels, with what each can do and who usually has it:

Regular User: What You Can Do, Only your own files, limited system access; Typical Users, Developers, on most company servers.

Sudo User: What You Can Do, Run individual commands as root; Typical Users, Administrators, and developers who own a service.

Root: What You Can Do, Everything. No limits.; Typical Users, Administrators only, and rarely logged in directly.

Which one you are depends on how Linux controls access to files, so that comes first.

## Understanding File Permissions (rwx).

Every file and directory on Linux carries permissions that say who may read it, change it, or run it. Almost every Permission denied you'll see comes from these few letters.

## Why This Matters.

File permissions explain:

Why you can read some files but not others. Why cd slash root fails but cd slash home works. Why some scripts won't run even though you can read them (they lack the execute permission). Why you need sudo to edit system files.

Three system locations show the idea. The output differs slightly between the two distribution families, so pick yours:

The page has versions of this for RHEL or Fedora and Debian or Ubuntu. This is the one for RHEL or Fedora.

Ls dash L D slash root. dash D lists the directory entry itself rather than its contents. Without it, ls would try to read what's inside slash root, which fails with Permission denied for a regular user and tells you nothing about why.

Ls dash L slash etc slash shadow. slash etc slash shadow holds every account's password hash. On the RHEL family it has no permissions at all, for anyone: only root can read it, because root ignores file permissions entirely.

The dot after each permission string means the file also carries an SELinux label. SELinux (Security-Enhanced Linux) is a second layer of access control that RHEL-family systems enable by default; for reading permissions, you can ignore the dot.

In both families, only root can look inside slash root; anyone can list slash home, but only root can create new directories in it; and ordinary accounts can't read password hashes.

For Day One: you don't need every detail below. What matters is that those letter codes (rwxr-xr-x) decide who can do what. The tabs are there when you want the details.

## The Details (Optional for Day One).

Four short tabs cover the format, the three permission types, the patterns you'll see most, and the order Linux checks them in:

The Basics.

Every file has three pieces of permission information:

Owner: the user who owns the file. Group: the group that owns the file. Permissions: what the owner, the group, and everyone else (others) can do.

ls dash L shows all three:

Decoded, position by position:

Permission Types.

Each position holds one of three permissions, or a dash for none, and they mean slightly different things for files and directories:

The page has a table here, comparing permission, symbol, for Files, and for Directories.

Permissions are shown in groups of three: owner, group, others.

Common Patterns.

A handful of combinations cover most of what you'll see. The number in brackets is the same permission written in octal, the form you'll see in documentation and in commands like chmod 644.

Files:

Directories:

A warning: Avoid 777 Permissions in Enterprise.

Files with -rwxrwxrwx (777) permissions mean anyone can read, write, and execute. This is a major security risk.

In enterprise environments:

Security scanning tools flag 777 files. Compliance audits require them to be fixed. You may be asked to fix them immediately.

Never set 777 permissions on production systems. If you see them, treat them as a misconfiguration to report, not a pattern to copy.

How Linux Checks.

Critical concept: Linux checks in order and stops at the first match.

Are you root? to Access allowed; root bypasses ordinary file permissions. Are you the owner? then Use owner permissions (stop checking). Are you in the file's group? then Use group permissions (stop checking). Else to Use others permissions.

Example:

alice (owner): can read and write (rw-). bob (in the developers group): can only read (r--). charlie (not owner, not in group): no access (---).

Important: even if alice is also in the developers group, she gets owner permissions (rw-), not group permissions. First match wins.

A warning: Gotcha: the Admin Group is not File Access.

Being in the wheel group (RHEL family) or the sudo group (Debian and Ubuntu) does not let you read files you couldn't read before. Those groups only allow you to run commands as root through sudo; they don't change the permission check on the file itself.

cat slash etc slash sudoers, then Permission denied (the file is -r--r-----, owned by root). sudo cat slash etc slash sudoers, then Works, because sudo runs cat as root.

The file's permissions didn't change. You borrowed root's identity for one command, and root bypasses them. This is one of the most common points of confusion on day one.

## How to Check Your Permission Level.

With file permissions in hand, the next question is which level your own account has. Two tabs cover the two checks, your groups and your sudo rules:

Check Your Groups.

Your group memberships determine a lot about what you can do:

Or with more detail:

Key groups to look for (several have different names in the two families):

wheel: Debian or Ubuntu, sudo; What It Means, You can run commands as root with sudo.

docker: Debian or Ubuntu, docker; What It Means, You can run Docker commands without sudo, which is equivalent to root (see the warning below).

apache or nginx: Debian or Ubuntu, www-data; What It Means, The web server's own group: access to its files.

adm: Debian or Ubuntu, adm; What It Means, On Debian and Ubuntu, read access to most files under slash var slash log; on the RHEL family, those files stay root-only.

systemd-journal: Debian or Ubuntu, systemd-journal; What It Means, Can read the full system journal with journalctl.

Custom groups: Debian or Ubuntu, Custom groups; What It Means, Team-specific access (ask your team what they mean).

Danger: The docker group is root access.

Anyone in the docker group can start a container that mounts the server's whole filesystem and edit any file on it, slash etc slash shadow included, without ever typing sudo. Treat membership as full root access: request it only when your work needs it, and expect it to be audited. Podman, a Docker-compatible tool that can run containers without root, avoids this by design.

If you don't see wheel or sudo in your groups, you're a regular user without root access. That's normal for many developer accounts; it's a security control, not a judgement of your skills.

Check Sudo Access.

Being in the admin group usually means you can run anything as root, but sudo can also be limited to specific commands. sudo dash L lists exactly what your account is allowed:

Sudo dash L.

You might see:

This means you can run any command as root. Full power, and full responsibility.

Or something more restrictive:

This means you can restart or reload nginx (a web server) as root, and nothing else.

Or you might see:

No sudo for you. You're working with regular user permissions only.

## What Permission Denied Actually Means.

Sooner or later, a command stops with this error:

This isn't a bug; it's Linux protecting the system.

The file permissions from earlier explain it. Check them:

Reading the permission string, -r--r-----:

Owner (root): read only (r--), and root ignores the limit anyway. Group (root): read only (r--). Others (you): no access (---).

You're not root and not in the root group, so Linux checked the permissions and blocked you. (slash etc slash sudoers is the file that defines who may use sudo, which is exactly why ordinary accounts can't read it.)

## The Directory Execute Bit, A Common Gotcha.

One version of Permission denied is especially confusing: the file you want is readable, but a directory on the way to it isn't open to you. Linux has to let you pass through every directory in a path before it reaches the file, and passing through a directory takes its x (execute) bit. On a directory, x doesn't mean run it; it means you may enter this directory.

Even ls can't see the file, which is the clue that the problem is a directory, not the file. namei dash L walks the path one step at a time and shows the permissions of each directory, so you can see where you're stopped:

Namei dash L slash var slash app slash config slash settings dot yml. namei is installed on both families as part of the standard util-linux tools. dash L prints each path component in ls dash L style.

config is drwx------: only its owner, appuser, can enter it. The file inside may well be readable, but you can't reach it.

The fix: you need execute permission on every directory in the path to the file, not just on the file itself. That's why the usual answer is being added to the application's group, rather than having one file's permissions changed.

## Your Options When Blocked.

Which option fits depends on what you were trying to do:

You need to read it: ask to be added to the right group, or use sudo if your rules allow it. You need to edit it: you almost certainly need sudo, or the change belongs to someone else. You were just exploring: move on to files you can read.

## When to Ask for More Access.

Sometimes your work needs access you don't have. The request that gets approved quickly is specific and small:

DO:

Explain what you're trying to accomplish. Request the minimum access that does it. Accept no gracefully; there may be good reasons you can't see.

DON'T:

Try to work around permission limits. Ask for root access when you need to read one log file. Take a refusal personally; permissions protect the system, and you.

Example request:

I need to read the nginx error log, slash var slash log slash nginx slash error dot log, to debug the API timeout. Could I get read access through a group, or is there a log tool I should use instead?

That gets a faster yes than I need root access.

## Enterprise Access Processes.

In larger organizations, and in regulated industries especially, elevated access follows a formal process. What to expect differs by environment:

Standard Environments.

Typical sudo access for development and staging servers:

Scope: Specific servers or server groups (not blanket access).

Approval: Manager or team lead approval required.

Duration: Time-limited, renewed periodically (quarterly or annually).

Auditing: Every sudo command logged and reviewable.

Bottom line: reasonable access, but controlled and monitored.

Production Environments.

Stricter controls for production systems:

Account checkout: Privileged accounts are borrowed from a secured vault for a session, instead of granted permanently.

Justification: A ticket number or business reason is required.

Time-Boxed: Access expires after hours, not days.

Multiple Approvers: May need both a manager and the security team.

Auto-Revocation: Access is removed automatically when the time runs out.

Bottom line: production access is heavily restricted. Plan ahead.

Example Workflow.

Typical enterprise access request:

Two approvals before access, an audit trail after.

Timeline: it varies by organization, but where two approvals are involved, expect days rather than hours, and longer for production.

A tip: Plan Ahead.

Don't wait until you urgently need access. Request it early in your project timeline, especially for production systems.

## The Permissions Cheat Sheet.

The checks from this article, by task:

Read a file: Check With, ls dash L filename; What You Need, Read (r) permission, or sudo.

Edit a file: Check With, ls dash L filename; What You Need, Write (w) permission, or sudo.

Run a script: Check With, ls dash L script dot sh; What You Need, Execute (x) permission.

Enter a directory: Check With, ls dash L D dirname; What You Need, Execute (x) on the directory.

Find which directory blocks you: Check With, namei dash L slash path slash to slash file; What You Need, Execute (x) on every directory in the path.

Restart a service: Check With, sudo dash L; What You Need, A sudo rule for that service.

Read protected logs: Check With, id, then sudo dash L; What You Need, Membership of systemd-journal (or adm on Debian or Ubuntu), or sudo.

## Quick Recap.

First time on server: What to Do, Find your access level; Commands, groups: what groups am I in?sudo dash L: what can I sudo?id: full identity information.

Permission denied error: What to Do, Investigate why; Commands, ls dash L filename: check ownershipnamei dash L path: find a blocking directoryAsk for access if needed.

Using sudo: What to Do, Use carefully; Commands, Run the minimum command neededDouble-check before EnterNever run commands you don't understand.

In the docker group: What to Do, Treat it as root; Commands, Same care as sudo.

Need more access: What to Do, Follow the process; Commands, Explain what you need it forRequest the minimum required.
