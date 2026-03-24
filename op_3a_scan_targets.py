#!/usr/bin/env python3
import os
import sys
import glob
import time
import subprocess
import json
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from utils import run, check_root, is_monitor_active, console

def get_monitor_interface():
    retcode, out, _ = run(["iw", "dev"], suppress_errors=True)
    if retcode == 0:
        for line in out.splitlines():
            if "Interface" in line:
                iface = line.split()[1]
                if iface.endswith('mon') or is_monitor_active(iface):
                    return iface
    return None

def scan_for_targets(monitor_interface, duration=30):
    if not is_monitor_active(monitor_interface):
        console.print(f"[red]Monitor mode is not active on {monitor_interface}. Enable it first.[/red]")
        return []

    console.print(f"[cyan]Scanning for targets on {monitor_interface} for {duration}s...[/cyan]")
    temp_prefix = os.path.join("/tmp", f"firefly_scan_{int(time.time())}")
    temp_csv_file = f"{temp_prefix}-01.csv"
    
    # Clean up
    for f in glob.glob(f"{temp_prefix}*"):
        os.remove(f)

    # Launch airodump-ng
    scan_proc = subprocess.Popen([
        "airodump-ng", "--band", "abg", "--write", temp_prefix, 
        "--output-format", "csv", monitor_interface
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with console.status(f"[bold green]Scanning Access Points ({duration}s remaining)...[/bold green]", spinner="dots") as status:
        try:
            for i in range(duration, 0, -1):
                status.update(f"[bold green]Scanning Access Points ({i}s remaining)...[/bold green]")
                time.sleep(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Scan interrupted.[/yellow]")
        finally:
            scan_proc.terminate()
            scan_proc.wait()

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
                            except: continue

        # Sort by power
        targets = sorted(targets, key=lambda x: x['power'], reverse=True)
        
        with open("/tmp/firefly_last_targets.json", "w") as jf:
            json.dump(targets, jf)
        
        # Clean up
        for f in glob.glob(f"{temp_prefix}*"):
            os.remove(f)
    return targets

def main():
    check_root()
    mon = get_monitor_interface()
    if not mon:
        console.print("[red]No monitor interface detected.[/red]")
        sys.exit(1)
    
    targets = scan_for_targets(mon)
    if not targets:
        console.print("[red]No targets found. Check your hardware or signal.[/red]")
    else:
        table = Table(title="Discovered Access Points", header_style="bold magenta")
        table.add_column("No.", justify="right", style="cyan")
        table.add_column("ESSID", style="green")
        table.add_column("BSSID", style="white")
        table.add_column("Ch", justify="center", style="yellow")
        table.add_column("PWR", justify="center")

        for i, ap in enumerate(targets):
            pwr_color = "green" if ap['power'] > -60 else "yellow" if ap['power'] > -75 else "red"
            table.add_row(
                str(i+1), 
                ap['essid'], 
                ap['bssid'], 
                str(ap['channel']), 
                f"[{pwr_color}]{ap['power']}[/{pwr_color}]"
            )
        
        console.print(table)
        console.print(f"\n[bold green]Success![/bold green] Found {len(targets)} targets. Run Option 3 to start capture.")

if __name__ == "__main__":
    main()
