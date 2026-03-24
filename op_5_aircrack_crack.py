#!/usr/bin/env python3
import os
import sys
import glob
import json
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt
from utils import check_root, console, CAPTURE_DIR

WORDLIST_DIR = os.path.expanduser("~/firefly-wordlists")

def main():
    check_root()
    
    # Selection of .cap file
    cap_files = sorted(glob.glob(f"{CAPTURE_DIR}/*-01.cap"), reverse=True)
    if not cap_files:
        console.print(Panel(f"[bold red]No capture files found in {CAPTURE_DIR}![/bold red]"))
        sys.exit(1)
    
    # Check for active session for BSSID hint
    attack_file = "/tmp/firefly_current_attack.json"
    target_bssid = None
    if os.path.exists(attack_file):
        with open(attack_file, 'r') as af:
            attack = json.load(af)
        target_bssid = attack.get('bssid')

    console.print("\n[bold]Select capture file to crack:[/bold]")
    for i, file in enumerate(cap_files):
        console.print(f"{i+1}. {os.path.basename(file)}")
    
    choice = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(cap_files))])
    cap = cap_files[int(choice)-1]
    
    # Wordlist selection
    wordlist_paths = [WORDLIST_DIR, "/usr/share/wordlists", os.path.expanduser("~")]
    all_wordlists = []
    for path in wordlist_paths:
        if os.path.exists(path):
            all_wordlists.extend(glob.glob(f"{path}/*.txt"))
            all_wordlists.extend(glob.glob(f"{path}/**/*.txt", recursive=True))
    
    all_wordlists = sorted(list(set([f for f in all_wordlists if os.path.isfile(f)])))

    if not all_wordlists:
        console.print(f"[yellow]No wordlists found.[/yellow]")
        wordlist = input("Path: ").strip()
    else:
        console.print("\n[bold]Select Wordlist:[/bold]")
        for i, wl in enumerate(all_wordlists):
            console.print(f"{i+1}. {os.path.basename(wl)} ({os.path.dirname(wl)})")
        choice_wl = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(all_wordlists))])
        wordlist = all_wordlists[int(choice_wl)-1]

    if not os.path.exists(wordlist) or not os.path.exists(cap):
        console.print("[red]Missing files.[/red]")
        sys.exit(1)

    # Launching Aircrack-ng
    # We'll use os.system for the most direct terminal access to avoid buffering issues
    console.print(Panel(f"[bold green]Launching Aircrack-ng[/bold green]\nTarget: {os.path.basename(cap)}\nWordlist: {os.path.basename(wordlist)}\n\n[cyan]Watch the screen below. If prompted for an index, type it and press Enter.[/cyan]"))
    
    cmd = f"aircrack-ng -w '{wordlist}' '{cap}'"
    if target_bssid:
        console.print(f"[italic]Hint: Your last target was {target_bssid}[/italic]")
    
    try:
        # Flush buffers to prevent mixed output
        sys.stdout.flush()
        sys.stderr.flush()
        
        # Execute directly
        os.system(cmd)
        
        console.print("\n[bold green]Cracked session completed.[/bold green]")
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Cracking interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error launching aircrack-ng: {e}[/bold red]")

if __name__ == "__main__":
    main()
