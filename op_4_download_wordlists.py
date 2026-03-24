#!/usr/bin/env python3
import os
import sys
import subprocess
from rich.console import Console
from rich.panel import Panel
from utils import run, check_root, console

WORDLIST_URLS = {
    "RockYou (Standard)": "https://github.com/brannondorsey/naive-hashcat/releases/download/data/rockyou.txt",
    "SecLists (Common)": "https://raw.githubusercontent.com/danielmiessler/SecLists/master/Passwords/Common-Credentials/10-million-password-list-top-1000000.txt"
}

WORDLIST_DIR = os.path.expanduser("~/firefly-wordlists")
os.makedirs(WORDLIST_DIR, exist_ok=True)

def main():
    check_root()
    
    console.print(Panel(f"[bold cyan]Download Wordlists Phase[/bold cyan]\nTarget Directory: {WORDLIST_DIR}"))
    
    console.print("\n[bold]Select Wordlist to Download:[/bold]")
    for i, (name, url) in enumerate(WORDLIST_URLS.items()):
        console.print(f"{i+1}. {name}")
    
    from rich.prompt import IntPrompt
    choice_idx = IntPrompt.ask("Choice", choices=[str(i+1) for i in range(len(WORDLIST_URLS))])
    
    name = list(WORDLIST_URLS.keys())[choice_idx-1]
    url = WORDLIST_URLS[name]
    filename = url.split('/')[-1]
    dest = os.path.join(WORDLIST_DIR, filename)
    
    if os.path.exists(dest):
        console.print(f"[yellow]Wordlist already exists: {dest}[/yellow]")
        return

    console.print(f"[cyan]Downloading {name} from {url}...[/cyan]")
    # We use curl with -L to follow redirects and -O to save the file
    retcode, _, stderr = run(["curl", "-L", "-o", dest, url], timeout=1200) # Give it 20 mins
    
    if retcode == 0:
        console.print(Panel(f"[bold green]SUCCESS: Downloaded to {dest}![/bold green]"))
    else:
        console.print(Panel(f"[bold red]FAILED to download. Stderr: {stderr}[/bold red]"))

if __name__ == "__main__":
    main()
