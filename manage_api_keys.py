"""Manage server access locally. Never publish private keys."""
import argparse
from services.api_keys import ClientRegistry


def main():
    parser = argparse.ArgumentParser(description='IT_AI API keys')
    commands = parser.add_subparsers(dest='action', required=True)
    create = commands.add_parser('create')
    create.add_argument('label')
    commands.add_parser('list')
    revoke = commands.add_parser('revoke')
    revoke.add_argument('id', type=int)
    args = parser.parse_args()
    registry = ClientRegistry()

    if args.action == 'create':
        client_id, key = registry.create(args.label)
        print('ID:', client_id)
        print('Private key (shown once):', key)
    elif args.action == 'list':
        for client_id, label, active in registry.list_clients():
            print(client_id, label, 'active' if active else 'revoked')
    else:
        print('Revoked' if registry.revoke(args.id) else 'Not found or already revoked')


if __name__ == '__main__':
    main()
