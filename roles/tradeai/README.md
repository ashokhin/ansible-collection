# tradeai

Configures the `trade-ai` bot: its account and directories, `config.yaml`, the secret files and a sandboxed
systemd unit. It does **not** build or upgrade the binary: use the `app_deploy` role (or copy it yourself).

## Variables

See `defaults/main.yml`. Required: `tradeai_assets`, and in live mode the Coinbase pair.

## Secrets

Encrypt the values with ansible-vault and put the output into the inventory. None of the commands below
writes the plain value to a file or to the shell history:

```bash
ansible-vault encrypt_string --stdin-name tradeai_anthropic_api_key      # type or paste, then Ctrl-D twice
jq -r .name cdp_api_key.json | tr -d '\n' | ansible-vault encrypt_string --stdin-name tradeai_coinbase_key_name
jq -r .privateKey cdp_api_key.json | ansible-vault encrypt_string --stdin-name tradeai_coinbase_private_key
```

On the host the files are `root:<tradeai_group>`, mode 0640: the bot can read them and cannot change them.

## Taking over an existing installation

- Set `tradeai_user`, `tradeai_group`, `tradeai_manage_user: false` and keep `tradeai_data_dir` where the state
  files already are. No state file is moved or changed.
- Set `tradeai_binary_seed` to the current binary. It is copied to `tradeai_bin_path` once.
- From then on the service runs `tradeai_bin_path`.
- Run this role before `app_deploy` and before `claude_code` if the latter lists the binary directory in
  `claude_code_allowed_dirs`: a missing directory there stops that service from starting.
- The first run rewrites the unit and the config, so it restarts the bot. Run `--check --diff` first. Backups of
  the previous config and unit are kept next to them.
