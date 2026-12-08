# vuln_scanner

Installs [Trivy](https://trivy.dev/) and a systemd timer that, once a day, scans running Docker images, optional filesystem paths and Go targets, and counts pending apt updates.
Results are written as Prometheus metrics into the node_exporter textfile collector directory.
Alert rules live in `roles/prometheus/files/alert_rules/vulnerabilities.yml`.

Only vulnerabilities that already have a fix are counted (`vuln_scanner_ignore_unfixed`).
Per-vulnerability details go to the journal (`journalctl -u vuln-scanner`).

## Requirements

- The `node_exporter` role with `node_exporter_textfile_path` equal to `vuln_scanner_textfile_path`.
- `docker` on the host for Docker image scans (`jq` is installed by the role).
- A Go toolchain at `vuln_scanner_go_bin` when any govulncheck target is configured.

## Role Variables

| Variable | Default | Description |
|---|---|---|
| `vuln_scanner_state` | `"present"` | `"present"` installs the scanner, `"absent"` removes it |
| `vuln_scanner_trivy_download_base_url` | `"https://github.com/aquasecurity/trivy/releases/download"` | Base URL to download Trivy from |
| `vuln_scanner_trivy_version` | `"0.76.2"` | Trivy version to install |
| `vuln_scanner_trivy_archive_checksum` | `"sha256:bc0f..."` | SHA256 of the Trivy archive, from the release `trivy_<version>_checksums.txt` |
| `vuln_scanner_keep_last_versions_number` | `3` | Number of release directories to keep |
| `vuln_scanner_base_path` | `"/opt/vuln_scanner"` | Base installation directory |
| `vuln_scanner_releases_path` | `"{{ vuln_scanner_base_path }}/releases"` | Trivy release directories |
| `vuln_scanner_bin_path` | `"{{ vuln_scanner_base_path }}/bin"` | Scan script and govulncheck binaries |
| `vuln_scanner_cache_path` | `"{{ vuln_scanner_base_path }}/cache"` | Trivy and Go caches |
| `vuln_scanner_directories_permissions` | `"0755"` | Permissions for directories |
| `vuln_scanner_textfile_path` | `"/var/lib/node_exporter/textfile"` | Textfile collector directory, must match the node_exporter role |
| `vuln_scanner_textfile_group` | `"prom-exporter"` | Group owning the metrics file |
| `vuln_scanner_metrics_file` | `"{{ vuln_scanner_textfile_path }}/vuln_scanner.prom"` | Metrics output file |
| `vuln_scanner_service_name` | `"vuln-scanner"` | Systemd service and timer name |
| `vuln_scanner_schedule` | `"*-*-* 03:30:00"` | systemd `OnCalendar` expression |
| `vuln_scanner_randomized_delay` | `"15m"` | Random delay added to the schedule |
| `vuln_scanner_severities` | `"HIGH,CRITICAL"` | Severities counted by Trivy |
| `vuln_scanner_ignore_unfixed` | `true` | Ignore vulnerabilities without a fixed version |
| `vuln_scanner_skip_files` | `[]` | Files skipped by every Trivy scan (findings checked and not reachable) |
| `vuln_scanner_scan_docker_images` | `true` | Scan images of all running Docker containers |
| `vuln_scanner_fs_paths` | `[]` | Extra paths scanned with `trivy fs` |
| `vuln_scanner_govulncheck_module_paths` | `[]` | Go module directories checked with `govulncheck` (source mode) |
| `vuln_scanner_govulncheck_binary_paths` | `[]` | Built Go binaries checked with `govulncheck -mode=binary` |
| `vuln_scanner_govulncheck_version` | `"v1.10.0"` | govulncheck version to install |
| `vuln_scanner_go_bin` | `"/usr/local/go/bin/go"` | Go binary used to install govulncheck and load modules |
| `vuln_scanner_apt_update` | `true` | Refresh apt indexes before counting pending updates |

## Removal

Set `vuln_scanner_state: "absent"` and run the playbook again. The role stops and deletes the systemd units, the metrics file and `vuln_scanner_base_path`.
The `jq` package and the textfile collector directory are kept.

The alert rules belong to the `prometheus` role: add `vulnerabilities.yml` to `prometheus_alert_rules_absent` and run its playbook.

## Metrics

| Metric | Description |
|---|---|
| `vuln_scan_findings{type,target,severity}` | Trivy findings per target and severity |
| `vuln_scan_govulncheck_findings{kind,target}` | Reachable govulncheck findings with a fix |
| `vuln_scan_target_ok{type,target}` | 1 if the target was scanned successfully |
| `vuln_scan_apt_security_updates` | Pending upgrades from a security pocket |
| `vuln_scan_apt_kernel_updates` | Pending kernel image upgrades from a security pocket |
| `vuln_scan_apt_thirdparty_updates` | Pending upgrades from non-Ubuntu repositories |
| `vuln_scan_reboot_required` | 1 if the OS asks for a reboot |
| `vuln_scan_last_success_timestamp_seconds` | Unix time of the last finished scan |

## Example Playbook

```yaml
- name: Vulnerability scanner role
  hosts: vuln_scanner_hosts
  roles:
    - role: vuln_scanner
```

## License

MIT
