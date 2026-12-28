---
title: "What a TPM Does: Sealed Keys and Measured Boot"
heading: "TPMs: A Safe Place for Keys"
description: "A TPM keeps keys that can't be copied, and releases secrets only to a machine that started as expected. See it work, unlock a disk with it, and know its limits."
date: "2026-12-28 07:46"
reviewed: "2026-12-28"
level: Efficiency
---

A server in a data centre has an encrypted disk. Somebody has to type the passphrase each time it restarts, and it restarts at three in the morning. So the passphrase goes into a file on an unencrypted partition, and the encryption no longer protects anything. Whoever takes the disk gets the key along with it.

What you want is a key that this machine can use and nobody can carry away, and that stops working if the machine has been tampered with. Most computers made in the last ten years have a part for this. It's the **Trusted Platform Module (TPM)**: a small, separate processor with a little storage of its own, either as a chip on the board or inside the main processor's firmware.

This article shows the three things it does, with real commands, then uses it on that encrypted disk. You don't need a machine to spare: a software TPM works for all of it.

:::info[What You'll Learn]
By the end of this article, you'll be able to:

- Make a key that can be used on one machine and never copied from it
- Explain how a TPM records what a machine started
- Lock a secret to that record
- Set up a disk that unlocks itself, and know what that does and doesn't protect
:::

## Keys That Can't Leave

An ordinary private key is a file, and a file can be copied without a trace. A TPM makes the key inside itself and signs things on request. Programs send it data and get back a signature:

```bash title="A key that belongs to this TPM"
tpm2_createprimary -C o -c primary.ctx                       # (1)!
tpm2_create -C primary.ctx -G ecc -u key.pub -r key.priv \
  -a 'fixedtpm|fixedparent|sensitivedataorigin|userwithauth|sign'  # (2)!
tpm2_load -C primary.ctx -u key.pub -r key.priv -c key.ctx
tpm2_sign -c key.ctx -g sha256 -f plain -o message.sig message   # (3)!
```

1. The parent key. It never leaves the TPM either, and it protects the keys made under it.
2. `fixedtpm` and `fixedparent` are what keep the key on this machine, and `sensitivedataorigin` says that the TPM generated it. The attributes are fixed when the key is made.
3. The message goes in and a signature comes out. Any ordinary tool can check it with the public key.

There is a file called `key.priv`, so is that the private key? It's encrypted by the TPM, which has very little storage and keeps its keys outside that way. Copy both files to another machine and its TPM refuses them:

```text title="The same files, on another TPM"
ERROR: Esys_Load(0x1DF) - tpm:parameter(1):integrity check failed
```

An attacker who takes over the machine can still *use* the key while they're there. They can't take it home, so when you lock them out, their access ends. That's the real gain. It suits anything that identifies a machine: a client certificate, a virtual private network (VPN) key, or an SSH host key.

## A Record That Can't Be Rewritten

A TPM has a set of 24 **Platform Configuration Registers (PCRs)**. Each one holds a single fingerprint, and there's no command to set it to a value of your choice. The only thing you can do is **extend** it: the TPM joins the old value to the new one, hashes them together, and stores the result.

```bash title="Extending a register"
tpm2_pcrread sha256:16
#    16: 0x0000000000000000000000000000000000000000000000000000000000000000
tpm2_pcrextend 16:sha256=$(echo -n "kernel-6.1" | sha256sum | cut -d' ' -f1)
tpm2_pcrread sha256:16
#    16: 0xB95488F5E98B59F8CD61C118EB4E2D0E418663A2A7C22769B0A9603584A670BF
```

The final value depends on everything that was added, and on the order. Adding `a` then `b` gave `153D5381…` in the test, and `b` then `a` gave `C1C5916F…`. Nothing can be taken back out.

**Measured boot** uses this. As the computer starts, each stage fingerprints the next one and extends a register with it *before* running it. If a stage has been tampered with, its fingerprint is already recorded by the time it gets control, and it can't undo that. The registers go back to zero only when the machine restarts. (Register 16 is an exception, kept for testing.)

<figure>
<img src="/images/security/tpm/measured_boot.svg" alt="Measured boot. The firmware fingerprints the bootloader and adds the result to a register, then runs it. The bootloader does the same for the kernel. On a normal start the register ends at one value, and the TPM releases the disk key. When the bootloader has been changed, the register ends at a different value, and the TPM refuses." loading="lazy">
<figcaption>The changed bootloader was recorded before it ran, so it's too late to hide.</figcaption>
</figure>

By convention, each register covers one part. Register 0 is the firmware itself, 4 is the boot programs, and 7 is the Secure Boot settings and keys.

## A Secret With a Condition

Put the two together. You can **seal** a secret so that the TPM gives it back only when the registers hold particular values:

```bash title="Seal a key to a register"
tpm2_createpolicy --policy-pcr -l sha256:16 -L pcr.policy
echo -n "disk-key" | tpm2_create -C primary.ctx -L pcr.policy -i- -u sealed.pub -r sealed.priv
tpm2_load -C primary.ctx -u sealed.pub -r sealed.priv -c sealed.ctx

tpm2_unseal -c sealed.ctx -p pcr:sha256:16
# disk-key
```

Now extend the register once more, as a changed boot would, and ask again:

```text title="After something else was added"
ERROR: Esys_Unseal(0x99D) - tpm:session(1):a policy check failed
```

Nobody typed a password, and no program decided. The chip compared two numbers.

## Unlocking a Disk

`systemd` can do all of that for a disk encrypted with Linux Unified Key Setup (LUKS), the usual kind on Linux:

```bash title="Caution: adds a way to unlock this disk"
sudo systemd-cryptenroll --tpm2-device=auto --tpm2-pcrs=7 /dev/nvme0n1p3  # (1)!
```

1. Seals a new key to register 7, and stores it in the disk's own header. Your passphrase still works. Then add `tpm2-device=auto` to the options for this disk in `/etc/crypttab`, and rebuild the initramfs so that it's used at startup.

The server now starts by itself. Take the disk out and put it in another machine, and it stays locked.

**Keep a passphrase or a recovery key, stored somewhere else.** `systemd-cryptenroll --recovery-key` makes one. If the main board fails, the TPM goes with it, and so does everything that only the TPM could open.

### Which Registers?

This is the difficult choice. Every register you add catches more tampering, and breaks more often:

- **Register 7** changes when the Secure Boot settings or keys change. Ordinary updates leave it alone. But it accepts *any* system signed by a key your firmware trusts, not only yours.
- **Registers 0 and 4** change with firmware and bootloader updates. They catch more, and after each update the disk asks for its passphrase until you enrol it again.

Newer systems avoid the problem by sealing to a *signature*: "any kernel measurement that my vendor has signed", and not one exact value. `systemd` supports this with unified kernel images.

### What It Doesn't Protect

With no one to type anything, a machine that's stolen whole will start up, unlock its own disk, and wait at the login screen. The encryption now protects a disk that's been removed. A running system depends on its logins and its patches, like any other.

Some TPMs are separate chips, and send the unlocked key to the processor over wires on the board. People have read it there with cheap equipment, in minutes. For a laptop, or for anything a thief could hold in their hands, add a PIN:

```bash title="Require a PIN as well"
sudo systemd-cryptenroll --tpm2-device=auto --tpm2-pcrs=7 --tpm2-with-pin=yes /dev/nvme0n1p3
```

A short PIN is enough. The TPM counts wrong guesses and locks itself for a while, and nobody can try them anywhere else.

## Proving It to Someone Else

The third thing a TPM does is answer a question from another computer: *what did you start?* This is **remote attestation**. The other side sends a random number, and the TPM signs its registers together with that number:

```bash title="Ask for a signed record, then check it"
# ak is a signing key made for this, with tpm2_createek and tpm2_createak
tpm2_quote -c ak.ctx -l sha256:0,7 -q $NONCE -m quote.msg -s quote.sig -o quote.pcrs -g sha256
tpm2_checkquote -u ak.pub -m quote.msg -s quote.sig -f quote.pcrs -g sha256 -q $NONCE
```

The random number stops a machine from replaying an old, clean answer. In the test, checking the same quote against a different number failed with `Error validating nonce from quote`.

A server can then demand a good answer before it hands out a credential or lets a machine join a cluster. Cloud providers do this for their shielded and confidential virtual machines, and Keylime is an open-source project that does it for your own. The hard part is knowing which values are good. Each update changes them, so somebody has to keep the list current.

## Where You'll Meet One

- **Windows** requires a TPM from version 11, and BitLocker uses it to unlock the disk.
- **Cloud virtual machines** have a virtual TPM. It behaves the same, and it's run by the provider, so the provider is part of what you're trusting.
- **Macs and phones** have their own version, such as Apple's Secure Enclave.
- **Hardware security modules (HSMs)** do the same job for a whole organization: faster, tougher, and much more expensive. A [certificate authority](/security/essentials/certificate_authorities/) keeps its root key in one.
- **Security keys** and **passkeys** use the same idea for people: the private key stays in the device, and signs when you ask it to.

Check whether a Linux machine has one:

```bash title="Is there a TPM? (read-only)"
systemd-analyze has-tpm2
cat /sys/class/tpm/tpm0/tpm_version_major   # 2
```

To try the commands in this article without touching the real one, use `swtpm`, a TPM in software. It only has room for a few loaded keys, so if it says `out of memory for object contexts`, run `tpm2_flushcontext -t` and try again. **Don't practise on the TPM that unlocks your disk.** Clearing it destroys the keys inside.

## Practice Exercises

::::question[Exercise 1: After the Update]{collapsed}
A server unlocks its disk with registers 0, 4 and 7. After a firmware update, it stops and asks for a passphrase. Is it broken? What do you do?

:::tip[Solution]{collapsed}
It's working as designed. The firmware is measured into register 0, the value changed, and the TPM refused. It can't tell an update from an attack.

Type the passphrase, and confirm that the update is one you made. Then remove the old enrolment and enrol again, which seals the key to the new values. If this happens often, use register 7 alone, or signed measurements.
:::
::::

::::question[Exercise 2: Still Inside]{collapsed}
An attacker has root on a server whose VPN key is in its TPM. A colleague says that the key is safe. Is that right?

:::tip[Solution]{collapsed}
They can't copy it, but they can use it for as long as they're on the machine, and connect to anything that it can.

The difference shows afterwards. Once you've removed them, the key can't be used from anywhere else. A key in a file would have to be treated as stolen. Replace this one too, to be safe, but you know when the misuse ended.
:::
::::

::::question[Exercise 3: Choose the Protection]{collapsed}
You have a rack server in a locked room, and a laptop that travels. Both have encrypted disks. How would you unlock each?

:::tip[Solution]{collapsed}
**The server:** TPM alone. It has to restart unattended, and the likely loss is a disk that's been replaced and thrown away.

**The laptop:** TPM with a PIN. The likely loss is the whole machine, and without a PIN it would unlock itself for the thief. A person is there to type it anyway.

Both need a recovery key that's stored somewhere else.
:::
::::

## Quick Recap

| Idea | In one line |
| :--- | :--- |
| **TPM** | A small separate processor that keeps keys and records |
| **Non-exportable key** | Can be used on this machine, and not copied from it |
| **PCR** | A register that can be added to and never rewritten |
| **Sealing** | The secret comes back only if the registers match |
| **Attestation** | A signed record of what the machine started |
| **What it can't stop** | Someone who's already in control of the running machine |

## What's Next

**[Encrypting Secrets at Rest](/k8s/efficiency/secrets_at_rest/)**: the same question, one level up. Where do you keep the key when a whole cluster needs it?

## Further Reading

### Documentation

- [systemd-cryptenroll](https://www.freedesktop.org/software/systemd/man/latest/systemd-cryptenroll.html): every option for unlocking disks, with a table of the registers
- [tpm2-tools](https://tpm2-tools.readthedocs.io/en/latest/): the commands used here
- [TPM 2.0 specification](https://trustedcomputinggroup.org/resource/tpm-library-specification/): long, and the final word

### Projects

- [Keylime](https://keylime.dev/): remote attestation for a fleet of machines

### Related Articles

- [Roots of Trust](/security/essentials/root_of_trust/): Secure Boot, and how it differs from measured boot
- [Public-Key Cryptography](/cs/efficiency/security/public_key_cryptography/): what signing means
