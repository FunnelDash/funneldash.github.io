# FunnelDash Terraform provider registry

A static [provider registry](https://developer.hashicorp.com/terraform/internals/provider-registry-protocol) on GitHub Pages for providers we run from a fork until the change lands upstream.

| Provider | Address | Fork |
| --- | --- | --- |
| stytch | `funneldash.github.io/funneldash/stytch` | [FunnelDash/terraform-provider-stytch](https://github.com/FunnelDash/terraform-provider-stytch) |

## Publishing a version

1. Push a `v*` tag to the fork. Its release workflow builds the zips with GoReleaser and signs `SHA256SUMS` with the key in `keys/signing-key.asc`.
2. Run the **Publish provider release** workflow here with that tag. It writes the registry documents pointing at the release's assets.

Pages serves only the JSON documents; Terraform downloads the zips from the fork's GitHub release.
