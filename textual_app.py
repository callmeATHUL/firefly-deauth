from textual.app import App, ComposeResult, on
from textual.widgets import Header, Footer, Static, Button, Log
from textual.containers import Container, Vertical, Horizontal
from textual.worker import Worker, WorkerState
from rich.panel import Panel

# Assuming utils.py and other op_*.py files are in the same directory or importable
from utils import VERSION, get_primary_wireless_interface, is_monitor_active, run, check_root
from op_1_enable_monitor import enable_monitor_mode
from op_0_exit_managed import restore_managed_mode
from op_3a_scan_targets import get_monitor_interface, scan_for_targets

class FireflyDeauthTUI(App):
    """A Textual dashboard app for Firefly-Deauth."""

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("m", "toggle_monitor_mode", "Toggle Monitor Mode"),
        ("s", "scan_for_aps", "Scan for APs"),
        ("a", "launch_attack_session", "Launch Attack Session"),
        ("v", "verify_handshake_capture", "Verify Handshake"),
        ("c", "convert_for_hashcat", "Convert for Hashcat"),
        ("w", "download_wordlists", "Download Wordlists"),
        ("r", "aircrack_crack", "Aircrack Crack"),
        ("h", "hashcat_crack", "Hashcat Crack"),
        ("n", "restore_normal_wifi", "Restore WiFi"),
    ]

    CSS_PATH = "firefly_tui.css"

    interface_status = "N/A"
    current_interface = None
    current_monitor_interface = None # To store the active monitor interface

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="app-grid"):
            with Vertical(id="status-panel"):
                yield Static(self.get_interface_status_display(), id="interface-status")
                yield Button("Toggle Monitor Mode (m)", id="toggle-monitor-button", variant="primary")
                yield Button("Scan for APs (s)", id="scan-button", variant="default")
                yield Static("[bold blue]Scan Results:[/bold blue]", id="scan-results-title")
                yield Static("No scan performed yet.", id="scan-results")
            yield Log(id="output-log")
        yield Footer()
    
    def on_mount(self) -> None:
        self.run_worker(self._initialize_app)

    async def _initialize_app(self) -> None:
        check_root(log_func=self.log)
        await self.update_interface_status()

    def get_interface_status_display(self) -> Panel:
        return Panel(f"[bold white]Interface Status:[/bold white]\n{self.interface_status}", border_style="blue")

    async def update_interface_status(self) -> None:
        self.log("Updating interface status...")
        self.current_interface = await self.run_worker(get_primary_wireless_interface, log_func=self.log, exclusive=True)
        if self.current_interface:
            is_mon = is_monitor_active(self.current_interface, log_func=self.log)
            mode = "Monitor Mode" if is_mon else "Managed Mode"
            if is_mon:
                self.current_monitor_interface = self.current_interface
            else:
                self.current_monitor_interface = None

            self.interface_status = f"Interface: [bold green]{self.current_interface}[/bold green] ({mode})"
        else:
            self.interface_status = "[bold red]No wireless interface found or selected.[/bold red]"
        self.query_one("#interface-status", Static).update(self.get_interface_status_display())

    async def _toggle_monitor_mode_worker(self):
        if not self.current_interface:
            self.log("[red]No primary wireless interface detected. Cannot toggle monitor mode.[/red]")
            return

        is_mon = is_monitor_active(self.current_interface, log_func=self.log)
        if is_mon:
            self.log(f"Restoring {self.current_interface} to managed mode...")
            await self.run_worker(restore_managed_mode, self.current_interface, log_func=self.log)
            self.log("Managed mode restoration complete.")
            self.current_monitor_interface = None
        else:
            self.log(f"Enabling monitor mode on {self.current_interface}...")
            new_interface = await self.run_worker(enable_monitor_mode, self.current_interface, log_func=self.log)
            if new_interface:
                self.current_interface = new_interface
                self.current_monitor_interface = new_interface
                self.log(f"[green]Monitor mode enabled on {self.current_monitor_interface}[/green]")
            else:
                self.log("[red]Failed to enable monitor mode.[/red]")
        await self.update_interface_status()

    def action_toggle_monitor_mode(self) -> None:
        self.log("Toggle monitor mode action triggered.")
        self.run_worker(self._toggle_monitor_mode_worker)

    @on(Button.Pressed, "#toggle-monitor-button")
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "toggle-monitor-button":
            self.action_toggle_monitor_mode()
        elif event.button.id == "scan-button":
            self.action_scan_for_aps()

    async def _quit_app(self):
        self.log("Exiting FIREFLY... Restoring managed mode.")
        if self.current_interface:
            await self.run_worker(restore_managed_mode, self.current_interface, log_func=self.log)
        self.exit()

    def action_quit(self) -> None:
        self.run_worker(self._quit_app)

    async def _scan_for_aps_worker(self):
        self.log("[bold yellow]Initiating AP scan...[/bold yellow]")
        if not self.current_monitor_interface:
            self.log("[red]Monitor mode is not active. Please enable monitor mode first.[/red]")
            return

        self.query_one("#scan-results", Static).update("Scanning in progress...")
        
        # Function to update status in the Textual log for scan_for_targets
        def textual_update_status(message):
            self.log(message)

        targets = await self.run_worker(
            scan_for_targets,
            self.current_monitor_interface,
            duration=10, # Shorten duration for testing
            log_func=self.log,
            update_status_func=textual_update_status
        )

        if targets:
            table_content = "[bold green]Discovered Access Points:[/bold green]\n"
            table_content += "[cyan]No.[/cyan] | [green]ESSID[/green] | [white]BSSID[/white] | [yellow]Ch[/yellow] | [white]PWR[/white]\n"
            table_content += "------|---------|---------|----|------\n"
            for i, ap in enumerate(targets):
                pwr_color = "green" if ap['power'] > -60 else "yellow" if ap['power'] > -75 else "red"
                table_content += (
                    f"{i+1:<5} | {ap['essid']:<7} | {ap['bssid']:<17} | {ap['channel']:<2} | [{pwr_color}]{ap['power']}[/{pwr_color}]\n"
                )
            self.query_one("#scan-results", Static).update(table_content)
            self.log(f"[bold green]Scan complete![/bold green] Found {len(targets)} targets.")
        else:
            self.query_one("#scan-results", Static).update("[red]No targets found.[/red]")
            self.log("[red]Scan completed, but no targets were found.[/red]")

    def action_scan_for_aps(self) -> None:
        self.run_worker(self._scan_for_aps_worker)

    def action_launch_attack_session(self) -> None:
        self.log("Launching attack session... (Not yet implemented)")

    def action_verify_handshake_capture(self) -> None:
        self.log("Verifying handshake capture... (Not yet implemented)")

    def action_convert_for_hashcat(self) -> None:
        self.log("Converting for Hashcat... (Not yet implemented)")

    def action_download_wordlists(self) -> None:
        self.log("Downloading/managing wordlists... (Not yet implemented)")

    def action_aircrack_crack(self) -> None:
        self.log("Offline crack (Aircrack-ng)... (Not yet implemented)")

    def action_hashcat_crack(self) -> None:
        self.log("Offline crack (Hashcat)... (Not yet implemented)")

    async def _restore_normal_wifi_worker(self):
        self.log("Restoring normal WiFi...")
        if self.current_interface:
            await self.run_worker(restore_managed_mode, self.current_interface, log_func=self.log)
            self.log("Normal WiFi restored (if successful).")
        else:
            self.log("[yellow]No active interface to restore.[/yellow]")
        await self.update_interface_status()
        
    def action_restore_normal_wifi(self) -> None:
        self.run_worker(self._restore_normal_wifi_worker)

if __name__ == "__main__":
    app = FireflyDeauthTUI()
    app.run()
