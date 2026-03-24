#!/usr/bin/env python3
import os
import sys
import glob
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt
from utils import run, check_root, console, CAPTURE_DIR

def crack_handshake():
    # Filter for capture files in CAPTURE_DIR
    cap_files = sorted(glob.glob(f"{CAPTURE_DIR}/*-01.cap"), reverse=True)
    if not cap_files:
        console.print(f"[red]No capture (.cap) files found in {CAPTURE_DIR}![/red]")
        return False
    
    console.print("\n[bold]Captured files:[/bold]")
    for i, file in enumerate(cap_files):
        console.print(f"{i+1}. {os.path.basename(file)}")
    
    choice = IntPrompt.ask("Select capture to crack", choices=[str(i+1) for i in range(len(cap_files))])
    cap = cap_files[int(choice)-1]
    hc = cap.replace(".cap", ".hc22000")
    
    console.print(f"Converting {os.path.basename(cap)} to hashcat format...")
    retcode, _, stderr = run(["hcxpcapngtool", "-o", hc, cap])
    if retcode != 0:
        console.print(f"[red]Failed to convert .cap to .hc22000 format. Stderr: {stderr}[/red]")
        return False

    console.print(f"Attempting to crack {os.path.basename(hc)} with Hashcat...")
    # Using rockyou.txt by default if it exists, or user can provide rule
    wordlist = "rockyou.txt"
    if not os.path.exists(wordlist):
         # Try common locations
         common_locations = ["/usr/share/wordlists/rockyou.txt", "/usr/share/dict/rockyou.txt", os.path.expanduser("~/rockyou.txt")]
         for loc in common_locations:
              if os.path.exists(loc):
                    wordlist = loc
                    break
    
    if not os.path.exists(wordlist):
        console.print(f"[yellow]Wordlist '{wordlist}' not found. Please provide a path.[/yellow]")
        wordlist = input("Path to wordlist: ").strip()

    if not os.path.exists(wordlist):
        console.print("[red]Wordlist not found. Exiting cracking process.[/red]")
        return False

    console.print(f"[bold cyan]Running: hashcat -m 22000 {hc} {wordlist}...[/bold cyan]")
    retcode, stdout, stderr = run(["hashcat", "-m", "22000", hc, wordlist, "-r", "./best64.rule", "--force"])
    
    if retcode == 0:
        console.print(f"[bold green]SUCCESS: Password found for {os.path.basename(cap)}![/bold green]")
        console.print(f"[green]Hashcat Output:\n{stdout}[/green]")
        return True
    else:
        console.print(f"[bold red]FAILED: Password not found for {os.path.basename(cap)}.[/bold red]")
        console.print(f"[red]Hashcat Stderr:\n{stderr}[/red]")
        return False

def main():
    check_root()
    crack_handshake()

if __name__ == "__main__":
    main()
