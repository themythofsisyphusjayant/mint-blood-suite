# Security Note: Password Manager Intentionally Omitted

Just like the video (**"I Rewrote My Entire Setup in BLOOD"** by `@yournishaant`), this suite intentionally **does not** include a custom password manager written in Blood.

Blood (`v0.0.28`) explicitly warns in its official README and skill documentation:

> *Blood is early pre-alpha and will change a lot, with no backward compatibility before 1.0. The ownership checker has known gaps. The cryptography and TLS are unaudited. Do not use them in production.*

## Recommended Password Managers for Linux Mint Xfce

- **KeePassXC** (offline local vault, audited, works seamlessly with Xfce + browser extensions):
  ```bash
  sudo apt install keepassxc
  ```
- **Bitwarden** (open-source, audited, cross-device sync): https://bitwarden.com/download/

`blood_search` also skips known password manager names (`keepass`, `bitwarden`, `1password`, `gnome-keyring`) when recording clipboard history.
