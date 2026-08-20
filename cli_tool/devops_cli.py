import os
import sys
import argparse

from cli_tool import meraki


def create_project_structure(project_name):
    """Creates a new DevOps project folder with predefined structure."""
    base_path = os.path.join(os.getcwd(), project_name)
    folders = ["scripts", "tests", "cli_tool", "demo"]
    files = ["README.md", ".gitignore", "requirements.txt", "setup.py"]

    os.makedirs(base_path, exist_ok=True)
    for folder in folders:
        os.makedirs(os.path.join(base_path, folder), exist_ok=True)
    for file in files:
        open(os.path.join(base_path, file), "w").close()

    print(f"✅ Project '{project_name}' created successfully!")


def cmd_scaffold(args):
    create_project_structure(args.project_name)


def main():
    """Entry point for the CLI tool."""
    parser = argparse.ArgumentParser(description="DevOps Automation Suite CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scaffold = subparsers.add_parser("scaffold", help="Scaffold a new DevOps project")
    scaffold.add_argument("project_name", help="Name of the new project")
    scaffold.set_defaults(func=cmd_scaffold)

    meraki.register(subparsers)

    args = parser.parse_args()

    # The meraki subtree builds its own client, so route it through meraki.run.
    if args.command == "meraki":
        try:
            meraki.run(args)
        except meraki.MerakiError as exc:
            print(f"meraki: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
