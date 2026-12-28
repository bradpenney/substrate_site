---
title: "Locking Down an SSH Server"
---

Substrate. Linux, Processes and Isolation. Locking Down an SSH Server.

[pause 1]

A server with Secure Shell (SSH) open to the internet starts getting login attempts within hours. Programs try common usernames with lists of leaked passwords, all day, on every address there is. They only need one account with a bad password.

You can make that kind of attack pointless with five lines of configuration. The lines are easy. The harder part is knowing that they took effect, because SSH can read a perfectly good setting and ignore it. This article applies the five, shows how one gets ignored, checks the result from outside, and does it all without locking you out. It assumes you already log in with a key.

What You'll Learn.

By the end of this article, you'll be able to:

Turn off password logins and limit which accounts can connect. Find out what the SSH server is really using, whatever the files say. Change SSH settings on a remote machine without losing access to it. Limit what a single key can do. Decide when to move from keys to certificates.

## Before You Change Anything.

You're about to edit the settings of the thing you're connected through. Two habits make that safe:

Keep your current session open. Restarting the SSH server doesn't close connections that already exist, so this one still works if the new settings are wrong. Test with a second connection. Open a new terminal and log in again. Close the first only when the second works.

Know your way back in as well: the console in your cloud provider's website, or a keyboard and screen.

Then confirm that your key works on its own. The dash O option refuses to fall back to a password:

The command is on the page.

If that fails, stop here and fix the key first.

## Five Settings.

The server's settings are in slash etc slash ssh slash sshd config, which on current systems also reads every file in slash etc slash ssh slash sshd config dot d. Leave the main file alone and add your own:

The page shows it.

Here are five settings and, for each one, what it does.

Password Authentication no: Refuses passwords, so there's nothing to guess.

Kbd Interactive Authentication no: Closes the second way of asking for a password, which is on unless a system turns it off.

Permit Root Login no: Makes people log in as themselves and use sudo, so the logs have names in them.

Allow Groups ssh-users: Lets in only members of this group. Everyone else is refused, even with a valid key.

X11 Forwarding no: Turns off remote graphical windows, which a server rarely needs.

Allow Groups is the one that catches what you forgot. Service accounts, an old colleague's account, and the test user from two years ago are all shut out unless somebody adds them. Create the group and add yourself before you load the new settings:

Sudo groupadd ssh-users. Sudo usermod dash eh G ssh-users deploy.

This is written as commands to show each step. On servers you look after for real, put the file and the group in whatever configures them, so that the next server gets the same.

## The First Value Wins.

In most configuration, a later setting replaces an earlier one. SSH does the opposite: for each setting, the server uses the first value it finds and ignores the rest. The files in sshd config dot d are read in alphabetical order, before the main file's own settings.

That matters because something may be in there already. Many cloud images come with a file that turns passwords on. If you number yours 99, to have the last word, it has none:

In the figure: Two versions of the sshd config dot d folder, read from top to bottom. On the left, 50-cloud-init dot conf says Password Authentication yes and is read first; 99-hardening dot conf says no and is ignored, so passwords still work. On the right, 00-hardening dot conf says no and is read first, so passwords are refused.

Both files are valid, so the server starts without a word of complaint. In a test with these two files, the password login still worked. That's why the file above is called 00-hardening dot conf.

## Check, Load, Prove.

Don't rely on reading the files. Ask the server what it ended up with:

Sudo sshd dash T. Prints nothing when the files are valid. A misspelled setting is reported with its file and line, and would stop the server from starting, so always run this first.

Prints the settings the server would use, after every file has been read. If this disagrees with your file, another file got there first.

If those five lines are right, load them. The service is ssh on Ubuntu and Debian, and sshd on Fedora, Red Hat and Rocky:

The command is on the page.

Now try it from another machine, with your first session still open. Ask the server which ways of logging in it offers:

The command is on the page.

The word in brackets is the whole list. If it says publickeypassword, passwords are still on. Finish with a normal login in a new terminal, to be sure that you can still get in.

## Limit What a Key Can Do.

Some keys belong to programs: a backup job, or a deployment pipeline. That key sits on another machine without a person watching it, so limit what it's worth if it's stolen. Put the limits in front of the key in home slash dot ssh slash authorized keys:

The page shows it.

restrict turns off everything optional: port forwarding, agent forwarding, and a terminal. command runs that program whatever the client asked for. Logging in with this key and typing whoami runs the backup. from accepts the key only from that address.

## What the Logs Show.

The server logs each login with the key that was used, and each refusal with a reason:

The page shows it.

ssh-keygen dash L F home slash dot ssh slash authorized keys prints the same kind of fingerprint for each key in the file, so you can match a login to a key. This is one reason for each person and each program to have their own.

The failed attempts won't stop, and once passwords are off they can't succeed. They're still noise and load. OpenSSH 9.8 and later slows down addresses that keep failing, through a setting called Per Source Penalties. On older versions, fail2ban does a similar job by reading the logs.

## Better: Don't Leave the Door on the Street.

A server that the internet can't reach doesn't get attempts at all. If only your team needs SSH, allow it in the firewall only from a private network, a virtual private network (VPN), or a single jump host. Then the settings here are your second line of defence.

Moving SSH to another port doesn't do this. It quiets the logs, and anyone who scans the machine still finds it.

## When Keys Pile Up: Certificates.

Keys have one lasting weakness: they work until somebody removes them. With ten people and fifty servers, that's hundreds of lines in authorized keys files, and somebody has to delete the right ones on the day a person leaves.

SSH certificates solve that. You keep one signing key, called a certificate authority (CA). It signs a person's ordinary key for a few hours at a time, and every server trusts the CA instead of a list of keys:

dash S is the CA's private key. dash capital I is the name that appears in the logs. dash N is the account it may log in to. dash capital V is how long it lasts.

After eight hours the certificate stops working, and there's nothing to clean up. The server's log names the person even when several share an account: ID alice serial 0 CA ED25519 SHA256 port 5 times Ys,.

The CA's private key can now let anyone into everything, so it shouldn't be a file on a laptop. In practice a service holds it and signs a key after a normal company login. HashiCorp Vault, step-ca and Teleport can all do this. For a handful of servers, keys and Allow Groups are enough. Once people join and leave every month, certificates are the better answer.

## Quick Recap.

Here are seven goals and, for each one, how.

Nothing to guess: Password Authentication no and Kbd Interactive Authentication no.

Only the people you chose: Allow Groups.

Your settings win: A file that sorts first, such as 00-hardening dot conf.

Know what's in force: sudo sshd dash capital T.

Don't get locked out: Keep one session open, test with another.

A program's key: restrict, command and from.

Access that ends by itself: Certificates.
