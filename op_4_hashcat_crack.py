#!/usr/bin/env python3
import os
import sys
import glob
import json
import subprocess
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt
from utils import check_root, console, CAPTURE_DIR

WORDLIST_DIR = os.path.expanduser("~/firefly-wordlists")

def main():
    check_root()
    
    # Check for active session cached hashcat file
    attack_file = "/tmp/firefly_current_attack.json"
    hc = None
    if os.path.exists(attack_file):
        with open(attack_file, 'r') as af:
            attack = json.load(af)
        hc = attack.get('hc_file')
        if hc and not os.path.exists(hc):
            hc = None

    if not hc:
        # Search for all converted files
        hc_files = sorted(glob.glob(f"{CAPTURE_DIR}/*.hc22000") + glob.glob(f"{CAPTURE_DIR}/*.hccapx*"), reverse=True)
        if not hc_files:
            console.print(Panel(f"[bold red]No processed hash files found in {CAPTURE_DIR}![/bold red]"))
            console.print(f"[yellow]Run Option 5: Process Capture first.[/yellow]")
            sys.exit(1)
        
        console.print("\n[bold]Select file to crack:[/bold]")
        for i, file in enumerate(hc_files):
            console.print(f"{i+1}. {os.path.basename(file)}")
        
        choice = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(hc_files))])
        hc = hc_files[int(choice)-1]
    
    # Mode detection based on file extension
    if hc.endswith(".hc22000"):
        mode = "22000"
    elif hc.endswith(".hccapx"):
        mode = "2500"
    else:
        console.print(f"[bold red]Unsupported hash file format: {os.path.basename(hc)}[/bold red]")
        console.print("[yellow]Only .hc22000 (recommended) and .hccapx files are supported.[/yellow]")
        sys.exit(1)

    # Search for all possible wordlists
    wordlist_paths = [WORDLIST_DIR, "/usr/share/wordlists", os.path.expanduser("~")]
    all_wordlists = []
    for path in wordlist_paths:
        if os.path.exists(path):
            all_wordlists.extend(glob.glob(f"{path}/*.txt"))
            all_wordlists.extend(glob.glob(f"{path}/**/*.txt", recursive=True))
    
    all_wordlists = sorted(list(set([f for f in all_wordlists if os.path.isfile(f)])))

    if not all_wordlists:
        wordlist = input("Path to wordlist: ").strip()
    else:
        console.print("\n[bold]Select Wordlist to Use:[/bold]")
        for i, wl in enumerate(all_wordlists):
            console.print(f"{i+1}. {os.path.basename(wl)} ({os.path.dirname(wl)})")
        choice_wl = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(all_wordlists))])
        wordlist = all_wordlists[int(choice_wl)-1]

    if not os.path.exists(wordlist):
        console.print("[red]Wordlist not found.[/red]")
        sys.exit(1)

    console.print(Panel(f"[bold cyan]Launching Hashcat Attack[/bold cyan]\nTarget: {os.path.basename(hc)}\nWordlist: {os.path.basename(wordlist)}\nMode: {mode}\n\n[cyan]Hashcat progress will be shown below live.[/cyan]"))
    
    # Modern Hashcat command with --force and -w 3
    # Use subprocess.run to allow live output
    cmd = ["hashcat", "-m", mode, hc, wordlist, "--force", "-w", "3"]
    
    try:
        subprocess.run(cmd)
        
        console.print("\n[bold green]Hashcat session finished.[/bold green]")
        console.print("[italic]Check Hashcat output above for results.[/italic]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Cracking interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error launching hashcat: {e}[/bold red]")

if __name__ == "__main__":
    main()
