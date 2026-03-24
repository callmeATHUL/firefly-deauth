#!/usr/bin/env python3
import os
import sys
import glob
import time
import subprocess
import json
# from rich.console import Console # No longer directly using rich.console here for prints
from rich.panel import Panel
# from rich.table import Table # Table generation will be in Textual app
from utils import run, check_root, is_monitor_active, console # Still import console for fallback log_func

def get_monitor_interface(log_func=None):
    if log_func is None:
        log_func = console.print
    retcode, out, _ = run(["iw", "dev"], suppress_errors=True, log_func=log_func)
    if retcode == 0:
        for line in out.splitlines():
            if "Interface" in line:
                iface = line.split()[1]
                # is_monitor_active also needs log_func if it calls run
                if iface.endswith('mon') or is_monitor_active(iface, log_func=log_func):
                    return iface
    return None

def scan_for_targets(monitor_interface, duration=30, log_func=None, update_status_func=None):
    if log_func is None:
        log_func = console.print
    if update_status_func is None:
        update_status_func = log_func # Fallback to logging if no specific status update func

    if not is_monitor_active(monitor_interface, log_func=log_func):
        log_func(f"[red]Monitor mode is not active on {monitor_interface}. Enable it first.[/red]")
        return []

    log_func(f"[cyan]Scanning for targets on {monitor_interface} for {duration}s...[/cyan]")
    temp_prefix = os.path.join("/tmp", f"firefly_scan_{int(time.time())}")
    temp_csv_file = f"{temp_prefix}-01.csv"
    
    # Clean up old files
    for f in glob.glob(f"{temp_prefix}*"):
        os.remove(f)

    # Launch airodump-ng
    # Redirect stdout/stderr to files to prevent blocking
    stdout_file = open(f"{temp_prefix}.stdout", "w")
    stderr_file = open(f"{temp_prefix}.stderr", "w")

    scan_proc = subprocess.Popen([
        "airodump-ng", "--band", "abg", "--write", temp_prefix, 
        "--output-format", "csv", monitor_interface
    ], stdout=stdout_file, stderr=stderr_file)

    try:
        for i in range(duration, 0, -1):
            update_status_func(f"[bold green]Scanning Access Points ({i}s remaining)...[/bold green]")
            time.sleep(1)
    except KeyboardInterrupt:
        log_func("\n[yellow]Scan interrupted.[/yellow]")
    finally:
        scan_proc.terminate()
        scan_proc.wait()
        stdout_file.close()
        stderr_file.close()


    targets = []
    if os.path.exists(temp_csv_file):
        with open(temp_csv_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            sections = content.split('\n\n')
            if len(sections) > 0:
                ap_data = sections[0].strip().split('\n')
                if len(ap_data) > 1:
                    for line in ap_data[1:]:
                        parts = line.split(',')
                        if len(parts) >= 14:
                            try:
                                bssid = parts[0].strip()
                                channel = int(parts[3].strip())
                                power = int(parts[8].strip())
                                essid = parts[13].strip().replace('\x00', '')
                                if bssid != " (not associated)" and bssid != "BSSID":
                                    targets.append({
                                        "bssid": bssid,
                                        "essid": essid if essid and essid.strip() else "[Hidden]",
                                        "channel": channel,
                                        "power": power,
                                    })
                            except IndexError: # Handle cases where line might be malformed
                                log_func(f"[yellow]Skipping malformed CSV line: {line}[/yellow]")
                                continue
                            except ValueError: # Handle cases where channel or power are not integers
                                log_func(f"[yellow]Skipping CSV line with invalid numbers: {line}[/yellow]")
                                continue

        # Sort by power
        targets = sorted(targets, key=lambda x: x['power'], reverse=True)
        
        with open("/tmp/firefly_last_targets.json", "w") as jf:
            json.dump(targets, jf)
        
        # Clean up
        for f in glob.glob(f"{temp_prefix}*"):
            os.remove(f)
        # Also clean up the stdout/stderr files
        if os.path.exists(f"{temp_prefix}.stdout"):
            os.remove(f"{temp_prefix}.stdout")
        if os.path.exists(f"{temp_prefix}.stderr"):
            os.remove(f"{temp_prefix}.stderr")

    return targets

def main():
    check_root(log_func=console.print) # Pass console.print for standalone execution
    mon = get_monitor_interface(log_func=console.print) # Pass console.print
    if not mon:
        console.print("[red]No monitor interface detected.[/red]")
        sys.exit(1)
    
    targets = scan_for_targets(mon, log_func=console.print) # Pass console.print
    if not targets:
        console.print("[red]No targets found. Check your hardware or signal.[/red]")
    else:
        # Table generation will be handled by Textual app
        console.print(Panel(f"[bold green]Success![/bold green] Found {len(targets)} targets."))

if __name__ == "__main__":
    main()
