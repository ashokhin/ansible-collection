# ansible-collection

Lightweight Ansible Collection providing reusable roles for installation and configuration of following services:

- Docker engine
- Airline Manager bot (Docker containerized)
- Prometheus
- Alertmanager
- Node Exporter
- Grafana
- HAProxy
- Loki
- Alloy
- Vulnerability scanner (Trivy, govulncheck)
- Claude Code (apt package and a Remote Control systemd service)

## Contents

- Roles (in [roles/](roles/))
  - `docker`: install and manage Docker engine
  - `airline_manager`: install and manage Airline Manager bot
  - `prometheus`: install and manage Prometheus monitoring system
  - `alertmanager`: install and manage Alertmanager for Prometheus
  - `node_exporter`: install and manage Prometheus Node Exporter
  - `grafana`: install and manage Grafana dashboarding system
  - `haproxy`: install and manage HAProxy proxy server
  - `loki`: install and manage Grafana Loki log storage
  - `alloy`: install and manage Grafana Alloy telemetry collector (ships logs to Loki)
  - `claude_code`: install Claude Code from the official apt repository and run Remote Control as a systemd service
  - `app_deploy`: staged, approval gated deployment of applications (build unprivileged, install after a one-time code, roll back automatically)
  - `tradeai`: configure the trade-ai bot (config, vaulted secrets, sandboxed unit)
  - `vuln_scanner`: daily vulnerability scan exported as Prometheus metrics via node_exporter

## Requirements

- ansible-core 2.16+
- Python 3.9+ on the control node
- Supported OS: Ubuntu 20.04+, Debian 10+

## Usage

Add the inventory files. Example present in [001_inventory_example/](/001_inventory_example/) directory.

Add hosts to relevant groups in the inventory file [001_inventory_example/hosts](/001_inventory_example/hosts).

Run the playbook to apply the roles.

For example, for the Prometheus installation run:

```bash
ansible-playbook -i 001_inventory_example install_prometheus.yml
```

For example, for all stack components, run:

```bash
ansible-playbook -i 001_inventory_example install_all.yml
```

Each role has its own playbook (`install_<role>.yml`) and `install_all.yml` runs the whole stack.

## Maintenance

- `scripts/update_versions.py` checks upstream releases and updates version and SHA256 checksum in role defaults (dry run by default, `--apply` to write). Prometheus is skipped unless named, because the LTS line is tracked.
- `ansible-lint` runs in CI (`.github/workflows/lint.yml`) and locally with `ansible-lint`.
- The `ansible_managed` header for templated files is defined in the inventory `group_vars/all.yml`.

## Role defaults

Each role exposes sensible defaults; override via role vars or play vars.
Check for details in each role's README below:

- [roles/docker/README.md](roles/docker/README.md)
- [roles/airline_manager/README.md](roles/airline_manager/README.md)
- [roles/prometheus/README.md](roles/prometheus/README.md)
- [roles/alertmanager/README.md](roles/alertmanager/README.md)
- [roles/node_exporter/README.md](roles/node_exporter/README.md)
- [roles/grafana/README.md](roles/grafana/README.md)
- [roles/haproxy/README.md](roles/haproxy/README.md)
- [roles/loki/README.md](roles/loki/README.md)
- [roles/alloy/README.md](roles/alloy/README.md)
- [roles/vuln_scanner/README.md](roles/vuln_scanner/README.md)
- [roles/claude_code/README.md](roles/claude_code/README.md)
- [roles/app_deploy/README.md](roles/app_deploy/README.md)
- [roles/tradeai/README.md](roles/tradeai/README.md)

## Contributing

- Fork the repo, create a feature branch and submit a pull request.
- Keep changes small and focused. CI runs `ansible-lint` and a syntax check of every playbook, run both locally before opening a pull request.
- Follow existing code and role layout conventions.

## License

MIT License, see [LICENSE](LICENSE) file.

## Maintainer

GitHub: [@ashokhin](https://github.com/ashokhin)
