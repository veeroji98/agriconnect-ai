# The deployed architecture

![The deployed architecture](diagrams/current.png)

## Read the paths independently

One Mumbai EC2 instance is the main failure domain. DNS sends the public hosts to the same address. Caddy terminates TLS and restricts paths. Containers and host services share capacity. The topology below groups dependencies by responsibility. It does not imply a broker hop on every HTTP request.

The member Java process terminates its own sessions. The invitation portal has different users and data. A public member with a farmer preference cannot acquire an invitation identity or operator privilege by selecting a view. A healthy demo cannot certify an individual user's order history.

## Why keep both?

The demonstration needs repeatable synthetic examples, while members require continuity and private records. Sharing a visual language avoids relearning the interface. Sharing identity records or carts would break isolation. Keeping two implementations costs extra test cases and creates drift risk. Share presentation components first, then version business contracts before moving data.

---

[Contents](README.md) · [Next chapter](07-component-and-ownership-map.md)
