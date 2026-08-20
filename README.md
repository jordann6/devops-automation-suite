# DevOps Automation Suite

A small, dependency-free Python CLI for everyday platform tasks. Two things live
here today:

1. **scaffold** — stamp out a new project skeleton (scripts, tests, cli_tool, demo).
2. **meraki** — query a Cisco Meraki dashboard read-only and export the device
   inventory as code (JSON or CSV).

Everything uses only the Python standard library, so there is nothing to
`pip install` beyond the package itself.

## Install

```bash
pip install -e .
# gives you the `devops-cli` command, or run `python3 -m cli_tool.devops_cli`
```

## Scaffold a project

```bash
devops-cli scaffold my-service
```

## Cisco Meraki (read-only)

This talks to the Meraki Dashboard REST API. The fastest no-cost way to use it
is the **Cisco DevNet always-on Meraki sandbox**: an always-on, read-only
organization with real devices and no hardware to stand up. Find the current
sandbox API key in the Cisco DevNet sandbox catalog (search "Meraki always-on"),
then:

```bash
export MERAKI_API_KEY=<devnet-always-on-sandbox-key>
# optional, defaults to https://api.meraki.com/api/v1
# export MERAKI_BASE_URL=https://api.meraki.com/api/v1
```

Commands:

```bash
devops-cli meraki orgs                       # list organizations (id + name)
devops-cli meraki networks                   # networks in the first visible org
devops-cli meraki networks --org-id 123456   # networks in a specific org
devops-cli meraki inventory                  # devices (serial, model, name, network)
devops-cli meraki export --format csv --out inventory.csv
devops-cli meraki export --format json --out inventory.json
```

`--org-id` is optional everywhere; without it the tool uses the first
organization the key can see, which is what you want against a single-org
sandbox.

### Why this exists

Network security vendors (Cisco, Fortinet, Palo Alto) show up constantly in
cloud and platform roles because most enterprises are hybrid. This module is the
Cisco slice: it treats a Meraki fabric as an API you automate against and version
control, the same way you would any cloud resource, and the inventory export is a
drift-detection starting point (diff two snapshots over time).

## Tests

```bash
python3 -m pytest tests/ -q      # or: python3 -m unittest discover tests
```

The Meraki tests monkeypatch `urllib`, so they run offline with no key.
