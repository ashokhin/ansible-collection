# app_deploy

Installs `app-deploy` (a separate Go program, see its repository), a small root-owned program that deploys
applications in two steps: `stage` builds and tests a commit as an unprivileged user, `approve` installs it
only after a one-time code from the operator's authenticator app, restarts the service, checks that it is
healthy and rolls back automatically if it is not.

It exists so that an account which is not fully trusted (for example the dedicated account of an AI
assistant, see the `claude_code` role) can start deployments without being able to put code into a service
on its own. Read the app-deploy README for the model and for what it does not protect against.

One role serves any number of applications: every application is one entry in `app_deploy_apps`.

## Requirements

- ansible-core >= 2.16, collections `ansible.posix` and `community.general` (declared in `galaxy.yml`)
- Debian or Ubuntu with `systemd`
- The `app-deploy` binary on the control node: `make build` in the app-deploy repository writes
  `build/app-deploy` (static, no dependencies)
- Each application runs as a long-lived systemd unit and is a file or a directory that a build produces

## Role Variables

| Variable | Default | Description |
|---|---|---|
| `app_deploy_binary_src` | `""` | **Required.** Path of the binary on the control node |
| `app_deploy_binary_sha256` | `""` | Optional checksum of that file, the role fails when it differs |
| `app_deploy_bin_path` | `"/usr/local/sbin/app-deploy"` | Where the binary is installed (root, 0755) |
| `app_deploy_config_dir` | `"/etc/app-deploy"` | Configuration and the approval secret |
| `app_deploy_state_dir` | `"/var/lib/app-deploy"` | Releases, candidates, locks, audit log |
| `app_deploy_build_user` | `"app-deploy-build"` | Unprivileged account that runs git, the build and the tests |
| `app_deploy_sudo_users` | `[]` | Accounts allowed to run `stage`, `approve`, `rollback` and `status` through sudo, each call named exactly, no wildcard. Empty removes the sudoers file |
| `app_deploy_totp_window` | `1` | Accepted 30 second steps on either side of now |
| `app_deploy_totp_max_failures` | `5` | Wrong codes that lock approvals |
| `app_deploy_totp_lockout_sec` | `900` | Length of that lockout and of the window the failures are counted in |
| `app_deploy_apps` | `[]` | The applications, see below |

### Applications

Every entry takes the keys of `apps.d/<name>.json` as documented in the app-deploy README, written in YAML:
`name`, `unit`, `source`, `build`, `artifact`, `install_path` are required, and `branch`, `test`, `build_path`,
`build_env`, `health`, `keep_releases`, `pending_ttl_sec`, `build_timeout_sec`, `test_timeout_sec` and
`max_artifact_mb` are optional. One key belongs to the role:

| Key | Default | Description |
|---|---|---|
| `protect_install_dir` | `true` | Create the directory that holds `install_path` as root-owned (0755), or make it so. Only that directory is changed, not its contents and not its parents. app-deploy also needs **every directory above it** to be owned by root (it refuses to deploy otherwise: whoever owns one of them can swap the whole subtree), so choose a location like `/usr/local/lib/<app>/`, not one inside a directory owned by the service's user. `check-config` reports it |

```yaml
app_deploy_binary_src: "{{ playbook_dir }}/../app-deploy/build/app-deploy"
app_deploy_sudo_users:
  - claude
app_deploy_apps:
  - name: trade-ai
    unit: tradeai
    source: /srv/git-share/youruser/trade-ai
    branch: main
    build: [make, build-linux]
    test: [go, test, ./...]
    artifact: build/tradeai-linux-amd64
    install_path: /usr/local/lib/tradeai/tradeai
    health:
      url: http://127.0.0.1:8765/metrics
      wait_sec: 60
      min_uptime_sec: 20
```

## What the role does

1. Checks the variables and the binary (and its checksum when one is given).
2. Installs `git`, `tar` and `acl`, creates the build user (no shell, no groups) and the directories.
3. Installs the binary and writes `config.json` and one `apps.d/<name>.json` per application. Configuration of
   an application that is no longer listed is removed.
4. Makes the directory of each install path root-owned (unless `protect_install_dir: false`).
5. Gives the build user read access to each source repository through an ACL (and `x` on the directories above
   it that are not world searchable). The build user is **not** added to a group: a group that can write to
   the repositories would let a build plant a hook that later runs as the person who uses git there.
6. Writes the sudoers file for `app_deploy_sudo_users`.
7. Runs `app-deploy check-config`. A configuration it cannot read fails the role, anything else it finds is
   shown as a warning, because some of it is only fixed later (the unit may be installed by another role).

The role never creates the approval secret: it would have to pass through Ansible. Create it on the host, once:

```bash
sudo app-deploy totp-init     # prints the key once, add it to an authenticator app
```

## Using it from an assistant (claude_code role)

A service that runs with `ProtectSystem=strict` hands that sandbox to everything it starts, `sudo` included.
For `app-deploy` to work from inside it, the sandbox must be able to write to the state directory and to the
install directory, because it switches the symlink there. The role exposes the list as
`app_deploy_writable_paths`. Because roles are not guaranteed to run in an order that defines it first, write it
out in the inventory of the hosts that run both roles:

```yaml
claude_code_no_new_privileges: false           # sudo must work
claude_code_allowed_dirs:
  - /var/lib/app-deploy
  - /usr/local/lib/tradeai
```

A deployment then looks like this, for example from a phone through the assistant's session:

```bash
echo <commit> | sudo app-deploy stage trade-ai     # shows the artifact hash and the changes
echo <code>   | sudo app-deploy approve trade-ai   # code from the authenticator app
sudo app-deploy rollback trade-ai                  # if needed, needs no code
```

Keep `approve` out of the assistant's allow rules, so that every approval still asks the person as well.

## First run

1. `make build` in the app-deploy repository, set `app_deploy_binary_src`.
2. Run the role (`--check --diff` first).
3. On the host: `sudo app-deploy totp-init`, then `sudo app-deploy check-config`.
4. Stage and approve once by hand to see the output. The first deployment keeps the file that is installed
   today as a release of its own, so there is something to roll back to.

## License

MIT
