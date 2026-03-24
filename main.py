#!/usr/bin/env python3
"""
FIREFLY-DEAUTH Wireless Attack TUI v1.3.0 (Ultimate Flow)
Main Entry Point
"""

import os
import sys
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

# Import shared utilities
from utils import (
    check_root, get_primary_wireless_interface, console, VERSION,
    restart_network_manager, stop_network_manager, run
)

# Import module functions
from op_1_enable_monitor import enable_monitor_mode
from op_3a_scan_targets import main as scan_targets_main
from op_3b_start_capture import main as attack_session_main
from op_3d_verify_handshake import main as verify_handshake_main
from op_3e_convert_hashcat import main as convert_hashcat_main
from op_4_download_wordlists import main as download_wordlists_main
from op_4_hashcat_crack import main as hashcat_crack_main
from op_5_aircrack_crack import main as aircrack_crack_main
from op_0_exit_managed import restore_managed_mode

def main():
    check_root()

    interface = get_primary_wireless_interface()
    
    console.clear()
    console.print(Panel(f"[bold cyan]FIREFLY-DEAUTH Wireless Attack TUI v{VERSION}[/bold cyan]\n[italic]Educational Tool - Ultimate Flow[/italic]", border_style="bright_cyan"))

    while True:
        console.print("\n[bold]Main Menu[/bold]")
        console.print("[bold cyan]1. Enable Monitor Mode[/bold cyan]")
        console.print("2. Discovery: Scan for APs (30s)")
        console.print("--- [ Capture Flow ] ---")
        console.print("3. Launch Full Attack Session (Capture + Parallel Deauth)")
        console.print("4. Verify Handshake Capture")
        console.print("--- [ Cracking Assets ] ---")
        console.print("5. [Process] Convert for Hashcat (.hc22000)")
        console.print("6. [Resource] Download/Manage Wordlists")
        console.print("--- [ PW Recovery Phase ] ---")
        console.print("7. [Recommended] Offline Crack (Aircrack-ng) [italic](Works with .cap)[/italic]")
        console.print("8. [Advanced] Offline Crack (Hashcat) [italic](Requires .hc22000)[/italic]")
        console.print("--- [ Maintenance ] ---")
        console.print("9. Restore Normal WiFi")
        console.print("0. Exit & Restore")

        choice = Prompt.ask("Select option", choices=["0","1","2","3","4","5","6","7","8","9"])

        if choice == "0":
            console.print("[bold green]Exiting FIREFLY... Restoring managed mode.[/bold green]")
            restore_managed_mode(interface)
            break
        elif choice == "1":
            enable_monitor_mode(interface)
        elif choice == "2":
            scan_targets_main()
        elif choice == "3":
            attack_session_main() 
        elif choice == "4":
            verify_handshake_main()
        elif choice == "5":
            convert_hashcat_main()
        elif choice == "6":
            download_wordlists_main()
        elif choice == "7":
            aircrack_crack_main()
        elif choice == "8":
            hashcat_crack_main()
        elif choice == "9":
            restore_managed_mode(interface)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user. Exiting...[/yellow]")
        sys.exit(0)