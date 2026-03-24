#!/usr/bin/env python3
import os
import sys
import time
import re
from rich.console import Console
from rich.panel import Panel
from utils import run, check_root, get_primary_wireless_interface, is_monitor_active, console, stop_network_manager, restart_network_manager

def enable_monitor_mode(interface, log_func=None):
    if log_func is None:
        log_func = console.print
    
    monitor_interface = interface + "mon"
    log_func(f"[cyan]Attempting to enable monitor mode for [bold]{interface}[/bold]...[/cyan]")

    # Stop interfering processes
    stopped_service = stop_network_manager(log_func=log_func)
    run(["systemctl", "stop", "wpa_supplicant"], suppress_errors=True, log_func=log_func)
    run(["airmon-ng", "check", "kill"], suppress_errors=True, log_func=log_func)

    # Check if monitor mode is already active
    if is_monitor_active(monitor_interface):
        log_func(f"[green]Monitor mode is already active on: [bold]{monitor_interface}[/bold][/green]")
        return monitor_interface
    if is_monitor_active(interface):
        log_func(f"[green]Interface [bold]{interface}[/bold] is already in monitor mode.[/green]")
        return interface

    # Method 1: Using 'iw' directly (set type)
    log_func(f"[cyan]Method 1: Trying to set monitor type for {interface} using 'iw'...[/cyan]")
    run(["ip", "link", "set", interface, "down"], suppress_errors=True, log_func=log_func)
    retcode, _, _ = run(["iw", "dev", interface, "set", "type", "monitor"], suppress_errors=True, log_func=log_func)
    if retcode == 0:
        if run(["ip", "link", "set", interface, "up"], log_func=log_func)[0] == 0:
            time.sleep(2)
            if is_monitor_active(interface):
                log_func(f"[green]Monitor mode enabled successfully on [bold]{interface}[/bold] using 'iw'.[/green]")
                return interface

    # Method 1.5: Using 'iw' (add interface)
    log_func(f"[cyan]Method 1.5: Trying to add monitor interface using 'iw'...[/cyan]")
    run(["iw", "dev", interface, "del"], suppress_errors=True, log_func=log_func) # Delete base one if needed
    retcode, _, stderr = run(["iw", "phy", "phy0", "interface", "add", monitor_interface, "type", "monitor"], log_func=log_func)
    if retcode == 0:
        run(["ip", "link", "set", monitor_interface, "up"], suppress_errors=True, log_func=log_func)
        time.sleep(2)
        if is_monitor_active(monitor_interface):
            log_func(f"[green]Monitor mode enabled successfully on [bold]{monitor_interface}[/bold] using 'iw add'.[/green]")
            return monitor_interface

    # Method 2: Using 'airmon-ng'
    log_func(f"[cyan]Method 2: Trying to start monitor mode for {interface} using 'airmon-ng'...[/cyan]")
    # Increased timeout significantly
    retcode, stdout, stderr = run(["airmon-ng", "start", interface], timeout=60, log_func=log_func)
    if retcode == 0:
        match = re.search(r"monitor mode enabled on (\S+)", stdout)
        new_mon = match.group(1) if match else monitor_interface
        time.sleep(5)
        if is_monitor_active(new_mon):
            log_func(f"[green]Monitor mode enabled successfully now! ([bold]{new_mon}[/bold])[/green]")
            return new_mon

    log_func("[red]All methods to enable monitor mode failed.[/red]")
    if stopped_service:
        log_func(f"[yellow]Restarting {stopped_service}...[/yellow]")
        restart_network_manager(log_func=log_func)
    return None

def main():
    check_root()
    interface = get_primary_wireless_interface()
    mon_iface = enable_monitor_mode(interface)
    if mon_iface:
        console.print(Panel(f"[bold green]Monitor mode is active on: {mon_iface}[/bold green]"))
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
