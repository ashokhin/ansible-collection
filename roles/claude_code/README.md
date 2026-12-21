# claude_code

Installs [Claude Code](https://code.claude.com/docs/en/setup) from Anthropic's official apt repository (Debian, Ubuntu) and, optionally, runs [Remote Control](https://code.claude.com/docs/en/remote-control) server mode (`claude remote-control`) as a systemd service, so sessions stay available from claude.ai and the Claude app without VS Code or a terminal.

The service runs as a dedicated system user without sudo. The user is a member of the `adm` and `systemd-journal` groups, so it can read logs, query metrics and list pending updates, but by default it cannot change the system. This dedicated user is the security boundary of the role.

## Requirements

- ansible-core >= 2.16
- Debian or Ubuntu with `systemd`
- A claude.ai plan with Remote Control (Pro, Max, Ultra, Team or Enterprise). API keys and `claude setup-token` / `CLAUDE_CODE_OAUTH_TOKEN` tokens do not work for Remote Control.

## Role Variables

| Variable | Default | Description |
|---|---|---|
| `claude_code_apt_base_url` | `"https://downloads.claude.ai"` | Base URL of the repository |
| `claude_code_apt_key_url` | `"{{ claude_code_apt_base_url }}/keys/claude-code.asc"` | Signing key URL |
| `claude_code_apt_key_fingerprint` | `"31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE"` | Expected key fingerprint, the role fails on mismatch |
| `claude_code_channel` | `"stable"` | `stable` (about a week behind) or `latest` |
| `claude_code_package_state` | `"present"` | `present` or `latest` (upgrade on every run) |
| `claude_code_package_version` | `""` | Pin an exact package version, for example `"2.1.326-1"` |
| `claude_code_service_enabled` | `true` | Configure the Remote Control systemd service |
| `claude_code_service_name` | `"claude-remote"` | Systemd service name |
| `claude_code_service_state` | `"started"` | Desired state of the service. Rerunning the role enforces it, so a running service is never stopped |
| `claude_code_manage_user` | `true` | `true`: create a dedicated system user, its home and the working directory. `false`: run as an existing user, the role only checks that `claude_code_workdir` exists and changes nothing about the user or home |
| `claude_code_user` | `"claude"` | Service user |
| `claude_code_group` | `"claude"` | Service group |
| `claude_code_extra_groups` | `[adm, systemd-journal]` | Extra groups of the service user (log access) |
| `claude_code_home` | `"/var/lib/claude"` | Home directory, holds the login and session data |
| `claude_code_workdir` | `"{{ claude_code_home }}/workspace"` | Working directory of the sessions, must not be the home directory |
| `claude_code_directories_permissions` | `"0750"` | Directory permissions |
| `claude_code_files_permissions` | `"0640"` | File permissions |
| `claude_code_umask` | `"0002"` | `UMask` of the unit. Keep it a quoted string: an unquoted `0022` is read by YAML as the number 18 and systemd rejects it. `0002` makes new files group writable, which shared repositories need |
| `claude_code_allowed_dirs` | `[]` | List of extra absolute paths the sandbox may write to (added to `ReadWritePaths` next to `claude_code_home`), for example `[/srv/git-share]`. Every path must exist, otherwise the unit fails to start |
| `claude_code_shared_group` | `""` | Group shared with human accounts. The role creates it and adds the service user. Needs `claude_code_manage_user: true` |
| `claude_code_shared_group_members` | `[]` | Existing accounts added to the shared group. The role fails if one does not exist, it never creates users |
| `claude_code_shared_dir` | `""` | Directory shared through the group: `root:<shared group>`, setgid and a default group ACL, so new files are group writable whatever the umask. Added to `ReadWritePaths` automatically |
| `claude_code_shared_dir_mode` | `"2770"` | Mode of the shared directory |
| `claude_code_git_safe_directories` | `[]` | Absolute paths trusted in the service user's global git config (`safe.directory`), so git does not refuse repositories owned by another account |
| `claude_code_git_safe_roots` | `[]` | Directories whose direct subdirectories with a git repository are trusted too, scanned on every run |
| `claude_code_session_name` | `"{{ ansible_facts.hostname }}"` | Session title in the claude.ai/code list |
| `claude_code_spawn` | `"same-dir"` | `same-dir`, `worktree` or `session` |
| `claude_code_capacity` | `4` | Maximum number of concurrent sessions |
| `claude_code_permission_mode` | `"default"` | Starting permission mode |
| `claude_code_log_filter_patterns` | status screen patterns | Regular expressions of repeating status lines dropped from the journal (`LogFilterPatterns`, systemd 253+). `[]` keeps everything |
| `claude_code_no_new_privileges` | `true` | `NoNewPrivileges` for the unit. Blocks sudo for sessions. Does not remove group privileges such as `docker` |
| `claude_code_sandbox` | `true` | Sandbox of the unit (`ProtectSystem=strict` with write access to the home directory and `claude_code_allowed_dirs` only, `PrivateDevices`, `ProtectKernel*` and so on). It restricts `sudo` commands too |
| `claude_code_sudo_restart_units` | `[]` | Units the dedicated user may restart through `sudo`, nothing else is allowed. The same units get exact `permissions.allow` rules in the user's `~/.claude/settings.json`, so restarts run without a prompt |
| `claude_code_user_settings` | `{}` | Content of the dedicated user's `~/.claude/settings.json`, for example `{theme: auto}`. The role owns the whole file, so list every key you need. Not allowed together with `claude_code_manage_user: false` |
| `claude_code_global_memory_src` | `""` | File on the control node installed as the user's `~/.claude/CLAUDE.md` |
| `claude_code_repositories` | `[]` | Repositories (`repo`, `name`) cloned into the working directory, never updated afterwards |
| `claude_code_extra_args` | `[]` | Extra flags for `claude remote-control` |
| `claude_code_settings` | `{}` | Settings written to a JSON file and passed with `--settings` |

## Dedicated user with limited administration (recommended)

Sessions read logs and metrics, work in their own clones and restart only the listed units:

```yaml
claude_code_no_new_privileges: false
claude_code_sudo_restart_units:
  - loki
  - alloy
claude_code_global_memory_src: "{{ inventory_dir }}/files/CLAUDE.md"
claude_code_repositories:
  - repo: "https://github.com/example/repository.git"
    name: "repository"
```

The allowed command is exactly `sudo /usr/bin/systemctl restart <unit>`, one unit per call. Do not add the user to the `docker` group and do not allow `ansible-playbook`, editors or pagers through `sudo`: each of them gives full root access. Check that secrets on the host are not world readable.

## Working in the same repositories as a human account

Keep the repositories in a directory that both you and the service user reach through a shared group, instead of opening your home directory:

```yaml
claude_code_shared_group: "gitshare"
claude_code_shared_group_members:
  - youruser
claude_code_shared_dir: "/srv/git-share"
claude_code_git_safe_roots:
  - "/srv/git-share/youruser"
```

- The role creates the group, adds the service user and the listed members, creates the directory and sets the default ACL. The directory is added to `ReadWritePaths`, so the sandbox lets the service write there.
- Group membership applies to a new process only: log in again yourself, and the role restarts the service, which gives it the group.
- Existing contents of the directory are not touched. Apply the group ACL to them once: `setfacl -R -m g::rwX /srv/git-share`. Make the repositories belong to your account and the shared group (`chown -R youruser:gitshare`), otherwise git on your side may report dubious ownership.
- git older than 2.46 has no wildcard for `safe.directory`, so the role lists each repository found in `claude_code_git_safe_roots`. A new clone is trusted on the next run, or add it by hand with `git config --global --add safe.directory <path>` as the service user.
- Anyone who writes to these repositories can also change `.git/hooks`, which later run under the account that uses git there. Share only repositories you accept that for.
- The role needs the collections `community.general` (8.1 or newer) and `ansible.posix`, both declared in `galaxy.yml`.

## Running as your own account

To give sessions access to your repositories, your `~/.claude` context (CLAUDE.md, memory, settings) and your files, run the service as an existing user. Example `group_vars/claude_code_hosts.yml`:

```yaml
claude_code_manage_user: false
claude_code_user: "youruser"
claude_code_group: "youruser"
claude_code_home: "/home/youruser"
claude_code_workdir: "/home/youruser/path/to/repository"
```

The session then has everything that account has: all its files and all its groups (check `id`; `docker`, for example, is root-equivalent) and the write access that `ReadWritePaths` gives to the home directory. By default `NoNewPrivileges` blocks `sudo` and the sandbox allows writes to the home directory only. The login and trust prompts of the account are reused, but `Enable Remote Control?` and the trust of a new working directory may need to be accepted once (the one-time setup below, as that user).

### Full system access

To let remote sessions administer the host (run playbooks, install packages, edit files in `/etc`) the same way a local session does:

```yaml
claude_code_no_new_privileges: false
claude_code_sandbox: false
```

Both are needed: with the sandbox on, `sudo` works but the system outside the home directory stays read-only. If the account has passwordless sudo, whoever controls the claude.ai account effectively has root on the host. Permission prompts still apply, but allow rules from the account's `~/.claude` settings are honoured, so review them first.

## One-time setup after the first run

The login and the two first-run prompts cannot be automated. Until they are done the service exits with an error and systemd retries every 30 seconds (set `claude_code_service_state: stopped` for the first run to keep it quiet):

```bash
# 1. Log in with a claude.ai account (full-scope login, not a token)
sudo -u claude -H claude auth login

# 2. Accept "Enable Remote Control? (y/n)" and "Trust <directory>?" once, in the workspace
cd /var/lib/claude/workspace
sudo -u claude -H claude remote-control      # answer y to both, then stop with Ctrl+C

# 3. Start the service (not needed if it is already retrying, it picks up the login by itself)
sudo systemctl restart claude-remote
journalctl -u claude-remote -f
```

## Behaviour to know

- Server mode exits after about 10 minutes without network. The unit uses `Restart=always`, so it comes back.
- Permission prompts stay open until you answer them from the connected client. Nothing is approved automatically.
- Server mode redraws its status screen about twice a second. Those lines (they contain terminal escape codes, journald shows them as `[NB blob data]`) are filtered out of the journal by default, see `claude_code_log_filter_patterns`. Plain lines such as errors are kept, connection state changes inside the status screen are not logged.
- By default the unit is sandboxed (`ProtectSystem=strict`, write access only to the home directory, `NoNewPrivileges`), see `claude_code_sandbox` and `claude_code_no_new_privileges`.
- The session transcript is stored on Anthropic servers while Remote Control is connected.
- Packages installed with apt do not auto-update. Use `claude_code_package_state: latest` or `apt upgrade claude-code`.

## Example Playbook

```yaml
- name: Claude Code role
  hosts: claude_code_hosts
  roles:
    - role: claude_code
```

## License

MIT
