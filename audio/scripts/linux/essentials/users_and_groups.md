---
title: "Users and Groups"
---

Substrate. Linux, Users and Permissions. Users and Groups.

[pause 1]

A new team member starts Monday and needs to read the application logs but not its secrets. A monitoring agent needs to run as its own user, so that a flaw in it doesn't hand an attacker root. Someone leaves, and their access has to end today.

Each of those is a job for user and group management. It's routine work, with a few traps that fail silently: forgetting one flag removes a user from every group they had, and the obvious way to lock an account leaves SSH keys working. This article starts with how Linux identifies users and the files that define them, then covers managing users, groups and service accounts, and ends with the scenarios above.

## Where You Might Have Seen This.

Active Directory (AD) has users, security groups and service accounts, and so does Linux. A standalone Linux server keeps them in local files rather than a directory service, and you manage them from the command line:

User account: User account (slash etc slash passwd).

Security group: Group (slash etc slash group).

Service account: System account (low UID, nologin shell).

Group membership: Secondary groups (usermod dash eh G).

Disable account: Lock and expire the account (usermod dash capital L dash E 1).

Password policy: Password aging (chage).

Linux servers can also join an AD domain, usually through SSSD (the System Security Services Daemon) and realm join. Domain users then work like local ones, but they don't appear in slash etc slash passwd; getent passwd username looks a user up in every source the system uses, local files and the domain alike.

One difference from AD: every Linux user has exactly one primary group, set at creation, plus any number of secondary groups. Group membership decides which files a user can reach, which privileged tools they can use (sudo, for example), and which directories they can enter, so it's where most access problems end up.

A tip: useradd versus adduser.

On Debian and Ubuntu, adduser is an interactive wrapper that prompts for details and applies the distribution's defaults. useradd is the lower-level command found on every distribution. On the RHEL family, adduser is just another name for useradd. Use useradd in scripts and anywhere the same commands must work on both families; on Debian and Ubuntu, adduser is the friendlier choice at the keyboard.

The two families differ in one default: useradd creates a home directory automatically on the RHEL family, but not on Debian or Ubuntu. Passing dash M makes it explicit on both.

## How Linux Identifies Users.

The kernel doesn't know users by name. It tracks every user by a number, the UID (user ID), and every group by a GID (group ID); names are labels looked up when something needs to show them:

The command is on the page.

gid equals 1001 jsmith is a user private group: both families create a group with the same name as each new user, as that user's primary group. wheel is the RHEL family's administrators group; Debian and Ubuntu call it sudo.

## The UID Ranges.

The numbers fall into ranges, set in slash etc slash login dot defs:

0: type, Root; examples, root: full system access.

1 to 999: type, System accounts; examples, nginx, www-data, chrony, sshd.

1000: type, Regular users; examples, jsmith, alice, bob.

65534: type, nobody; examples, The no one in particular account, outside both ranges.

The exact split varies a little: the RHEL family hands out system UIDs from 201 up (the lower numbers are reserved for fixed assignments), and Debian from 100 up. Only UID 0 is special to the kernel; the ranges are conventions that tools such as useradd dash R follow.

System accounts are created by packages for services to run under. They usually have no login shell and no home directory in slash home. The point is isolation: if nginx is exploited, the attacker gets the nginx (or www-data) account's access, not root's.

## The Identity Files.

Three files in slash etc define every local user and group, and a fourth, slash etc slash gshadow, holds the rarely used group passwords.

## slash etc slash passwd, User Accounts.

Despite the name, slash etc slash passwd doesn't contain passwords; they moved to slash etc slash shadow decades ago, because slash etc slash passwd has to be readable by everyone. It defines every local account:

The code is on the page.

Each line has seven colon-separated fields:

The page shows it.

Here are seven fields and, for each one, the meaning.

username: Login name.

password: x means password is in slash etc slash shadow.

UID: User ID number.

GID: Primary group ID.

comment: Full name or description (GECOS field).

home dir: Home directory path.

shell: Login shell (slash bin slash bash, slash usr slash sbin slash nologin, slash bin slash false).

The shell field is how to spot a service account. slash usr slash sbin slash nologin (or slash sbin slash nologin, the same program) means the account exists to own files and run processes, but nobody can log in to it interactively.

## slash etc slash group, Group Definitions.

slash etc slash group lists every local group and its members:

The code is on the page.

Each line is group name password GID member list.

The member list holds only the users who have this as a secondary group. Users whose primary group it is aren't listed here, because the primary group is recorded in their slash etc slash passwd line; getent group and id are the reliable way to see everyone.

## slash etc slash shadow, Password Hashes.

slash etc slash shadow holds the password hashes (one-way scrambles of the passwords) and the password-aging settings. Only root can read it:

The command is on the page.

The fields are the expression on the page, plus a reserved ninth. The y prefix names the hashing method, here yescrypt, the default on current Fedora, Debian and Ubuntu (RHEL 9 still uses SHA-512, shown as 6). A hash starting with exclamation mark belongs to a locked password. last changed and expiry count days since 1 January 1970.

You rarely need to read the file itself. passwd, chage and usermod manage it, and sudo chage dash L jsmith shows the aging settings in readable form.

## Creating Users.

All the commands in this section change system accounts, so they run with sudo:

Sudo useradd dash M dash S slash bin slash bash jsmith. A regular user with a home directory and Bash as the login shell.

The same, with a comment (the full name) and a chosen UID. Fixed UIDs matter when the same account must own files on several servers, such as on a shared network filesystem.

A service account: system UID range, no home directory, no login shell.

Sudo passwd jsmith. Set a password. For servers reached over SSH, users usually log in with keys, and the password matters only for sudo; the Getting Access article covers keys.

Here are eight flags and, for each one, the meaning.

dash M: Create home directory at slash home slash username.

dash S slash bin slash bash: Set login shell.

dash C comment: Set comment or full name.

dash U 1050: Specify UID.

dash G groupname: Set primary group.

dash capital G group1group2: Set supplementary groups.

dash R: Create a system account (UID in the system range, no home directory).

dash D slash custom slash home: Set custom home directory.

## Modifying Users.

usermod changes an existing account:

Sudo usermod dash eh G developers jsmith. Add the user to a secondary group. Without dash eh (append), dash capital G replaces every secondary group with the list given; the warning below covers it.

Add to several groups at once.

Sudo usermod dash S slash bin slash zsh jsmith. Change the login shell.

Sudo usermod dash D slash opt slash jsmith dash M jsmith. Change the home directory (dash M moves the existing files to it).

Sudo usermod dash capital L dash E 1 jsmith. Lock the account, SSH keys included; Deleting Users below explains why both flags are needed.

Sudo usermod dash capital U dash E jsmith. Unlock it: restore the password and clear the expiry date.

Sudo usermod dash E 2026-12-31 jsmith. Set the account to expire on a date, for contractors and temporary access.

A warning: Never forget dash eh when adding to groups.

usermod dash capital G developers jsmith without dash eh removes jsmith from every other secondary group (wheel or sudo, and anything else) and leaves developers as the only one. Nothing warns you; the user finds out when something stops working. Always write usermod dash eh G, or use gpasswd dash eh jsmith developers, which can only add.

Group changes don't reach sessions that are already running: a process's groups are fixed when it starts. The user picks up a new group at their next login, which for SSH means a new connection.

## Deleting Users.

Removing an account is usually the last step, after locking it and reviewing what it owns. Locking comes first, and it takes more than the obvious command. usermod dash capital L (and passwd dash L, which does the same) only disables the password: it puts exclamation mark in front of the hash. A user with an SSH key can still log in. Setting the account's expiry date to day 1 (2 January 1970) blocks every kind of login, keys included:

Sudo usermod dash capital L dash E 1 jsmith. Lock the password and expire the account; the usermod man page gives the same advice.

Sudo loginctl terminate-user jsmith. End any sessions and processes the user still has running.

Safe (Read-Only): files the user owns outside their home directory. Run it before deleting, while the name still resolves.

Sudo userdel jsmith. Remove the account, keeping the home directory.

Sudo userdel dash R jsmith. Remove the account and the home directory and mail spool. There's no undo.

After deletion, files the user owned elsewhere show a bare UID in ls dash L, and a new account created later with the same UID inherits them. Finding Files shows how to find such files with -nouser.

## Managing Groups.

Groups have their own small set of commands:

Sudo groupadd developers. Create a new group.

Sudo groupadd dash G 1050 developers. Create with a specific GID.

Sudo usermod dash eh G developers jsmith. Add a user to a group (same as usermod dash eh G).

Sudo gpasswd dash D jsmith developers. Remove a user from a group.

Sudo groupdel developers. Delete a group. It refuses while the group is any user's primary group.

Groups jsmith. Check group membership.

Id jsmith. The fuller view: numeric IDs alongside every group.

## Switching Users.

There are two ways to act as another user. su asks for the target user's password; sudo asks for your own and checks the sudo rules:

Su dash jsmith. Become jsmith, which needs jsmith's password. The hyphen starts a login shell, with jsmith's environment and home directory.

Su dash jsmith dash C ls dash L. Run one command as jsmith.

Sudo dash I. A root login shell through sudo, using your own password. su dash alone would need root's password, and many systems, Ubuntu included, have no root password set at all.

Sudo dash U jsmith dash I. A login shell as another user, through sudo: the usual way for an administrator to become a user without knowing their password.

Check whether the nginx account can read a file (www-data on Debian and Ubuntu). Testing as the service account is the quickest way to settle a Permission denied from a service.

su dash versus su: use the hyphen. Without it, you change user but keep your current working directory and most of your environment, including variables like PATH, so commands may not behave as they would for that user.

## Service Accounts: A Critical Pattern.

A service account is a user that no person logs in as, created so that one application runs with only the access it needs:

In the figure: A request reaches an nginx worker running as the service account www-data. Reading the web files in slash var slash www slash html slash index dot html, root:www-data with mode 640, is allowed through its group, though it cannot change the file. Reading the app secrets in slash etc slash myapp slash secrets, root:root with mode 600, is denied. Writing its own config, slash etc slash nginx slash nginx dot conf, root:root with mode 644, is denied: 644 lets it read the file but not write it. If nginx is compromised, the attacker inherits www-data, not root.

The web server reads its content through its group, and can't change that content, read other applications' secrets, or rewrite its own configuration. A compromise gives the attacker those limits, not root.

dash R makes a system account (system UID range, no home directory created), dash S blocks interactive login, dash D records slash var slash lib slash myapp, the standard place for a service's state, as its home, and dash C describes it.

install dash D creates the directory with its owner, group and mode in one step.

Sudo su dash myapp. Confirm that nobody can log in as the account, root included.

Service account conventions:

Use dash R, so the UID comes from the system range. Set the shell to slash usr slash sbin slash nologin. Let the account write only its own state and logs; its code and configuration stay owned by root. Name it after the application: nginx, chrony, myapp.

For a service run by systemd, there's an option that needs no account at all: Dynamic User equals yes in the unit file makes systemd create a throwaway UID each time the service starts. man systemd dot exec describes it.

## Common Scenarios.

There are four to cover here: New Team Member Onboarding, Offboarding a User, Deploying an Application Service, and Auditing User Access.

First: New Team Member Onboarding.

A new developer needs to log in, belong to the team group, and read the system logs.

Create the account.

Sudo passwd jdev. Set a temporary password, used for sudo; they log in with an SSH key.

Sudo chage dash D 0 jdev. Force a password change at first use.

Add the team group, and systemd-journal, which can read the whole system journal on both families. On Debian and Ubuntu, adm also reads the classic files in slash var slash log.

Id jdev. Verify.

Danger: Don't add developers to the docker group.

Membership of the docker group is equivalent to root: anyone in it can start a container that mounts the host's root filesystem. Understanding Your Permissions explains why. Rootless Podman lets developers run containers as themselves, with no group to grant.

Next: Offboarding a User.

A developer is leaving: end their access now, review what they own, and remove the account later.

Sudo usermod dash capital L dash E 1 jsmith. Lock the password and expire the account, so SSH keys stop working too.

Sudo loginctl terminate-user jsmith. End any sessions and processes still running as the user.

Sudo crontab dash L dash U jsmith. Scheduled jobs that would otherwise keep running under their name.

Personal sudo rules, which outlive the account unless removed.

Files they own outside their home directory: review these, and give anything still needed to a team account.

Sudo userdel dash R jsmith. After the review period, remove the account and home directory.

On a server joined to a directory such as AD, disabling the account in the directory is the step that matters; the local commands above are for local accounts.

Next: Deploying an Application Service.

A new application needs to run as its own user, reading its code and configuration and writing only its own state.

Create the service account.

Application code: owned by root, so the service can run it but not change it.

Configuration: owned by root, readable by the service's group, invisible to everyone else.

State: the one place the service can write.

Sudo su dash orders-api. Confirm nobody can log in as the account.

The service's logs go to the systemd journal, so it needs no log directory of its own. The File Permissions article explains why a service shouldn't own its own code.

Last: Auditing User Access.

For a security audit or an incident, find out who has access to what.

Accounts with a real login shell: name, UID and shell.

Getent group wheel sudo. Members of the administrators group (wheel on the RHEL family, sudo on Debian and Ubuntu).

Every account with UID 0. Anything except root is root under another name, and a classic sign of compromise.

Sudo dash L dash capital U jsmith. Everything jsmith may run through sudo, from groups and individual rules alike.

Successful SSH logins in the last week (the unit is ssh on Debian and Ubuntu).

Sudo chage dash L jsmith. Password and account aging, including the expiry date.

## Quick Recap.

UIDs: 0 equals root, below 1000 equals system accounts, 1000 equals regular users, 65534 equals nobody. slash etc slash passwd: 7-field file defining every account; shell field determines login ability. useradd dash M dash S slash bin slash bash: create a regular user; useradd dash R dash S slash usr slash sbin slash nologin for service accounts.

usermod dash eh G group user: the dash eh is mandatory; without it you remove all other groups; changes apply at next login. Service accounts run applications in isolation: each service gets its own UID, writes only its own state, and never owns its code. Locking versus deleting: usermod dash capital L dash E 1 locks the password and expires the account, which also stops SSH keys; delete later, after review.

docker group: root-equivalent; don't hand it out.
