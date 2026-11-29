"""Tkinter desktop dashboard for live cryptocurrency market data."""
from __future__ import annotations

import queue
import threading
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from config import AUTO_REFRESH_MS, DEFAULT_COIN_IDS
from crypto_service import CryptoAPIError, CryptoService


class CryptoTrackerApp:
    BG = "#0b1220"
    PANEL = "#111c2e"
    TEXT = "#e7eef8"
    MUTED = "#94a3b8"
    GREEN = "#34d399"
    RED = "#fb7185"

    def __init__(self, root: tk.Tk, service: CryptoService | None = None):
        self.root = root
        self.service = service or CryptoService()
        self.coin_ids = DEFAULT_COIN_IDS.copy()
        self.currency = tk.StringVar(value="USD")
        self.status = tk.StringVar(value="Ready")
        self.last_updated = tk.StringVar(value="Last updated: —")
        self._busy = False
        self._events: queue.Queue = queue.Queue()
        self._rows: dict[str, dict] = {}
        self._build_ui()
        self.root.after(100, self._poll_events)
        self.root.after(300, self.refresh)
        self.root.after(AUTO_REFRESH_MS, self._auto_refresh)

    def _build_ui(self):
        self.root.title("LIVE CRYPTOCURRENCY PRICE TRACKER")
        self.root.geometry("1120x700")
        self.root.minsize(850, 550)
        self.root.configure(bg=self.BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=self.PANEL, foreground=self.TEXT,
                        fieldbackground=self.PANEL, rowheight=38, borderwidth=0,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#1d2a3f", foreground=self.TEXT,
                        font=("Segoe UI Semibold", 10), relief="flat")
        style.map("Treeview", background=[("selected", "#27446a")])
        style.configure("TCombobox", fieldbackground=self.PANEL, background=self.PANEL,
                        foreground=self.TEXT)

        outer = tk.Frame(self.root, bg=self.BG, padx=28, pady=22)
        outer.pack(fill="both", expand=True)
        header = tk.Frame(outer, bg=self.BG)
        header.pack(fill="x", pady=(0, 20))
        tk.Label(header, text="LIVE CRYPTOCURRENCY PRICE TRACKER", bg=self.BG,
                 fg=self.TEXT, font=("Segoe UI", 21, "bold")).pack(anchor="w")
        tk.Label(header, text="Live market data powered by CoinGecko", bg=self.BG,
                 fg=self.MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))

        controls = tk.Frame(outer, bg=self.BG)
        controls.pack(fill="x", pady=(0, 16))
        self.search_entry = tk.Entry(controls, bg=self.PANEL, fg=self.TEXT, insertbackground=self.TEXT,
                                     relief="flat", font=("Segoe UI", 11), width=34)
        self.search_entry.pack(side="left", ipady=10, padx=(0, 8))
        self.search_entry.insert(0, "Search name or symbol…")
        self.search_entry.bind("<Return>", lambda _e: self.search())
        self._button(controls, "Search", self.search).pack(side="left", padx=(0, 8))
        self.refresh_button = self._button(controls, "↻  Refresh", self.refresh)
        self.refresh_button.pack(side="left")
        ttk.Combobox(controls, textvariable=self.currency, values=("USD", "INR"),
                     state="readonly", width=7).pack(side="right", ipady=6)
        tk.Label(controls, text="Display currency", bg=self.BG, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(side="right", padx=9)
        self.currency.trace_add("write", lambda *_: self.refresh())

        cards = tk.Frame(outer, bg=self.BG)
        cards.pack(fill="x", pady=(0, 16))
        self.total_value = tk.StringVar(value="—")
        self.best_value = tk.StringVar(value="—")
        self.worst_value = tk.StringVar(value="—")
        self._card(cards, "TRACKED ASSETS", self.total_value).pack(side="left", fill="x", expand=True, padx=(0, 10))
        self._card(cards, "TOP 24H PERFORMER", self.best_value).pack(side="left", fill="x", expand=True, padx=5)
        self._card(cards, "LOWEST 24H PERFORMER", self.worst_value).pack(side="left", fill="x", expand=True, padx=(10, 0))

        table_wrap = tk.Frame(outer, bg=self.PANEL, padx=10, pady=10)
        table_wrap.pack(fill="both", expand=True)
        columns = ("coin", "symbol", "price", "change", "market_cap", "volume")
        self.table = ttk.Treeview(table_wrap, columns=columns, show="headings", selectmode="browse")
        labels = {"coin": "CRYPTOCURRENCY", "symbol": "SYMBOL", "price": "PRICE",
                  "change": "24H CHANGE", "market_cap": "MARKET CAP", "volume": "24H VOLUME"}
        widths = {"coin": 250, "symbol": 100, "price": 165, "change": 140, "market_cap": 190, "volume": 190}
        for col in columns:
            self.table.heading(col, text=labels[col])
            self.table.column(col, width=widths[col], anchor="w" if col == "coin" else "e")
        self.table.tag_configure("positive", foreground=self.GREEN)
        self.table.tag_configure("negative", foreground=self.RED)
        self.table.tag_configure("neutral", foreground=self.MUTED)
        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        footer = tk.Frame(outer, bg=self.BG)
        footer.pack(fill="x", pady=(12, 0))
        tk.Label(footer, textvariable=self.status, bg=self.BG, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Label(footer, textvariable=self.last_updated, bg=self.BG, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(side="right")

    def _button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg="#2563eb", fg="white",
                         activebackground="#1d4ed8", activeforeground="white", relief="flat",
                         padx=16, pady=9, font=("Segoe UI Semibold", 9), cursor="hand2")

    def _card(self, parent, title, value):
        card = tk.Frame(parent, bg=self.PANEL, padx=16, pady=13)
        tk.Label(card, text=title, bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        tk.Label(card, textvariable=value, bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI Semibold", 15)).pack(anchor="w", pady=(6, 0))
        return card

    def _start(self, work):
        if self._busy:
            return
        self._busy = True
        self.refresh_button.configure(state="disabled")
        self.status.set("Loading live market data…")
        def runner():
            try:
                self._events.put((True, work()))
            except Exception as exc:
                self._events.put((False, exc))
        threading.Thread(target=runner, daemon=True).start()

    def refresh(self):
        ids = self.coin_ids.copy()
        currency = self.currency.get().lower()
        self._start(lambda: (ids, currency, self.service.get_markets(ids, currency)))

    def search(self):
        query = self.search_entry.get().strip()
        if not query or query == "Search name or symbol…":
            self.status.set("Enter a coin name or symbol to search.")
            return
        self._start(lambda: ("search", self.service.search_coins(query)))

    def _poll_events(self):
        try:
            while True:
                ok, result = self._events.get_nowait()
                self._busy = False
                self.refresh_button.configure(state="normal")
                if ok:
                    if result and result[0] == "search":
                        self._show_search_results(result[1])
                    else:
                        self._display_markets(result[2], result[1])
                else:
                    self.status.set(str(result))
                    if isinstance(result, CryptoAPIError):
                        self.root.bell()
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def _show_search_results(self, coins):
        if not coins:
            self.status.set("No cryptocurrency found. Try another name or symbol.")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Choose a cryptocurrency")
        dialog.configure(bg=self.BG)
        dialog.geometry("620x380")
        tk.Label(dialog, text="Select the matching asset", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=16, pady=14)
        listing = ttk.Treeview(dialog, columns=("name", "symbol", "id", "rank"), show="headings")
        for col, label, width in (("name", "NAME", 240), ("symbol", "SYMBOL", 90),
                                  ("id", "COINGECKO ID", 170), ("rank", "RANK", 70)):
            listing.heading(col, text=label); listing.column(col, width=width, anchor="w")
        for coin in coins[:50]:
            listing.insert("", "end", iid=str(coin.get("id", "")), values=(
                coin.get("name", "Unknown"), str(coin.get("symbol", "")).upper(),
                coin.get("id", ""), coin.get("market_cap_rank") or "—"))
        listing.pack(fill="both", expand=True, padx=16)
        def choose(_event=None):
            selected = listing.selection()
            if not selected:
                return
            coin_id = selected[0]
            if coin_id not in self.coin_ids:
                self.coin_ids.append(coin_id)
            dialog.destroy()
            self.refresh()
        listing.bind("<Double-1>", choose)
        self._button(dialog, "Track selected cryptocurrency", choose).pack(anchor="e", padx=16, pady=14)
        self.status.set(f"Found {len(coins)} matches. Select the correct asset.")

    @staticmethod
    def _money(value, currency):
        if value is None:
            return "—"
        symbol = "$" if currency == "usd" else "₹"
        try:
            n = float(value)
            if abs(n) >= 1_000_000_000_000:
                return f"{symbol}{n / 1_000_000_000_000:,.2f}T"
            if abs(n) >= 1_000_000_000:
                return f"{symbol}{n / 1_000_000_000:,.2f}B"
            if abs(n) >= 1_000_000:
                return f"{symbol}{n / 1_000_000:,.2f}M"
            return f"{symbol}{n:,.2f}" if abs(n) >= 1 else f"{symbol}{n:,.6f}"
        except (TypeError, ValueError):
            return "—"

    def _display_markets(self, markets, currency):
        self.currency.set(currency.upper())
        self.table.delete(*self.table.get_children())
        self._rows = {coin.get("id"): coin for coin in markets if isinstance(coin, dict) and coin.get("id")}
        changes = []
        for coin in markets:
            if not isinstance(coin, dict) or not coin.get("id"):
                continue
            change = coin.get("price_change_percentage_24h")
            tag = "positive" if isinstance(change, (int, float)) and change > 0 else "negative" if isinstance(change, (int, float)) and change < 0 else "neutral"
            self.table.insert("", "end", iid=coin["id"], values=(
                coin.get("name", "Unknown"), str(coin.get("symbol", "")).upper(),
                self._money(coin.get("current_price"), currency),
                f"{change:+.2f}%" if isinstance(change, (int, float)) else "—",
                self._money(coin.get("market_cap"), currency),
                self._money(coin.get("total_volume"), currency)), tags=(tag,))
            if isinstance(change, (int, float)):
                changes.append((change, coin.get("name", "Unknown")))
        self.total_value.set(str(len(markets)))
        self.best_value.set(f"{max(changes)[1]}  {max(changes)[0]:+.2f}%" if changes else "—")
        self.worst_value.set(f"{min(changes)[1]}  {min(changes)[0]:+.2f}%" if changes else "—")
        now = datetime.now().astimezone().strftime("%b %d, %Y · %I:%M:%S %p %Z")
        self.last_updated.set(f"Last updated: {now}")
        self.status.set(f"Showing live {currency.upper()} data for {len(markets)} assets · auto-refresh every 60 seconds")

    def _auto_refresh(self):
        if not self._busy:
            self.refresh()
        self.root.after(AUTO_REFRESH_MS, self._auto_refresh)


def main():
    root = tk.Tk()
    CryptoTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
