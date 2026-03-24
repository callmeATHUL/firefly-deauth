#!/usr/bin/env python3
import os
import sys
import glob
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt
from utils import run, check_root, verify_handshake, console, CAPTURE_DIR

def main():
    check_root()
    
    # Filter for capture files in CAPTURE_DIR
    cap_files = sorted(glob.glob(f"{CAPTURE_DIR}/*-01.cap"), reverse=True)
    if not cap_files:
        console.print(f"[red]No capture (.cap) files found in {CAPTURE_DIR}![/red]")
        sys.exit(1)
    
    console.print("\n[bold]Captured files to verify:[/bold]")
    for i, file in enumerate(cap_files):
        # Maybe show some info? Or just name.
        console.print(f"{i+1}. {os.path.basename(file)}")
    
    choice = IntPrompt.ask("Select file", choices=[str(i+1) for i in range(len(cap_files))])
    cap = cap_files[int(choice)-1]
    
    # We need BSSID too. If we don't have it, we can try to guess or use airodump-ng info.
    # But usually user just chose a target in Step 3A.
    import json
    targets_file = "/tmp/firefly_last_targets.json"
    if os.path.exists(targets_file):
        with open(targets_file, 'r') as jf:
             targets = json.load(jf)
             if targets:
                  console.print("\n[yellow]Select BSSID target to verify against:[/yellow]")
                  for i, t in enumerate(targets):
                       console.print(f"{i+1}. {t['essid']} ({t['bssid']})")
                  b_choice = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(targets))])
                  target_bssid = targets[int(b_choice)-1]['bssid']
             else:
                  target_bssid = input("BSSID not found in cache. Enter Target BSSID: ").strip()
    else:
        target_bssid = input("Target BSSID: ").strip()

    if verify_handshake(cap, target_bssid):
        console.print(Panel(f"[bold green]VERIFIED: Valid WPA Handshake found in {os.path.basename(cap)}![/bold green]"))
        console.print(f"[cyan]You can now proceed to Offline Crack (Option 4).[/cyan]")
    else:
        console.print(Panel(f"[bold red]FAILED: No valid WPA Handshake found in {os.path.basename(cap)}.[/bold red]"))
        console.print(f"[yellow]Try re-running Targeted Attack [Step B] or ensuring a client is connected.[/yellow]")

if __name__ == "__main__":
    main()
