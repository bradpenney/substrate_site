---
title: "Public-Key Cryptography: How Strangers Share Secrets"
---

Substrate. Computer Science, Web, APIs and Security. Public-Key Cryptography: How Strangers Share Secrets.

[pause 1]

An SSH public key gets pasted into GitHub without a second thought about it being, well, public. RS256 gets picked from a dropdown to sign JWTs. A TLS handshake flies by in curl dash V, unremarked. All of it works, teams ship on top of it daily, and underneath all of it sits one question most engineers have never had to answer:

How can two machines that have never met agree on a secret, while an attacker reads every packet they exchange?

That question was considered unsolvable for most of the history of cryptography. The answer, public-key (asymmetric) cryptography, is the theory this article covers, and it's less math-heavy than its reputation. You need three ideas and one worked example, and suddenly SSH keys, certificates, and token signing stop being ritual and start being obvious.

## Where You Might Have Seen This.

In platform work, public-key cryptography is the theory in heaviest daily use and the least often examined:

SSH keys: id ed25519 and id ed25519 dot pub are a private or public key pair; a server holding the public key can verify its owner without ever knowing a secret it could leak. The HTTPS padlock: every TLS (Transport Layer Security) handshake uses asymmetric cryptography to establish trust and keys before a byte of application data moves.

JWT signing: RS256 means an auth service signs JSON Web Tokens with a private key and every other service verifies them with the public one. Signed commits and packages: git tag dash S, Sigstore, apt and rpm repositories: a signature proves who published and that nothing changed since.

A kubeconfig: the client-certificate-data blob is a certificate for a key pair; it's how the cluster knows who is calling.

One theory runs under all five. This page starts with the problem it solves (sharing a key with a stranger), then covers the one-way functions it rests on, key exchange, signatures, the quantum threat and its replacements, and the production decisions the theory settles.

## The Problem: Symmetric Keys Don't Scale to Strangers.

Classical symmetric encryption uses one shared key for both directions: AES (the Advanced Encryption Standard) today, and everything from Caesar to Enigma historically. It's fast and battle-tested, and it has a bootstrap problem that no amount of engineering fixes:

Both sides need the key before they can talk securely, but distributing the key is itself a secret message. Encryption can't solve it; the first key has to travel unprotected or out-of-band. It doesn't scale. With n parties each needing a pairwise secret, the system manages O of n squared keys. A browser talking to a thousand sites can't pre-share a thousand keys, and couriers with briefcases don't fit in a TLS handshake.

For centuries this was accepted as the nature of the problem: secure communication required a prior secure channel. Then in 1976, Whitfield Diffie and Martin Hellman published New Directions in Cryptography and showed the assumption was simply false: two parties can create a shared secret entirely in public. RSA (Rivest, Shamir, Adleman) followed a year later. (Researchers at GCHQ, the UK's signals intelligence agency, had found equivalent results between 1970 and 1974; the work stayed classified until 1997.)

## The Idea: Functions That Only Go One Way.

Everything asymmetric rests on one-way functions: operations that are cheap to compute forward and impractical to reverse.

Multiplying two large primes is instant; factoring the product back into those primes is infeasible on classical computers at real key sizes (2048 bits is today's minimum for RSA). That asymmetry is RSA. Raising a base to a secret power in modular arithmetic is instant; recovering the secret exponent from the result, a discrete logarithm, is similarly infeasible. That asymmetry is Diffie-Hellman.

A key pair is a matched set built on such a function: the public key can be handed to anyone (adversaries included), because going backward from it to the private key is the intractable direction. That one property yields two capabilities:

Encrypt to a public key.

Why it matters: anyone can lock; only the private key holder can unlock.

Encrypt a message with someone's public key and only their private key decrypts it, with no shared secret needed beforehand. (Modern protocols rarely encrypt data this way directly; TLS 1.3 dropped RSA key transport in favor of the key exchange below.)

Sign with a private key.

Why it matters: only the key holder can produce a signature; anyone can check one.

A valid signature proves the holder of the private key produced this exact content, identity and integrity in one check.

And one more capability, the one that answers the opening question, deserves its own section.

## Key Exchange: Agreeing on a Secret in Public.

Diffie-Hellman key exchange lets two parties construct a shared secret while an eavesdropper watches everything. With toy numbers (real ones are thousands of bits), here's the entire protocol. Alice and Bob publicly agree on two numbers anyone may see: a modulus of 23 and a base of 5 (the p and g in the table).

In the figure: Diffie-Hellman with toy numbers. Alice and Bob openly agree p equals 23 and g equals 5. Alice picks the secret a equals 6 and sends A equals 5 to the 6 mod 23 equals 8; Bob picks the secret b equals 15 and sends B equals 5 to the 15 mod 23 equals 19. Alice computes 19 to the 6 mod 23 equals 2; Bob computes 8 to the 15 mod 23 equals 2: both hold the shared secret 2, because g to the b to the a equals g to the a to the b. Eve sees p, g, 8 and 19; to get a she must solve 5 to the a mod 23 equals 8, the discrete logarithm, easy at this size and hopeless at 2048 bits.

The page has a table here, comparing step, alice, bob, and eve sees.

Both arrive at 2, and that's guaranteed: raising the base to Alice's secret power and then Bob's lands in exactly the same place as doing it in the other order, so the two sides always compute the identical value. Eve holds the modulus, the base, and both public values (8 and 19), but combining them without a private exponent gets her nothing: she'd need to work a public value backward to its secret exponent, and that's the discrete logarithm, the one-way direction. At toy size she could brute-force it; at 2048 bits (or on the elliptic curves modern TLS actually uses, like X25519), she cannot.

The exchange is short enough to implement in a dozen lines (toy-sized: real implementations use vetted libraries, never hand-rolled math):

The page has versions of this for Python, JavaScript, Go, Rust, Java, and C plus plus. This is the one for Python.

Note one. The public parameters: Eve knows these.

Note two. The private exponents (Alice's eh, Bob's b) are never transmitted. Everything Eve needs is exactly what neither party sends.

Note three. pow base exp mod is Python's built-in modular exponentiation, the easy direction. Alice sends 8, Bob sends 19.

Note four. Both sides constructed the same secret; nothing secret ever crossed the wire.

One production refinement worth knowing by name: TLS runs this exchange with ephemeral keys, fresh secret exponents for every connection, discarded afterward. That's forward secrecy: even if a server's long-term private key is stolen next year, recorded traffic from today can't be decrypted, because the session secrets were never derivable from that key. TLS 1.3 makes ephemeral key exchange mandatory for every full handshake; older TLS versions also allowed RSA key transport, which had no forward secrecy.

That answers the question in this page's description: two machines agree on a secret while an attacker reads every packet by each keeping one number to itself. Key exchange alone doesn't prove who is on the other end, though; that takes signatures.

## Signatures: The Same Trick, Run Backward.

Encryption uses the public key to lock and the private key to unlock. A digital signature runs the asymmetry the other way: the private key produces something only it could produce, and the public key lets anyone verify it.

In practice the signer doesn't sign the whole document: it hashes the content to a fixed-size digest first, then signs the digest. Verification recomputes the hash and checks the signature against it. A valid signature therefore proves two things at once: the private key holder produced it (authenticity), and the content hasn't changed by a single bit since (integrity).

This is the primitive underneath the web's entire trust infrastructure: a TLS certificate is, at its core, a certificate authority's signature over the claim this hostname is bound to this public key. Verifying a certificate chain is verifying signatures, link by link, which is why the mechanics live in TLS Basics and the theory lives here.

## SSH: Signatures as Login.

SSH public-key authentication is the same signature primitive, used to log in instead of to certify a document. The server never asks for the private key, or anything derived from it that an eavesdropper could replay. Instead the client signs data that includes the session identifier, a value derived from this connection's key exchange (RFC 4252 §7), so the signature is useless on any other connection. The server checks it against the public keys in home slash.ssh slash authorized keys. If it verifies, the login succeeds, and the private key never left the client machine.

That's also why copying a key to a server (ssh-copy-id, or pasting one into GitHub) is safe over an untrusted network: only the public half travels, the one that was never a secret. See SSH Mastery in the Dev Tools section for the practical side of setting this up.

## The Quantum Caveat.

Everything above rests on factoring and discrete logarithms being hard, and that holds only for classical computers. In 1994 Peter Shor published an algorithm that solves both problems efficiently on a large enough quantum computer, which would break RSA, Diffie-Hellman, and elliptic-curve cryptography alike. No such machine exists yet, but recorded traffic can be stored today and decrypted later (harvest now, decrypt later), so key exchange is being replaced first.

The replacements rest on different hard problems, chiefly lattice problems, that have no known efficient quantum algorithm. In August 2024 NIST (the US National Institute of Standards and Technology) published FIPS 203, ML-KEM, a key-encapsulation mechanism for agreeing on keys, and FIPS 204, ML-DSA, a signature scheme. Deployment is hybrid: run a classical exchange (X25519) and ML-KEM together and derive the session key from both, so the connection stays secure unless both are broken. OpenSSH 10.0 made mlkem768x25519-sha256 its default key exchange, and major browsers and CDNs negotiate X25519MLKEM768 in TLS 1.3. Signatures move more slowly, because a signature forged in the future can't reach back into recorded traffic the way a broken key exchange can.

## Why This Matters for Production Code.

The theory settles four recurring production decisions:

The HS256 versus RS256 dropdown is an architecture decision. HS256 is symmetric: the same secret signs and verifies, so every service that verifies tokens can also mint them: one compromised service forges identity for the fleet. RS256 (or ES256 and Ed DSA, its elliptic-curve equivalents) is asymmetric: services hold only the public key and can verify but never mint. With many services, that difference decides the blast radius of every breach.

Hybrid systems are the norm. Asymmetric operations are orders of magnitude slower than AES, so TLS uses them only to authenticate and establish a shared secret, then hands the actual traffic to symmetric encryption. Bulk data is never encrypted with RSA. Public keys are public; private keys are the entire secret. Committing id ed25519 dot pub somewhere is harmless by design. The private key, the JWT signing key, the CA key: those are the crown jewels. An attacker holding one doesn't break the cryptography; they become the key's owner inside it. That asymmetry should drive where keys live, who can read them, and how fast they can be rotated.

Cert errors become legible. Self-signed, unknown issuer, and expired are all chain verification declining, at different checks: a signature that leads to no trusted root, a missing link in the chain, or a validity period that has ended.

## Key Takeaways.

The key-distribution problem: Symmetric crypto can't bootstrap between strangers; the first key has no safe channel.

One-way functions: Easy forward, intractable backward (factoring, discrete log); the foundation of everything here.

Key pair: Public key: share with adversaries freely. Private key: the entire secret.

Diffie-Hellman: Two parties build a shared secret in full public view; eavesdroppers are stuck on the one-way direction.

Forward secrecy: Ephemeral exchanges mean stolen long-term keys can't decrypt recorded traffic.

Signatures: Private key produces, public key verifies: authenticity plus integrity in one check.

Certificates: A CA's signature binding a name to a public key; nothing more, nothing less.

Hybrid systems: Asymmetric to authenticate and exchange keys; symmetric for the actual data.

Post-quantum: Shor's algorithm breaks RSA and (EC)DH; ML-KEM and ML-DSA replace them, deployed as hybrids.

A TLS handshake scrolling past in curl dash V holds all of it: a signature check proving the server's identity, an ephemeral key exchange building a shared secret in public, and a handoff to symmetric encryption for the real work. The math earned its reputation; the ideas never deserved theirs.
