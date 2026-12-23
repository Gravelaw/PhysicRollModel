# Who wrote PhysicRoll, and how to check it

## Who wrote this and how to credit it

PhysicRoll was written by **Akshay Jain / Gravelaw**. The source is at
<https://github.com/Gravelaw/PhysicRollModel>.

The licence is Apache-2.0 ([`LICENSE`](../LICENSE)). You may use, change and pass on the software.
If you pass it on, changed or not, you must:

- include a copy of the `LICENSE`;
- keep the credit in the [`NOTICE`](../NOTICE), and the copyright and credit lines in the files;
- say in each file you changed that you changed it.

The `LICENSE` holds the exact terms. To cite PhysicRoll, for example in a report or a paper, use
[`CITATION.cff`](../CITATION.cff). On GitHub, the button "Cite this repository" shows it ready to
copy.

## How to check that a release is the author's

The key is added by the author with the first signed tag. The one tag made before that,
`v0.3.0rc1`, is not signed.

From then on, release tags are signed with the author's SSH signing key. The public key is in the
file `packaging/allowed_signers`, under the name `gravelaw`. To check a tag you need git 2.34 or
newer and `ssh-keygen` (it comes with OpenSSH and with Git for Windows). In a copy of the
repository:

```
git fetch --tags
git -c gpg.ssh.allowedSignersFile=packaging/allowed_signers verify-tag <tag>
```

A tag signed by the author gives a line that starts with `Good "git" signature for gravelaw`. If
it says `No principal matched` or `no signature found`, the tag is not signed with the author's
key.

Take `packaging/allowed_signers` from the author's own repository (the address above). In a copy,
someone could have put in another key.

## For the author: setting up the key (once)

Run the git commands in your clone of the repository. Choose a passphrase when `ssh-keygen` asks.
If PowerShell does not find `ssh-keygen`, use the program "Git Bash", which comes with Git for
Windows, and the Linux commands.

**The private key never goes into the repository, a chat, or any cloud session.** It is the file
without `.pub`. Keep a backup of it offline.

1. Make the key, outside the repository, and tell git to sign tags with it.

   Windows (PowerShell, with Git for Windows):

   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.ssh" | Out-Null
   ssh-keygen -t ed25519 -C "gravelaw physicroll signing" -f "$env:USERPROFILE\.ssh\physicroll_signing"
   git config gpg.format ssh
   git config user.signingkey "$env:USERPROFILE\.ssh\physicroll_signing.pub"
   git config tag.gpgSign true
   ```

   Linux or macOS:

   ```bash
   mkdir -p ~/.ssh
   ssh-keygen -t ed25519 -C "gravelaw physicroll signing" -f ~/.ssh/physicroll_signing
   git config gpg.format ssh
   git config user.signingkey ~/.ssh/physicroll_signing.pub
   git config tag.gpgSign true
   ```

   To sign every commit too, add `git config commit.gpgSign true`.

2. Add the public key (the text of the `.pub` file) on GitHub: Settings, "SSH and GPG keys", "New
   SSH key", Key type: **Signing Key**. GitHub then marks the signed tags as "Verified", if the
   email address set in git is one of your account's. Every tag shows that address to everyone;
   GitHub's "noreply" address (Settings, Emails) keeps your own private.

3. Write one line into `packaging/allowed_signers`, and commit it to `main`:

   ```
   gravelaw namespaces="git,physicroll-authorship" <public key>
   ```

   `<public key>` is the whole text of the `.pub` file. Save the file as plain ASCII or UTF-8 text
   without a byte-order mark (in Windows PowerShell, `>` writes another format).

4. Sign and push each release tag:

   ```
   git tag -s vX -m "PhysicRoll X"
   git push origin vX
   ```

If the key is lost, make a new one and add its line to `packaging/allowed_signers`. Leave the old
line in the file, so the old tags can still be checked. If someone else may have the private key,
say so in the repository and remove that key on GitHub: signatures made with it no longer prove
anything.

## Proving authorship on request

Anyone may ask the author to sign a message. The asker chooses the text, so that an old signature
cannot be used again. The author saves it as `message.txt` and signs it:

```
ssh-keygen -Y sign -f <private key> -n physicroll-authorship message.txt
```

This writes `message.txt.sig`. The author sends that file back. The asker checks it against their
own `message.txt`:

```
ssh-keygen -Y verify -f packaging/allowed_signers -I gravelaw -n physicroll-authorship -s message.txt.sig < message.txt
```

A good answer starts with `Good "physicroll-authorship" signature for gravelaw`. PowerShell does
not know `<`: there, put the command in `cmd /c '...'`.

**What this cannot do.** None of this stops copying. Someone who copies the code can delete the
notices and the origin mark (`ORIGIN_MARK` in `physicroll/app_name.py`, a public string that helps
to find copies). A signature shows who holds the key, not who wrote each line. What remains is the
signed history, the licence, and an independent archive with a date. The author can add the
archive as optional steps:

- [Software Heritage](https://archive.softwareheritage.org/save/) keeps a public copy of the
  repository and its history, with the date it was saved.
- [Zenodo](https://zenodo.org) keeps a copy of a release and gives it a DOI, a permanent and dated
  reference that others can cite.
