#!/usr/bin/env python3
import os
import sys
import json
import glob
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from utils import run, check_root, verify_handshake, console, CAPTURE_DIR

def main():
    check_root()
    
    # Check for current attack state
    attack_file = "/tmp/firefly_current_attack.json"
    cap_file = None
    target_bssid = None
    essid = None

    if os.path.exists(attack_file):
        with open(attack_file, 'r') as af:
            attack = json.load(af)
        cap_file = attack['cap_file']
        target_bssid = attack['bssid']
        essid = attack['essid']
    
    # If no session or file doesn't exist, look for the most recent .cap file
    if not cap_file or not os.path.exists(cap_file):
        cap_files = sorted(glob.glob(f"{CAPTURE_DIR}/*-01.cap"), reverse=True)
        if cap_files:
            cap_file = cap_files[0]
            console.print(f"[yellow]No active session found. Using most recent capture: {os.path.basename(cap_file)}[/yellow]")
        else:
            console.print("[red]No capture files found in ~/firefly-captures/. Run Option 3 first.[/red]")
            sys.exit(1)

    console.print(f"[cyan]Verifying handshake in: {os.path.basename(cap_file)}...[/cyan]")
    
    # Run aircrack-ng to get a list of all handshakes in the file
    retcode, stdout, _ = run(["aircrack-ng", cap_file], timeout=15, suppress_errors=True)
    
    found_any = False
    table = Table(title=f"Handshake Analysis: {os.path.basename(cap_file)}")
    table.add_column("Index", justify="right")
    table.add_column("BSSID")
    table.add_column("ESSID")
    table.add_column("Status", style="bold green")

    # Parse aircrack-ng output for lines with handshakes
    # Example line: "1  20:0C:86:4D:BE:E0  Shanek_5G  WPA (1 handshake)"
    import re
    handshake_matches = re.findall(r"(\d+)\s+([0-9A-F:]{17})\s+(.*?)\s+(WPA \(\d+ handshake\))", stdout)
    
    for match in handshake_matches:
        idx, bssid, es, status = match
        table.add_row(idx, bssid, es.strip(), status)
        found_any = True
        
        # If we have a current attack session, try to associate it
        if target_bssid and bssid.upper() == target_bssid.upper():
             console.print(Panel(f"[bold green]SUCCESS: Handshake captured for target {essid} ({bssid})![/bold green]"))
    
    if found_any:
        console.print(table)
        console.print("\n[bold cyan]Next Step: Option 5 (Convert for Hashcat)[/bold cyan]")
    else:
        console.print(Panel("[bold red]FAILED: No valid WPA Handshakes found in this capture file.[/bold red]"))
        console.print(f"[yellow]Suggestions:[/yellow]\n1. Ensure clients are connected to the target.\n2. Run Option 3 for a longer duration.\n3. Move closer to the Access Point.")

if __name__ == "__main__":
    main()
