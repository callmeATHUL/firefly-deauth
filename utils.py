#!/usr/bin/env python3
import os
import sys
import subprocess
import time
from rich.console import Console
from rich.panel import Panel

console = Console()

VERSION = "1.0.0"
CAPTURE_DIR = os.path.expanduser("~/firefly-captures")
os.makedirs(CAPTURE_DIR, exist_ok=True)

NETWORK_SERVICES = ["NetworkManager", "iwd"]

def run(cmd, timeout=30, suppress_errors=False, log_func=None):
    """
    Runs a command and logs its output.
    If log_func is provided, it will be used for logging instead of console.print.
    """
    if log_func is None:
        log_func = console.print

    try:
        # Some wireless commands can be slow
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.returncode != 0 and not suppress_errors:
            log_func(f"[red]Command failed: {' '.join(cmd)}[/red]")
            if result.stdout:
                log_func(f"[red]Stdout: {result.stdout.strip()}[/red]")
            if result.stderr:
                # Filter out some common non-error messages that might be in stderr
                stderr_clean = result.stderr.strip()
                if stderr_clean:
                    log_func(f"[red]Stderr: {stderr_clean}[/red]")
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        if not suppress_errors:
            log_func(f"[red]Command timed out after {timeout}s: {' '.join(cmd)}[/red]")
        return 1, "", "Timed out"
    except Exception as e:
        if not suppress_errors:
            log_func(f"[red]Error running {' '.join(cmd)}: {e}[/red]")
        return 1, "", str(e)

def get_active_network_manager():
    for service in NETWORK_SERVICES:
        retcode, stdout, _ = run(["systemctl", "is-active", service], suppress_errors=True)
        if retcode == 0 and stdout == "active":
            return service
    return None

def stop_network_manager(log_func=None):
    if log_func is None:
        log_func = console.print
    service = get_active_network_manager()
    if service:
        log_func(f"[cyan]Stopping network service: {service}...[/cyan]")
        run(["systemctl", "stop", service], suppress_errors=True, log_func=log_func)
        return service
    return None

def restart_network_manager(log_func=None):
    if log_func is None:
        log_func = console.print
    # Restart any service that is enabled or was recently active
    for service in NETWORK_SERVICES:
        retcode, _, _ = run(["systemctl", "list-unit-files", f"{service}.service"], suppress_errors=True, log_func=log_func)
        if retcode == 0:
            log_func(f"[cyan]Restarting network service: {service}...[/cyan]")
            run(["systemctl", "restart", service], suppress_errors=True, log_func=log_func)
            return service
    return None

def check_root(log_func=None):
    if log_func is None:
        log_func = console.print
    if os.geteuid() != 0:
        log_func(Panel("[bold red]ERROR: Must run as root (sudo) to use this tool.[/bold red]"))
        return False
    return True

def get_primary_wireless_interface(log_func=None):
    if log_func is None:
        log_func = console.print
    retcode, stdout, _ = run(["iw", "dev"], suppress_errors=True, log_func=log_func)
    if retcode != 0:
        log_func(Panel("[bold red]Could not list wireless devices. Is 'iw' installed?[/bold red]"))
        sys.exit(1)

    interfaces = []
    for line in stdout.splitlines():
        if "Interface" in line:
            iface = line.split()[1]
            interfaces.append(iface)

    if not interfaces:
        log_func(Panel("[bold red]No wireless interfaces found.[/bold red]"))
        sys.exit(1)
    
    # Filter out monitor interfaces for base selection
    managed_ifaces = [i for i in interfaces if not i.endswith('mon')]
    if not managed_ifaces: managed_ifaces = interfaces
    
    if len(managed_ifaces) == 1:
        return managed_ifaces[0]
    else:
        log_func("\n[yellow]Multiple wireless interfaces found. Defaulting to the first one.[/yellow]")
        for i, iface in enumerate(managed_ifaces):
            log_func(f"{i+1}. [bold]{iface}[/bold]")
        return managed_ifaces[0]

def is_monitor_active(iface, log_func=None):
    if not iface: return False
    # Pass log_func to run if available
    retcode, out, _ = run(["iw", "dev", iface, "info"], suppress_errors=True, log_func=log_func)
    return retcode == 0 and "type monitor" in out

def verify_handshake(cap_file, bssid, log_func=None):
    """
    Uses aircrack-ng to verify if a handshake exists in the cap file.
    """
    if log_func is None:
        log_func = console.print
    if not os.path.exists(cap_file):
        return False
    # aircrack-ng -w wordlist capfile returns early if handshake is found or not
    # We use a dummy wordlist or just check stdout for "1 handshake"
    retcode, stdout, _ = run(["aircrack-ng", "-b", bssid, cap_file], timeout=10, suppress_errors=True, log_func=log_func)
    if "1 handshake" in stdout or "found 1 handshake" in stdout.lower():
        return True
    return False
