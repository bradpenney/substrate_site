---
title: "Harden an SSH Server: Keys Only, and Prove It"
heading: "Locking Down an SSH Server"
description: "Turn off password logins, limit who can connect, and check what sshd really does. Includes the config file order that leaves passwords on without warning."
date: "2026-12-28 07:28"
reviewed: "2026-12-28"
level: Efficiency
---

A server with Secure Shell (SSH) open to the internet starts getting login attempts within hours. Programs try common usernames with lists of leaked passwords, all day, on every address there is. They only need one account with a bad password.

You can make that kind of attack pointless with five lines of configuration. The lines are easy. The harder part is knowing that they took effect, because SSH can read a perfectly good setting and ignore it. This article applies the five, shows how one gets ignored, checks the result from outside, and does it all without locking you out. It assumes you already [log in with a key](/linux/day_one/getting_access/#password-or-key).

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Turn off password logins and limit which accounts can connect
- Find out what the SSH server is really using, whatever the files say
- Change SSH settings on a remote machine without losing access to it
- Limit what a single key can do
- Decide when to move from keys to certificates
:::

## Before You Change Anything

You're about to edit the settings of the thing you're connected through. Two habits make that safe:

1. **Keep your current session open.** Restarting the SSH server doesn't close connections that already exist, so this one still works if the new settings are wrong.
2. **Test with a second connection.** Open a new terminal and log in again. Close the first only when the second works.

Know your way back in as well: the console in your cloud provider's website, or a keyboard and screen.

Then confirm that your key works on its own. The `-o` option refuses to fall back to a password:

```bash title="Does the key work without a password?"
ssh -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no deploy@server.example.com
```

If that fails, stop here and fix the key first.

## Five Settings

The server's settings are in `/etc/ssh/sshd_config`, which on current systems also reads every file in `/etc/ssh/sshd_config.d/`. Leave the main file alone and add your own:

```text title="/etc/ssh/sshd_config.d/00-hardening.conf"
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowGroups ssh-users
X11Forwarding no
```

| Setting | What it does |
| :--- | :--- |
| `PasswordAuthentication no` | Refuses passwords, so there's nothing to guess |
| `KbdInteractiveAuthentication no` | Closes the second way of asking for a password, which is on unless a system turns it off |
| `PermitRootLogin no` | Makes people log in as themselves and use `sudo`, so the logs have names in them |
| `AllowGroups ssh-users` | Lets in only members of this group. Everyone else is refused, even with a valid key |
| `X11Forwarding no` | Turns off remote graphical windows, which a server rarely needs |

`AllowGroups` is the one that catches what you forgot. Service accounts, an old colleague's account, and the test user from two years ago are all shut out unless somebody adds them. Create the group and add yourself **before** you load the new settings:

```bash title="Create the group and join it"
sudo groupadd ssh-users
sudo usermod -aG ssh-users deploy
```

This is written as commands to show each step. On servers you look after for real, put the file and the group in whatever configures them, so that the next server gets the same.

## The First Value Wins

In most configuration, a later setting replaces an earlier one. SSH does the opposite: **for each setting, the server uses the first value it finds and ignores the rest.** The files in `sshd_config.d` are read in alphabetical order, before the main file's own settings.

That matters because something may be in there already. Many cloud images come with a file that turns passwords on. If you number yours `99`, to have the last word, it has none:

<figure>
<img src="/images/linux/ssh_server/first_wins.svg" alt="Two versions of the sshd_config.d folder, read from top to bottom. On the left, 50-cloud-init.conf says PasswordAuthentication yes and is read first; 99-hardening.conf says no and is ignored, so passwords still work. On the right, 00-hardening.conf says no and is read first, so passwords are refused." loading="lazy">
<figcaption>The same two settings, in a different order. Only the file's name changed.</figcaption>
</figure>

Both files are valid, so the server starts without a word of complaint. In a test with these two files, the password login still worked. That's why the file above is called `00-hardening.conf`.

## Check, Load, Prove

Don't rely on reading the files. Ask the server what it ended up with:

```bash title="Check the syntax, then the result"
sudo sshd -t  # (1)!
sudo sshd -T | grep -E '^(passwordauth|kbdinter|permitroot|allowgroups|x11forw)'  # (2)!
# permitrootlogin no
# passwordauthentication no
# kbdinteractiveauthentication no
# x11forwarding no
# allowgroups ssh-users
```

1. Prints nothing when the files are valid. A misspelled setting is reported with its file and line, and would stop the server from starting, so always run this first.
2. Prints the settings the server would use, after every file has been read. If this disagrees with your file, another file got there first.

If those five lines are right, load them. The service is `ssh` on Ubuntu and Debian, and `sshd` on Fedora, Red Hat and Rocky:

```bash title="Caution: applies the new settings to new connections"
sudo systemctl reload ssh    # Ubuntu and Debian
sudo systemctl reload sshd   # Fedora, Red Hat, Rocky
```

Now try it from another machine, with your first session still open. Ask the server which ways of logging in it offers:

```bash title="What does the server accept?"
ssh -o PreferredAuthentications=none deploy@server.example.com
# deploy@server.example.com: Permission denied (publickey).
```

The word in brackets is the whole list. If it says `(publickey,password)`, passwords are still on. Finish with a normal login in a new terminal, to be sure that you can still get in.

## Limit What a Key Can Do

Some keys belong to programs: a backup job, or a deployment pipeline. That key sits on another machine without a person watching it, so limit what it's worth if it's stolen. Put the limits in front of the key in `~/.ssh/authorized_keys`:

```text title="A key that can only do one thing"
restrict,command="/usr/local/bin/run-backup",from="10.0.0.12" ssh-ed25519 AAAAC3Nz... backup-job
```

- **`restrict`** turns off everything optional: port forwarding, agent forwarding, and a terminal.
- **`command`** runs that program whatever the client asked for. Logging in with this key and typing `whoami` runs the backup.
- **`from`** accepts the key only from that address.

## What the Logs Show

The server logs each login with the key that was used, and each refusal with a reason:

```text title="sudo journalctl -u ssh (or -u sshd)"
Accepted publickey for deploy from 203.0.113.5 port 54032 ssh2: ED25519 SHA256:XZZMSHPtrwDXgvZaR0Rs...
User guest from 203.0.113.5 not allowed because none of user's groups are listed in AllowGroups
```

`ssh-keygen -lf ~/.ssh/authorized_keys` prints the same kind of fingerprint for each key in the file, so you can match a login to a key. This is one reason for each person and each program to have their own.

The failed attempts won't stop, and once passwords are off they can't succeed. They're still noise and load. OpenSSH 9.8 and later slows down addresses that keep failing, through a setting called `PerSourcePenalties`. On older versions, `fail2ban` does a similar job by reading the logs.

## Better: Don't Leave the Door on the Street

A server that the internet can't reach doesn't get attempts at all. If only your team needs SSH, allow it in the firewall only from a private network, a virtual private network (VPN), or a single [jump host](/tools/efficiency/ssh_mastery/#the-basics-direct-and-jump-host-connections). Then the settings here are your second line of defence.

Moving SSH to another port doesn't do this. It quiets the logs, and anyone who scans the machine still finds it.

## When Keys Pile Up: Certificates

Keys have one lasting weakness: they work until somebody removes them. With ten people and fifty servers, that's hundreds of lines in `authorized_keys` files, and somebody has to delete the right ones on the day a person leaves.

**SSH certificates** solve that. You keep one signing key, called a certificate authority (CA). It signs a person's ordinary key for a few hours at a time, and every server trusts the CA instead of a list of keys:

```bash title="Sign a key for eight hours"
ssh-keygen -s user_ca -I alice -n deploy -V +8h id_ed25519.pub  # (1)!
```

1. `-s` is the CA's private key. `-I` is the name that appears in the logs. `-n` is the account it may log in to. `-V` is how long it lasts.

```text title="On every server, in 00-hardening.conf"
TrustedUserCAKeys /etc/ssh/user_ca.pub
```

After eight hours the certificate stops working, and there's nothing to clean up. The server's log names the person even when several share an account: `ID alice (serial 0) CA ED25519 SHA256:5xYs...`.

The CA's private key can now let anyone into everything, so it shouldn't be a file on a laptop. In practice a service holds it and signs a key after a normal company login. HashiCorp Vault, `step-ca` and Teleport can all do this. For a handful of servers, keys and `AllowGroups` are enough. Once people join and leave every month, certificates are the better answer.

## Practice Exercises

::::question[Exercise 1: It Says No, and It Means Yes]{collapsed}
`grep PasswordAuthentication /etc/ssh/sshd_config` prints `PasswordAuthentication no`. A scan reports that the server accepts passwords. Who's right, and how do you find the cause?

:::tip[Solution]{collapsed}
The scan. `sudo sshd -T | grep passwordauth` will agree with it.

The main file reads `sshd_config.d` first, so a file in there set it to `yes` before your line was reached. `sudo grep -ri passwordauth /etc/ssh/sshd_config.d/` finds it. Put your setting in a file that sorts first, and run `sshd -T` again.
:::
::::

::::question[Exercise 2: Locked Out]{collapsed}
You add `AllowGroups ssh-users`, reload, and your second terminal says `Permission denied (publickey)`. Your key hasn't changed. What happened, and how do you fix it?

:::tip[Solution]{collapsed}
Your account isn't in `ssh-users`. The server refuses you with the same message it gives for a bad key, so the client can't tell the difference. The server's log can: *none of user's groups are listed in AllowGroups*.

Your first session is still open. Run `sudo usermod -aG ssh-users $USER` there and try the second terminal again.
:::
::::

::::question[Exercise 3: The Pipeline's Key]{collapsed}
A deployment pipeline logs in as `deploy` and runs one script. Its key was copied from an engineer's laptop two years ago. What would you change?

:::tip[Solution]{collapsed}
1. **Give the pipeline its own key,** so its logins can be told apart from the engineer's, and either can be removed without breaking the other.
2. **Restrict it** with `restrict`, `command` set to that script, and `from` if the pipeline has a fixed address.
3. **Remove the old key** from the pipeline. If the pipeline's storage might have been read by others, the engineer needs a new key too.
:::
::::

## Quick Recap

| Goal | How |
| :--- | :--- |
| **Nothing to guess** | `PasswordAuthentication no` and `KbdInteractiveAuthentication no` |
| **Only the people you chose** | `AllowGroups` |
| **Your settings win** | A file that sorts first, such as `00-hardening.conf` |
| **Know what's in force** | `sudo sshd -T` |
| **Don't get locked out** | Keep one session open, test with another |
| **A program's key** | `restrict`, `command` and `from` |
| **Access that ends by itself** | Certificates |

## What's Next

**[Linux Capabilities](/linux/efficiency/capabilities/)**: with the way in covered, the next step is limiting what the programs on the server can do once they're running.

## Further Reading

### Official Documentation

- [sshd_config(5)](https://man.openbsd.org/sshd_config): every server setting, including the rule about the first value
- [ssh-keygen(1)](https://man.openbsd.org/ssh-keygen): the section on certificates
- [OpenSSH release notes](https://www.openssh.com/releasenotes.html): which version added what

### Guides

- [Mozilla's OpenSSH guidelines](https://infosec.mozilla.org/guidelines/openssh): recommended settings, including ciphers

### Related Articles

- [SSH Mastery](/tools/efficiency/ssh_mastery/): the client's side: aliases, jump hosts and keys
- [SSH Tunnels Explained](/networking/essentials/tunneling/ssh_tunnels/): what port forwarding makes possible, and why `restrict` turns it off
- [Users and Groups](/linux/essentials/users_and_groups/): managing the accounts themselves
