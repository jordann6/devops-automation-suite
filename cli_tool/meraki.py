"""Cisco Meraki Dashboard API client.

Zero third-party dependencies: uses only the standard library so the tool stays
install-free, matching the rest of this suite. Point it at the Cisco DevNet
always-on read-only sandbox (no cost, no hardware) by exporting a key:

    export MERAKI_API_KEY=<devnet-always-on-sandbox-key>

The always-on sandbox key is published on the Cisco DevNet sandbox catalog
(search "Meraki always-on"). Nothing here writes to a network, so the read-only
sandbox key is enough for every command below.
"""

import csv
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.meraki.com/api/v1"


class MerakiError(Exception):
    """Raised when the Dashboard API returns a non-success response."""


class MerakiClient:
    """Thin read-only wrapper over the Meraki Dashboard REST API."""

    def __init__(self, api_key=None, base_url=None, timeout=15):
        self.api_key = api_key or os.environ.get("MERAKI_API_KEY")
        self.base_url = (
            base_url or os.environ.get("MERAKI_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.timeout = timeout
        if not self.api_key:
            raise MerakiError(
                "No API key. Set MERAKI_API_KEY (use the DevNet always-on Meraki sandbox key)."
            )

    def _get(self, path):
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(
            url,
            headers={
                "X-Cisco-Meraki-API-Key": self.api_key,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise MerakiError(f"{exc.code} {exc.reason} for {path}") from exc
        except urllib.error.URLError as exc:
            raise MerakiError(f"network error for {path}: {exc.reason}") from exc

    def organizations(self):
        """List organizations the key can see."""
        return self._get("/organizations")

    def networks(self, org_id):
        """List networks in an organization."""
        return self._get(f"/organizations/{org_id}/networks")

    def devices(self, org_id):
        """List every device claimed into an organization (the inventory)."""
        return self._get(f"/organizations/{org_id}/devices")

    def device_statuses(self, org_id):
        """Online/offline/alerting status per device."""
        return self._get(f"/organizations/{org_id}/devices/statuses")


def _first_org_id(client):
    orgs = client.organizations()
    if not orgs:
        raise MerakiError("key can see no organizations")
    return orgs[0]["id"]


def cmd_orgs(client, _args):
    for org in client.organizations():
        print(f"{org['id']}\t{org.get('name', '')}")


def cmd_networks(client, args):
    org_id = args.org_id or _first_org_id(client)
    for net in client.networks(org_id):
        product_types = ",".join(net.get("productTypes", []))
        print(f"{net['id']}\t{net.get('name', '')}\t[{product_types}]")


def cmd_inventory(client, args):
    org_id = args.org_id or _first_org_id(client)
    devices = client.devices(org_id)
    for dev in devices:
        print(
            f"{dev.get('serial', '')}\t{dev.get('model', '')}\t"
            f"{dev.get('name', '') or '(unnamed)'}\t{dev.get('networkId', '')}"
        )
    print(f"\n{len(devices)} device(s) in org {org_id}", file=sys.stderr)


def cmd_export(client, args):
    """Dump the full device inventory to JSON or CSV, an as-code snapshot."""
    org_id = args.org_id or _first_org_id(client)
    devices = client.devices(org_id)
    fields = ["serial", "model", "name", "mac", "networkId", "lanIp", "firmware"]

    if args.format == "json":
        out = json.dumps(devices, indent=2)
        _write(out, args.out)
    else:
        rows = [{f: d.get(f, "") for f in fields} for d in devices]
        _write_csv(rows, fields, args.out)
    print(f"exported {len(devices)} device(s) from org {org_id}", file=sys.stderr)


def _write(text, out_path):
    if out_path:
        with open(out_path, "w") as fh:
            fh.write(text)
    else:
        print(text)


def _write_csv(rows, fields, out_path):
    fh = open(out_path, "w", newline="") if out_path else sys.stdout
    try:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    finally:
        if out_path:
            fh.close()


def register(subparsers):
    """Attach the `meraki` subcommand tree to an argparse subparsers object."""
    meraki = subparsers.add_parser(
        "meraki", help="Query a Cisco Meraki dashboard (read-only)"
    )
    meraki_sub = meraki.add_subparsers(dest="meraki_cmd", required=True)

    p_orgs = meraki_sub.add_parser("orgs", help="List organizations")
    p_orgs.set_defaults(func=cmd_orgs)

    p_net = meraki_sub.add_parser("networks", help="List networks in an org")
    p_net.add_argument(
        "--org-id", help="Organization ID (defaults to the first visible org)"
    )
    p_net.set_defaults(func=cmd_networks)

    p_inv = meraki_sub.add_parser(
        "inventory", help="List devices (inventory) in an org"
    )
    p_inv.add_argument(
        "--org-id", help="Organization ID (defaults to the first visible org)"
    )
    p_inv.set_defaults(func=cmd_inventory)

    p_exp = meraki_sub.add_parser(
        "export", help="Export device inventory to JSON or CSV"
    )
    p_exp.add_argument(
        "--org-id", help="Organization ID (defaults to the first visible org)"
    )
    p_exp.add_argument("--format", choices=["json", "csv"], default="json")
    p_exp.add_argument("--out", help="Output file (defaults to stdout)")
    p_exp.set_defaults(func=cmd_export)


def run(args):
    """Build a client from the environment and dispatch the chosen command."""
    client = MerakiClient()
    args.func(client, args)
