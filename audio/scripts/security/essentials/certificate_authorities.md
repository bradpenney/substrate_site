---
title: "Certificate Authorities"
---

Substrate. Security, Where Trust Comes From. Certificate Authorities.

[pause 1]

In the summer of 2011, someone broke into a Dutch company called DigiNotar and made themselves a certificate for google dot com. It was a real one. Every browser accepted it, and it was used to read the email of people in Iran. Google had done nothing wrong. DigiNotar was one of the many companies that every browser believed, and that was enough.

DigiNotar was a certificate authority (CA): an organization that says which key belongs to which name. Browser makers removed it from their lists within days, and the company was bankrupt within a month.

You use public CAs all the time, and sooner or later you'll probably run a private one. Kubernetes creates one the moment you install it. This article explains what a CA does, how to keep a mistake from becoming a DigiNotar, and what the errors mean when a chain doesn't hold.

It follows on from TLS Basics, which covers what's in a certificate and how a client checks one.

What You'll Learn.

By the end of this article, you'll be able to:

Explain what a CA promises, and what it doesn't. Say why the root key stays offline, and what intermediates are for. Limit a CA so that it can only sign for your own names. Decide between a public and a private CA. Read the verification errors that openssl prints.

## What a CA Promises.

A certificate is a short statement: this public key belongs to this name, until this date. The CA signs it. The signature is the easy part, since any laptop can make one. What a CA adds is the check it does first.

For an ordinary public certificate, the check is that you control the name. The CA asks you to put a certain value in the domain's DNS or on its web server, then looks for it. That's all. It doesn't promise that the site is honest, or that the company is what it says. A phishing site can have a perfectly good certificate for its own misleading name.

The client's side is a list. A trust store holds the root certificates that your system believes, and it's longer than most people expect:

The command is on the page.

Any one of those can vouch for any name. That was the lesson of DigiNotar: your site is only as safe as the weakest CA on the list, whichever one you chose yourself. Two things have been added since then to make up for it. Certificate Transparency and CAA records let you see what's been issued for your names, and say who may issue it.

## Root, Intermediate, Leaf.

A CA doesn't sign your certificate with the key that everyone trusts. There's a layer in between:

In the figure: Three layers. At the top, the root CA: its key is kept offline and used a few times a year, and its certificate lasts ten years or more. It signs an intermediate, or issuing, CA, which is online, signs all day, and lasts about a year. That signs leaf certificates for servers, which last days or weeks. If the intermediate is stolen, the root signs a new one and clients change nothing. If the root is stolen, every client's trust store has to change.

The root is in everybody's trust store, so replacing it means changing every client. Its key stays offline, usually in a hardware security module (HSM): a device that signs with a key and never gives it out. It comes out a few times a year, to sign intermediates. The intermediate, or issuing CA, does the daily work. It has to be online, so it's the one likely to be stolen. If it is, you revoke it and the root signs another one. Clients don't change anything.

The leaf belongs to one server, and it can't sign other certificates.

## Limit What It Can Sign.

A CA certificate can carry its own limits, and clients enforce them. These are the ones to put on an intermediate for your company's internal names:

The page shows it.

CA TRUE marks it as a CA. A leaf has CA FALSE, and that one word stops every website owner from being able to sign for other sites. pathlen port 0 means that it can sign leaves, and can't create further CAs below itself. name Constraints means that it's only believed for names under internal dot example dot com.

critical tells a client to reject the certificate if it doesn't understand the rule, instead of skipping it.

The third is the valuable one. Without it, a private CA that you install on every laptop could sign a certificate for your bank, and those laptops would accept it. With it, a stolen key is limited to your own internal names. Here's a certificate for www dot bank dot example, signed by the intermediate above:

The page shows it.

The signature on it is good. The client refuses it because of who signed it.

## Public or Private?

Here is how Public CA and Private CA compare, point by point.

Trusted by: for Public CA, Every browser and system; for Private CA, Only the clients you set up.

Names: for Public CA, Public domains you control; for Private CA, Anything, including internal names.

Names become public: for Public CA, Yes, in the transparency logs; for Private CA, No.

Cost: for Public CA, Free from Let's Encrypt and others; for Private CA, Your time, and a key to protect.

Use it for: for Public CA, Anything a stranger's browser visits; for Private CA, Service-to-service, internal tools, client certificates.

If a public CA can do the job, use it. Even an internal tool can have a public certificate, if its name is under a domain you own and you prove control through DNS. Then no client needs any setup.

Choose a private CA when names have to stay private, when you issue certificates to programs or people and not to websites, or when you need thousands that last a few hours each.

## Running One.

Generating the keys is five minutes' work with openssl. The rest is what makes it a CA and not a liability, so use something built for it: a cloud provider's private CA service, HashiCorp Vault, step-ca, or cert-manager inside Kubernetes. Then make sure of five things:

The root key is offline, or in an HSM or a cloud key service. It's never in a cluster, a pipeline or a Git repository. Each environment has its own intermediate, with name constraints. Staging can't sign for production. Leaves are short and automatic. With certificates that last a day, a stolen one is soon useless, and you hardly need revocation.

Every signature is logged, and somebody looks when an unexpected name appears. You've practised replacing it. Put the new root in every trust store before the old one is due to go, run with both for a while, then remove the old one.

That last point catches people. A root made with a ten-year life expires ten years later, on everything at once, long after the person who made it has left. Put the date in a calendar that the team owns.

## Reading the Errors.

These all came from one small test CA. The first line is a good chain, and each of the others has one thing wrong:

The command is on the page.

Here are seven errors and, for each one, what's wrong and the fix.

unable to get local issuer certificate, at depth 0: what's wrong, The intermediate is missing; fix, The server must send the full chain.

unable to get local issuer certificate, at depth 1: what's wrong, The root isn't in this client's trust store; fix, Install the root there.

certificate has expired: what's wrong, It's out of date, or this machine's clock is wrong; fix, Renew it, and find out why that wasn't automatic.

hostname mismatch: what's wrong, It's for another name; fix, Reissue with the right name.

invalid CA certificate: what's wrong, A leaf was used to sign something; fix, Sign with the real CA.

path length constraint exceeded: what's wrong, There's an extra CA in the chain; fix, Sign from the right level.

permitted subtree violation: what's wrong, The name is outside the CA's limits; fix, Use the right CA for that name.

The first two have the same words, and the depth tells them apart. Depth 0 is the server's own certificate, and the number goes up towards the root. It says how far the check got before it ran out of chain.

None of them should be fixed by turning verification off. curl dash K makes the message go away by no longer asking whether you reached the right server.

## The CA in Your Cluster.

Kubernetes has at least one private CA, made when the cluster was installed. The API server accepts client certificates signed by it, and takes the user's name and groups from what's written inside.

So anyone with that key can write a certificate for a member of system masters, a group that has every permission and that access rules can't limit. Kubernetes doesn't check whether a client certificate has been revoked, so there's no taking it back short of replacing the CA. On a cluster you run, that key is a file on each control plane machine, slash etc slash kubernetes slash pki slash ca dot key with kubeadm. Treat the backups of those machines accordingly.

## Quick Recap.

Here are six ideas and, for each one, the in one line.

What a CA checks: That you control the name. Nothing about your honesty.

The risk of the list: Any trusted CA can sign for any name.

Why intermediates: The online key can be replaced without touching clients.

Name constraints: A private CA that can only sign for your names.

Public or private: Public when it can do the job.

Same error, two causes: Depth 0: missing intermediate. Depth 1: unknown root.
