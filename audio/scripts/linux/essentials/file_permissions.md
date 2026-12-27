---
title: "File Permissions"
---

Substrate. Linux, Users and Permissions. File Permissions.

[pause 1]

Inheriting a web application with broken permissions is a common first encounter: files the web server should read owned by the wrong user, a deployment script missing its execute bit, a shared directory letting users delete each other's work.

Each of those is a different kind of fix: the permission bits, the ownership, the defaults that new files get, and three special bits that change how files and directories behave. This article covers the four in that order, then puts them together in the scenarios that come up most.

## Where You Might Have Seen This.

NTFS permissions on Windows (Read, Write, Read and Execute, Modify, Full Control) cover the same ground with more parts. A standard Linux permission set has three entries instead of a list of access control entries (ACL entries), and ls dash L shows all of it as one string instead of behind a Security tab. Linux has full ACLs too, through getfacl and setfacl, for when three entries aren't enough.

Here are some things you may know from Windows, and the Linux equivalent of each.

Read (R): r (read).

Write (W): w (write).

Execute (X): x (execute).

Full Control: rwx, plus being the owner: only the owner (or root) can change a file's permissions, whatever its bits say.

Users and groups: Users and groups (same concept).

Owner: Owner (u).

Everyone: Other (o).

The set-user-ID and set-group-ID bits have no clean Windows equivalent. They let a program run with its owner's or group's rights instead of the caller's, and Special Permission Bits covers them.

## The Tools at a Glance.

Each permission tool changes one kind of thing, so the first question is what needs to change:

In the figure: A decision fan for wrong access to a file: what needs to change? The rwx bits: chmod, which changes the file mode bits. The owner or group: chown or chgrp. The defaults for new files: umask, the default permission mask. Special behavior: chmod with the SUID, SGID or sticky bit.

The permission bits themselves change most often, so chmod comes first.

## chmod, Changing Permissions.

chmod (change file mode) has two notations: symbolic, for adding or removing particular bits, and octal, for setting all of them at once. Only the file's owner or root can run it on a file.

## Symbolic Notation.

Symbolic notation describes what to change: who, what operation, and which permissions.

Here is each one, and its meaning.

u: User (owner).

g: Group.

o: Other.

eh: All (user plus group plus other).

Here are three operators and, for each one, the meaning.

plus: Add permission.

dash: Remove permission.

equals: Set exactly (overwrite existing).

Chmod u x script dot sh. Add execute for the owner.

Chmod g-w config dot conf. Remove write from the group.

Remove all permissions from others.

Chmod a r shared dot txt. Add read for everyone.

Combine multiple changes in one command.

Chmod x deploy dot sh. Make a script executable. With no who, x adds execute for everyone, except where your umask (covered below) masks it out.

When to use symbolic: when you want to change particular bits and leave the rest alone. chmod x on a new script is the most common use; Your First Bash Script shows where it fits.

## Octal Notation.

Octal gives each permission a value, and each digit is the sum of the values for one class of user:

Read (r): 4.

Write (w): 2.

Execute (x): 1.

None (dash): 0.

Three digits cover owner, group, and other:

Chmod 644 config dot conf. rw-r--r--: owner read write, group read, other read.

Chmod 755 deploy dot sh. rwxr-xr-x: owner full, group and other read execute.

Chmod 600 home slash dot ssh slash id ed25519. rw-------: owner read write, nobody else.

Chmod 700 home slash dot ssh. rwx------: owner full, nobody else.

Chmod 775 slash var slash www slash html. rwxrwxr-x: owner and group full, other read execute.

Calculating octal: add the values for each set of three.

So rwxr-xr-- equals 7 5 4 equals 754.

When to use octal: when you know the complete result you want. It's the usual form in scripts and documentation, because it states the final permissions rather than a change to whatever was there.

## Common Permission Patterns.

A handful of combinations cover most real files and directories:

The page has a table here of six patterns. For each one, it gives the octal, who it's for, and the typical use.

## Recursive chmod.

chmod dash capital R changes a directory and everything under it:

Chmod dash capital R 755 slash var slash www slash html.

A warning: chmod -R gives files and directories the same bits.

Directories need execute (x) so they can be entered; ordinary files usually shouldn't have it. chmod dash capital R 755 makes every file executable, and chmod dash capital R 644 locks everyone out of the subdirectories. Two ways set them differently:

Capital X adds execute only to directories, and to files that already have execute for someone. One command gives directories 755 and plain files 644.

The explicit form with find, which also removes execute from files that had it by mistake.

chmod changes only the permission bits. Who the file belongs to, which decides whose bits are whose, is a separate command.

## chown, Changing Ownership.

chown changes who owns a file and which group it belongs to. Only root can change a file's owner, even if you own the file: otherwise anyone could hand files to another user and dodge disk quotas or plant files in their name. The owner can change the group, but only to a group they belong to.

Sudo chown jsmith file dot txt. Change the owner only.

Sudo chown jsmith developers file dot txt. Change owner and group together.

Chown colon D E V E L O P E R S file dot txt. Change the group only: note the leading colon. No sudo needed if you own the file and belong to developers; this is the same as chgrp developers file dot txt.

Sudo chown dash capital R deploy webdev slash srv slash myapp. Recursive: everything under the directory.

Ls dash L file dot txt. Check the result.

## chgrp, Changing Group Only.

chgrp is a dedicated command for changing only the group:

Chgrp developers project-files. Sudo chgrp dash capital R webdev slash srv slash myapp.

chown colon G R O U P and chgrp group do the same thing; many people use chown for both, since it can also change the owner in the same command.

## Common Ownership Patterns.

Most ownership fixes follow one of a few patterns. The most important one is for anything a service reads: the service should be able to read its files but not change them.

Sudo chown dash capital R deploy nginx slash var slash www slash myapp. Web content: owned by the account that deploys it, with the web server's group so it can read. The group is nginx (or apache) on the RHEL family and www-data on Debian and Ubuntu.

Sudo chown root root slash etc slash nginx slash nginx dot conf. Configuration copied from another system keeps the copier's ownership; system configuration belongs to root.

Ls dash L slash etc slash nginx. Check who owns everything in a directory.

A warning: Don't let a service own its own files.

chown dash capital R www-data www-data slash var slash www slash myapp is a common fix for the web server can't read the files, and it works, but it also lets the web server rewrite the application. A flaw in the application then becomes a way to change its code or plant files that it serves. Make the deploying account the owner and give the service group read access, as above; Common Scenarios shows the full pattern.

## umask, Default Permissions.

New files and directories get their permissions from a starting point and a mask. Programs normally ask for 0666 (rw-rw-rw-) for a new file and 0777 (rwxrwxrwx) for a new directory, and every bit set in the process's umask (user file-creation mask) is then removed:

Umask. 0022 masks out write for group and others, so new files get 644 (rw-r--r--) and new directories 755 (rwxr-xr-x). Some distributions give ordinary users 0002 instead, when each user has a private group of their own.

The mask removes bits; it doesn't subtract numbers. For the usual values the two give the same answer, but not always: with a umask of 033, files get 644, not the 633 that subtraction suggests, because files never had execute bits to remove.

Common umask values:

The page has a table here of four umasks. For each one, it gives the file default, the directory default, and the use case.

Setting the mask changes it for the current shell and everything started from it; a line in a startup file makes it stick:

Umask 027. This shell only, from now on.

Every new interactive shell. home slash dot profile (or home slash dot bash profile) covers login shells that don't read home slash dot bashrc.

A tip: umask in Production.

Security baselines such as the CIS Benchmarks call for a system-wide umask of 027, set in slash etc slash profile dot d or slash etc slash login dot defs, so that new files are never readable by everyone. Two consequences catch people out. Files you create for a web server to read may need an explicit chmod or group afterwards. And services started by systemd don't read any shell startup file: their mask comes from the U Mask equals setting in the unit file, which defaults to 0022.

## Special Permission Bits.

Beyond rwx, each file has three more bits, which change how a program runs or how a directory behaves. All three appear on every Linux system.

## SUID, Set User ID.

The set-user-ID bit (SUID) makes a program run as the file's owner rather than as the user who started it. It's how ordinary users can do the few things that need root without sudo, such as changing their own password:

Ls dash L slash usr slash bin slash passwd. Any user can run passwd, and it runs as root, because root owns the file. passwd itself then makes sure an ordinary user can change only their own password.

A lowercase s means both SUID and the owner's execute bit are set. An uppercase S means SUID is set without execute, which does nothing and is almost always a mistake.

Sudo chmod u s slash usr slash local slash bin slash mytool. Symbolic.

Sudo chmod 4755 slash usr slash local slash bin slash mytool. Octal: the leading 4 sets SUID.

Danger: Don't add SUID to your own programs.

A root-owned SUID program runs with full root privileges for whoever starts it, so any flaw in it is a way for any user to become root. Linux ignores the bit on scripts (files that start with shebang), so it doesn't even work for those. To let users run one privileged task, a narrow sudo rule is the right tool, and Linux Capabilities shows how to grant a program one specific privilege instead of all of root. Auditing the SUID programs already on a system is routine hardening:

The command is on the page.

The list should be short and made of known system tools (passwd, sudo, su, mount and a few more). Anything else deserves a look.

## SGID, Set Group ID.

The set-group-ID bit (SGID) on a program makes it run with the file's group, as SUID does with the owner. On a directory, it does something more useful day to day: new files and subdirectories created inside get the directory's group instead of their creator's primary group.

Sudo mkdir slash opt slash project. Create a shared project directory, owned by the developers group.

Sudo chmod 2775 slash opt slash project. 775 lets the group write, and the leading 2 sets SGID: anything created inside now gets the developers group, whatever the creator's primary group is.

Touch slash opt slash project slash README dot md. Create a file to prove it. The group's rw comes from the creator's umask of 0002; with 0022, the group could read the file but not change it, so shared directories need both the bit and a suitable umask.

Chmod g s slash opt slash project. Symbolic.

Chmod 2775 slash opt slash project. Octal: the 2 prefix sets SGID.

When to use SGID on directories: any directory where several people create files that all of them need to use. Without it, each file gets its creator's primary group, and the rest of the team can't change it. New subdirectories inherit the SGID bit too, so the whole tree stays consistent.

One gap: SGID applies to files created in the directory. A file moved in with mv keeps the group it already had, so files moved from a home directory still need a chgrp.

## Sticky Bit.

The sticky bit on a directory means that a file inside can be deleted or renamed only by its owner, the directory's owner or root, even though other users can write to the directory:

Ls dash L eh slash tmp. slash tmp is writable by everyone, but you can only delete your own files.

That's what makes a shared slash tmp workable: everyone can create files there, but nobody can delete or replace someone else's. (Predictable file names in slash tmp are still unsafe, because another user can create the file first; scripts should use mktemp.)

Sudo chmod t slash srv slash dropbox. Symbolic.

Sudo chmod 1770 slash srv slash dropbox. Octal: the leading 1 sets the sticky bit. 770 limits the directory to its owner and group; everyone-writable (1777) is for slash tmp and very little else.

When to use the sticky bit: any directory where several users write files and shouldn't be able to delete each other's, such as a shared drop directory.

## Common Scenarios.

There are four to cover here.

First: Fix a Broken Deployment.

A new application was deployed, and the web server can't read the files. They're owned by deploy deploy with mode 700; the web server runs as nginx (RHEL family) or www-data (Debian or Ubuntu).

Namei dash L slash var slash www slash myapp slash index dot html. Diagnose: the permissions on every directory along the path, as well as the file itself.

Sudo chgrp dash capital R nginx slash var slash www slash myapp. Give the web server's group to the content (www-data on Debian and Ubuntu). deploy stays the owner, so the web server can read the files but not change them.

Owner reads and writes, the group reads (and enters directories), everyone else gets nothing.

A tip: Still 403 on the RHEL family? Check SELinux.

On the RHEL family, SELinux adds a second check on top of the permission bits: the web server may read only files labeled as web content. Files moved into slash var slash www with mv keep the label from where they came from, so the bits look right and nginx still gets Permission denied. ls dash capital Z shows the labels, and sudo restorecon dash R V slash var slash www slash myapp resets them to the defaults for that location.

Next: Set Up a Shared Team Directory.

Several developers need to write to slash opt slash project, and new files should automatically be usable by the whole team.

Sudo mkdir slash opt slash project. Create the directory and give it to the team's group.

Sudo chmod 2770 slash opt slash project. The team can read, write and enter it; nobody else can. The leading 2 sets SGID, so new files get the developers group.

Ls dash L D slash opt slash project. Verify: the s in the group's execute position is SGID.

Team members also need a umask of 0002 while working there, or their new files will be group-readable but not group-writable.

Next: Secure Sensitive Files.

Private keys, credentials, and sensitive configuration need restrictive permissions to pass security audits.

Chmod 600 home slash dot ssh slash id ed25519. SSH private key: the owner can read and write it, nobody else can do anything. ssh refuses to use a private key that others can read.

Application secrets: root owns the file and the application's group can read it, so the application can use the secrets but not change them.

Lists any file under slash etc slash myapp that everyone can read. dash perm slash o equals r matches if that bit is set; any output needs a look.

Last: Audit Permissions.

Something is behaving unexpectedly and you suspect permissions. Work from the specific file outward:

Ls dash L slash path slash to slash target. Check the file or directory in question.

Namei dash L slash path slash to slash target slash file. Check every directory on the path: one without execute for you blocks everything below it.

Files anyone can write to: a security problem in web content.

SUID programs: a known, short list.

Sudo find slash opt -nouser. Files whose owner account no longer exists.

## Quick Recap.

chmod: change permissions; symbolic (u x) to change particular bits, octal (755) to set them all; capital X for directories only. chown: change owner and or group: chown user group file; only root can change the owner. umask: removes bits from new files' permissions: 022 gives files 644, directories 755; systemd services use U Mask equals.

SUID (u s / 4xxx): program runs as its owner; audit the list, never add it to your own programs. SGID (g s / 2xxx): program runs with its group; on directories, new files get the directory's group. Sticky bit (t / 1xxx): on directories, only a file's owner can delete or rename it.

Service content pattern: the deploying account owns the files, the service's group can read them (chown dash capital R deploy nginx, chmod dash capital R u equals rw Xg equals r Xo equals); never let a service own what it serves.
