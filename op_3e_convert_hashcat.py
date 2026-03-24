#!/usr/bin/env python3
import os
import sys
import json
from rich.console import Console
from rich.panel import Panel
from utils import run, check_root, console

def main():
    check_root()
    
    # Check for current attack state or choose from list
    attack_file = "/tmp/firefly_current_attack.json"
    if os.path.exists(attack_file):
        with open(attack_file, 'r') as af:
            attack = json.load(af)
        cap = attack['cap_file']
    else:
        # Fallback to choosing from list if no active session
        from rich.prompt import IntPrompt
        import glob
        from utils import CAPTURE_DIR
        cap_files = sorted(glob.glob(f"{CAPTURE_DIR}/*-01.cap"), reverse=True)
        if not cap_files:
             console.print(f"[red]No capture files found in {CAPTURE_DIR}[/red]")
             sys.exit(1)
        console.print("\n[bold]Captured files to convert:[/bold]")
        for i, f in enumerate(cap_files):
             console.print(f"{i+1}. {os.path.basename(f)}")
        choice = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(cap_files))])
        cap = cap_files[int(choice)-1]

    if not os.path.exists(cap):
        console.print(f"[red]File {cap} not found.[/red]")
        sys.exit(1)

    hc_final = cap.replace(".cap", ".hc22000")
    
    console.print(Panel(f"[bold cyan]Conversion Phase[/bold cyan]\nInput: {os.path.basename(cap)}"))
    
    # Try Method 1: hcxpcapngtool (Standard for 22000 mode)
    retcode, _, _ = run(["hcxpcapngtool", "-o", hc_final, cap], suppress_errors=True)
    if retcode == 0 and os.path.exists(hc_final) and os.path.getsize(hc_final) > 0:
        console.print(Panel(f"[bold green]Method 1 (hcxtools) Successful![/bold green]\nFile: {hc_final}"))
        final_file = hc_final
    else:
        # Try Method 2: aircrack-ng (Legacy/Fallback)
        console.print("[yellow]hcxtools (hcxpcapngtool) failed or missing. Trying aircrack-ng...[/yellow]")
        hccapx_prefix = cap.replace(".cap", "")
        hccapx_final = cap.replace(".cap", ".hccapx")
        retcode, _, _ = run(["aircrack-ng", "-j", hccapx_prefix, cap], suppress_errors=True)
        if retcode == 0 and os.path.exists(hccapx_final) and os.path.getsize(hccapx_final) > 0:
             console.print(Panel(f"[bold green]Method 2 (aircrack-ng) Successful![/bold green]\nFile: {hccapx_final}"))
             final_file = hccapx_final
        else:
             console.print(Panel("[bold red]All conversion methods failed.[/bold red]\nPlease install hcxtools (preferred) or aircrack-ng."))
             return

    # Success! Save to session
    if os.path.exists(attack_file):
         with open(attack_file, 'r') as af:
              attack = json.load(af)
         attack['hc_file'] = final_file
         with open(attack_file, 'w') as af:
              json.dump(attack, af)
              
    console.print("\n[bold cyan]Next Step: Option 6 (Offline Crack)[/bold cyan]")

if __name__ == "__main__":
    main()
