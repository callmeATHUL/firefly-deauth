#!/usr/bin/env python3
import os
import sys
import time
from rich.console import Console
from rich.panel import Panel
from utils import run, check_root, get_primary_wireless_interface, console, restart_network_manager

def restore_managed_mode(interface, monitor_interface=None, log_func=None):
    if log_func is None:
        log_func = console.print
        
    from utils import cleanup_processes
    cleanup_processes(log_func=log_func)
    log_func("[yellow]Restoring normal WiFi...[/yellow]")
    
    # Identify active monitor interfaces
    interfaces = []
    retcode, out, _ = run(["iw", "dev"], suppress_errors=True, log_func=log_func)
    if retcode == 0:
        for line in out.splitlines():
            if "Interface" in line:
                interfaces.append(line.split()[1])
    
    # Stop explicitly provided monitor interface or anything ending in mon
    monitors_to_stop = [monitor_interface] if monitor_interface else []
    monitors_to_stop.extend([i for i in interfaces if i.endswith('mon')])
    
    for mon in set(monitors_to_stop):
        if mon:
             run(["airmon-ng", "stop", mon], suppress_errors=True, log_func=log_func)
             run(["iw", "dev", mon, "del"], suppress_errors=True, log_func=log_func) # Delete just in case
    
    # Try to set the base interface to managed
    run(["ip", "link", "set", interface, "down"], suppress_errors=True, log_func=log_func)
    retcode, _, _ = run(["iw", "dev", interface, "set", "type", "managed"], suppress_errors=True, log_func=log_func)
    if retcode != 0:
        # Maybe it needs to be added back to the phy
        run(["iw", "phy", "phy0", "interface", "add", interface, "type", "managed"], suppress_errors=True, log_func=log_func)
    
    run(["ip", "link", "set", interface, "up"], suppress_errors=True, log_func=log_func)
    
    # Restart any detected network manager (iwd or NM)
    from utils import restart_network_manager
    restart_network_manager(log_func=log_func)
    run(["systemctl", "start", "wpa_supplicant"], suppress_errors=True, log_func=log_func)
    
    time.sleep(5)
    log_func("[green]WiFi restored to normal managed mode[/green]")
    return True

def main():
    check_root()
    interface = get_primary_wireless_interface()
    # Try to find monitor interface if it exists
    mon_iface = None
    retcode, out, _ = run(["iw", "dev"], suppress_errors=True)
    if retcode == 0:
        for line in out.splitlines():
            if "Interface" in line and (line.split()[1].endswith('mon')):
                mon_iface = line.split()[1]
                break

    if restore_managed_mode(interface, mon_iface):
        console.print(Panel("[bold green]WiFi restored to normal managed mode[/bold green]"))
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
