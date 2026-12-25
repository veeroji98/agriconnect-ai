# Identity and trust boundaries

![Identity and trust boundaries](diagrams/identity.png)

## The browser and the backend

A member starts sign-in with begin. The server stores state, nonce and a verifier for up to 300 seconds, sets a flow cookie and returns an authorization URL. S256 binds the authorization code to the verifier. The callback requires a matching flow, issuer and state and removes that flow before redeeming the code. A transient redemption failure requires a new login.

Nimbus uses RS256 signing keys and checks the issuer, audience and required claims. The callback checks nonce and authorized party. The subject must match exactly one account. The application rotates the browser session and removes older sessions for that username. The 900-second cookie is host-scoped, HttpOnly, Secure and SameSite=Lax. The server keeps the refresh token.

## Operational consequence

A valid token alone does not confer ownership. Authorize against the current subject, order participants and operator assignment. Local logout can succeed even if upstream logout fails. Test the next sign-in for unexpected SSO reuse. Protect the provisioning secret separately from backup decryption keys.

---

[Contents](README.md) · [Next chapter](09-member-api-field-guide.md)
