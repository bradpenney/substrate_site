---
title: "What Is a Root of Trust? Chains, Secure Boot and Keys"
heading: "Roots of Trust"
description: "Every security check relies on something that wasn't checked. Follow the chain through certificates, software signing and Secure Boot, and see where it ends."
date: "2026-12-28 07:52"
reviewed: "2026-12-28"
level: Essentials
---

You download a program and check its signature. It's valid, so you run it. The signature was checked by another program, on your operating system. Who checked that one? The operating system was started by a bootloader, which was started by the firmware, which came with the machine.

At some point you reach a part that nothing checked. If it's bad, everything above it can lie to you, including the program that said "valid signature". That part is the **root of trust**. You can't avoid having one. You can know what it is, make it small, and make it hard to change.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Explain a chain of trust, and find the root of one
- Follow the chain a computer uses to start itself safely
- Tell Secure Boot and measured boot apart
- Name the roots your own systems depend on, and what you'd do if you lost one
:::

## A Chain and Its Root

A **chain of trust** is a list in which each item vouches for the next. You've used one today: your browser checked a website's certificate against an authority, and that authority against a list that came with the browser.

<figure>
<img src="/images/security/root_of_trust/chains.svg" alt="Three chains of trust side by side, each read from the bottom up. For a website: the root certificate in the trust store vouches for an intermediate, which vouches for the site's certificate. For a package: a public key that came with the operating system vouches for the package list, which vouches for the package. For a computer starting up: a key in the firmware vouches for the bootloader, which vouches for the kernel. The bottom block of each is highlighted: nothing vouches for it." loading="lazy">
<figcaption>Three different jobs, and the same shape. Nothing checks the block at the bottom.</figcaption>
</figure>

| Chain | The root | How it got there |
| :--- | :--- | :--- |
| A website's certificate | A list of root certificates | With your operating system or browser |
| An operating system package | The distribution's public key | On the installation image |
| A container image's signature | A public key, or a login provider's identity | You wrote it in a policy |
| An SSH server's identity | The fingerprint in `known_hosts` | You typed `yes` the first time |
| The computer itself | Keys in the firmware | At the factory |

The last column deserves the most attention. The mathematics in the middle of these chains almost never fails. What fails is how the root got there, or who can change it. The SSH row is a good example: the whole chain rests on a person comparing a fingerprint, and [hardly anyone does](/linux/day_one/getting_access/).

## Starting a Computer

This is the chain that all the others stand on. Each stage loads the next one and hands over control completely, so a bad stage can hide from everything that starts after it. Malware that sits below the operating system is called a **bootkit**. It survives a reinstall, and the operating system can't see it.

### Secure Boot: Refuse What Isn't Signed

**Secure Boot** makes each stage check a signature on the next one before running it. On most computers with Unified Extensible Firmware Interface (UEFI) firmware, it goes like this:

1. **The firmware** holds a list of keys it accepts, and a list of things it refuses even if they're signed. It checks the first program on the disk.
2. **`shim`** is that program on most Linux systems. It's small, and signed by Microsoft, because computer makers ship with Microsoft's key installed. It carries the distribution's own key and checks the next stage with that.
3. **The bootloader,** usually GRUB, checks the kernel.
4. **The kernel** checks its modules, and refuses unsigned ones.

You can ask a Linux machine whether it's on:

```bash title="Is Secure Boot on? (read-only)"
mokutil --sb-state
# SecureBoot enabled
```

It has limits, and it's better to know them. It checks that each stage is *signed*, and a signed program can still have a hole in it. In 2022 a bootkit called BlackLotus got past Secure Boot by bringing along an old Windows bootloader. The bootloader was properly signed by Microsoft, and had a known bug. The defence is that list of refusals, and it only works if it's kept up to date. That's one good reason to install firmware updates.

### Measured Boot: Write Down What Ran

**Measured boot** doesn't stop anything. Each stage takes a fingerprint of the next one and records it in a chip that software can't rewrite, then carries on. Afterwards, the record shows exactly what was started.

That sounds weaker, and it answers a question that Secure Boot can't: *is this the machine I think it is, running what I expect?* Another computer can ask for the record and decide whether to hand over a password or a disk key. The chip is a Trusted Platform Module, and it has [an article of its own](/security/efficiency/tpm/).

| | Secure Boot | Measured boot |
| :--- | :--- | :--- |
| **Does what** | Refuses unsigned code | Records whatever runs |
| **Decided by** | The machine itself | Anyone who reads the record |
| **Weakness** | Signed code with a bug in it | Useless if nobody looks |

They work together, and a machine can use both.

## What Makes a Good Root

Since the root can't be checked, its strength has to come from other things:

- **Small.** Less code means fewer mistakes. The first code a processor runs is often a few kilobytes in read-only memory.
- **Hard to change.** Hardware is better than a file. A file that only root can write is better than one that anyone can.
- **Rarely used.** A certificate authority keeps its root key in a safe and signs with [another key](/security/essentials/certificate_authorities/) day to day. A key that's never online is hard to steal.
- **Replaceable.** It will leak or expire one day. If nobody has ever practised changing it, that day will be a very long one.

The last two pull against the second. A key burned into hardware can't be altered by an attacker, and it can't be altered by you either.

## The Roots in Your Own Systems

A platform has a handful of these, and few teams have them written down. Common ones:

- **The Git hosting account that can change the deployment repository.** With GitOps, whoever controls that repository controls production.
- **The cloud account's owner login,** and the email address that can reset its password.
- **The domain registrar.** Whoever controls the domain can get certificates for it and receive its email.
- **The cluster's certificate authority key.** In Kubernetes it can sign a certificate for any user, administrators included.
- **The key that opens your secret store,** or your encrypted backups.

For each one, write down four things: where it is, who can use it, how you'd notice it being used, and how you'd replace it. The email address behind the cloud account is the one that surprises people. If it has a weak password, then so does everything else.

:::tip[Signing only helps if something checks]
Signing container images is popular, and it does nothing by itself. The value comes from an [admission rule](/k8s/essentials/admission_policies/) or a deployment tool that refuses unsigned ones. A chain with a missing link isn't weaker. It isn't a chain.
:::

## Practice Exercises

::::question[Exercise 1: curl and a Checksum]{collapsed}
An install page says to download `tool.tar.gz` and compare it with the checksum on the same page. What does that protect you from, and what doesn't it? What's the root?

:::tip[Solution]{collapsed}
It catches a damaged download. It doesn't catch an attacker who changed the file on that website, because they'd change the checksum next to it too.

The root is the website, and through it, the certificate authorities your browser trusts. A signature made with a key that you got some other way would be a separate root, and a better one.
:::
::::

::::question[Exercise 2: Find the Root]{collapsed}
Your cluster only runs images signed by your build pipeline. Trace the chain. What would an attacker go after?

:::tip[Solution]{collapsed}
The cluster trusts the signature, the signature comes from the pipeline's key or identity, and the pipeline does what its configuration in Git says. Whoever can change that configuration can get anything signed.

So the target is the repository, or an account that can approve changes to it, and not the signing itself. Protect the branch, require a second person's review, and require hardware keys for login.
:::
::::

::::question[Exercise 3: Same Signature, Old Bug]{collapsed}
A server has Secure Boot on. An attacker with administrator access replaces its kernel with an older one from the same distribution, which has a known flaw. Will the machine start?

:::tip[Solution]{collapsed}
Probably yes. The old kernel has a valid signature, so Secure Boot accepts it unless that version has been put on the refusal list.

Measured boot would show it, since the older kernel has a different fingerprint. That only helps if something compares the record with what it expects.
:::
::::

## Quick Recap

| Idea | In one line |
| :--- | :--- |
| **Chain of trust** | Each item vouches for the next |
| **Root of trust** | The first item, which nothing vouches for |
| **Where roots go wrong** | How they were delivered, and who can change them |
| **Secure Boot** | Refuses to start unsigned code |
| **Measured boot** | Records what was started |
| **A good root** | Small, hard to change, rarely used, and replaceable |

## What's Next

**[Certificate Authorities](/security/essentials/certificate_authorities/)**: the best-known chain of all, seen from the side of the people who hold the root.

## Further Reading

### Documentation

- [Secure Boot in Debian](https://wiki.debian.org/SecureBoot): how shim, GRUB and the kernel fit together
- [Kernel module signing](https://docs.kernel.org/admin-guide/module-signing.html): the last step of the boot chain
- [NIST SP 800-193](https://csrc.nist.gov/pubs/sp/800/193/final): protecting firmware, and recovering it

### Deep Dives

- [Microsoft's guidance on BlackLotus](https://www.microsoft.com/en-us/security/blog/2023/04/11/guidance-for-investigating-attacks-using-cve-2022-21894-the-blacklotus-campaign/): what a bootkit leaves behind
- [SLSA](https://slsa.dev/): building a chain from source code to the finished program

### Related Articles

- [Public-Key Cryptography](/cs/efficiency/security/public_key_cryptography/): how a signature proves anything
- [Trust Boundaries](/security/essentials/trust_boundaries/): where the checks belong
