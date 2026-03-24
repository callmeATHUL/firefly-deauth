#!/usr/bin/env python3
import os
import sys
import subprocess
from rich.console import Console
from rich.panel import Panel
from utils import run, check_root, is_monitor_active, console, get_primary_wireless_interface

def get_monitor_interface():
    # Helper to find any active monitor interface
    retcode, out, _ = run(["iw", "dev"], suppress_errors=True)
    if retcode == 0:
        for line in out.splitlines():
            if "Interface" in line:
                iface = line.split()[1]
                if iface.endswith('mon') or is_monitor_active(iface):
                    return iface
    return None

def scan_networks(monitor_interface):
    if not is_monitor_active(monitor_interface):
        console.print(f"[red]Monitor mode is not active on [bold]{monitor_interface}[/bold]. Enable it first.[/red]")
        return
    
    console.print(f"[cyan]Starting live scan on [bold]{monitor_interface}[/bold]...[/cyan]")
    console.print("[yellow]Press Ctrl+C to stop scanning[/yellow]")
    try:
        # We run airodump-ng directly here
        subprocess.run(["airodump-ng", "--band", "abg", monitor_interface])
    except KeyboardInterrupt:
        console.print("\n[green]Scan stopped.[/green]")

def main():
    check_root()
    
    # Try to find an existing monitor interface
    mon_iface = get_monitor_interface()
    
    if not mon_iface:
        console.print("[red]No monitor interface detected. Please enable monitor mode first (Option 1).[/red]")
        sys.exit(1)
    
    scan_networks(mon_iface)

if __name__ == "__main__":
    main()
