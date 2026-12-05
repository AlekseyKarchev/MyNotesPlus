# HTTPS at home

The app opens at **https://localhost:5443** (and `https://<address of this computer>:5443` from the phone on the same Wi-Fi).
At the first start it makes a certificate for itself (`data/tls/cert.pem`, `key.pem`; not in git, valid 397 days). It is made again when the
address of the computer on the Wi-Fi changes. The login cookie is only sent over https.

A certificate that you made yourself is not known to the browser, so it shows "Your connection is not private". The traffic is still encrypted;
the warning only means "I cannot check who this is". Two ways:

## 1. Click through (every time or once per browser)
Chrome: Advanced -> Proceed to localhost (unsafe). Safari: Show details -> visit this website.

## 2. Trust the certificate on this Mac (once, no warning afterwards)
In the Terminal (it asks for your Mac password; it is the normal system dialog):

    security add-trusted-cert -r trustRoot -k ~/Library/Keychains/login.keychain-db ~/cxDev/mine/MyNotesPlus/MyNotesPlus/data/tls/cert.pem

Restart Chrome. When the certificate is made again (the address changed) run the command again.
To remove the trust: Keychain Access -> login -> Certificates -> MyNotesPlus -> Delete.

## Phone
The phone shows the same warning for `https://192.168.x.x:5443`. Tap through it, or install the certificate on the phone:
AirDrop `cert.pem` to the iPhone, open it, Settings -> Profile downloaded -> Install, then Settings -> General -> About -> Certificate Trust Settings -> switch it on.
(Android: Settings -> Security -> Install a certificate -> CA certificate.) Adding the app to the home screen works best with a trusted certificate.

## Settings
| Variable | Meaning |
|---|---|
| `PORT` | default 5443 |
| `MYNOTES_LOCAL_TLS` | `1` (default) = https with the self-signed certificate; `0` = plain http (tests, or when a proxy such as Tailscale Serve or a host does the https) |
| `MYNOTES_HTTPS` | `1` when a proxy in front already does https (alwaysdata): only sets the secure cookie |

On the hosted site (alwaysdata) the host does the https with a real certificate: `wsgi.py` is used there and this page does not apply.
Needs the program `openssl` (every Mac has it). Test: `backend/tests/test_notes_features.py` (TlsCertificateTests).
