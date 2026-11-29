import threading
import tkinter as tk
from datetime import datetime, timedelta, timezone
from tkinter import ttk

from weather import WeatherError, fetch_weather

BACKGROUND = "#eaf4fb"
CARD = "#ffffff"
INK = "#16324f"
MUTED = "#5f7488"
ACCENT = "#1877b8"


def weather_symbol(condition: str, icon_code: str = "") -> str:
    code_symbols = {
        "01": "☀️", "02": "🌤️", "03": "☁️", "04": "☁️",
        "09": "🌧️", "10": "🌦️", "11": "⛈️", "13": "❄️", "50": "🌫️",
    }
    if icon_code[:2] in code_symbols:
        return code_symbols[icon_code[:2]]
    symbols = {
        "clear": "☀️",
        "clouds": "☁️",
        "rain": "🌧️",
        "drizzle": "🌦️",
        "thunderstorm": "⛈️",
        "snow": "❄️",
        "mist": "🌫️",
        "smoke": "🌫️",
        "haze": "🌫️",
        "dust": "🌫️",
        "fog": "🌫️",
        "sand": "🌫️",
        "ash": "🌫️",
        "squall": "💨",
        "tornado": "🌪️",
    }
    return symbols.get(condition.lower(), "🌤️")


def local_time(timestamp: int, offset_seconds: int) -> str:
    city_timezone = timezone(timedelta(seconds=offset_seconds))
    return datetime.fromtimestamp(timestamp, tz=city_timezone).strftime("%I:%M %p").lstrip("0")


class WeatherApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Weather Application")
        self.geometry("560x700")
        self.minsize(480, 620)
        self.configure(bg=BACKGROUND)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TEntry", padding=10, font=("Segoe UI", 12))
        style.configure("Search.TButton", font=("Segoe UI", 11, "bold"), padding=(16, 9),
                        background=ACCENT, foreground="white")
        style.map("Search.TButton", background=[("active", "#12649b")])

        self.city_var = tk.StringVar()
        self._build_ui()
        self.city_entry.focus_set()

    def _build_ui(self) -> None:
        tk.Label(self, text="Weather Application", font=("Segoe UI", 23, "bold"),
                 bg=BACKGROUND, fg=INK).pack(pady=(28, 4))
        tk.Label(self, text="Current conditions for any city", font=("Segoe UI", 11),
                 bg=BACKGROUND, fg=MUTED).pack(pady=(0, 20))

        search = tk.Frame(self, bg=BACKGROUND)
        search.pack(fill="x", padx=30)
        self.city_entry = ttk.Entry(search, textvariable=self.city_var)
        self.city_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.city_entry.bind("<Return>", lambda _event: self.search())
        self.search_button = ttk.Button(search, text="Search", style="Search.TButton", command=self.search)
        self.search_button.pack(side="left")

        self.error_label = tk.Label(self, text="", font=("Segoe UI", 10), bg=BACKGROUND,
                                    fg="#b42318", wraplength=490, justify="center")
        self.error_label.pack(pady=(8, 2))

        self.card = tk.Frame(self, bg=CARD, highlightthickness=1, highlightbackground="#d6e5ef")
        self.card.pack(fill="both", expand=True, padx=30, pady=(8, 26))
        self._show_empty_state()

    def _clear_card(self) -> None:
        for child in self.card.winfo_children():
            child.destroy()

    def _show_empty_state(self) -> None:
        tk.Label(self.card, text="🌤️", font=("Segoe UI Emoji", 46), bg=CARD, fg=ACCENT).pack(pady=(60, 12))
        tk.Label(self.card, text="Search a city to see its weather", font=("Segoe UI", 14),
                 bg=CARD, fg=MUTED).pack(pady=(0, 60))

    def search(self) -> None:
        city = self.city_var.get().strip()
        if not city:
            self.error_label.config(text="Please enter a city name.")
            self.city_entry.focus_set()
            return
        self.error_label.config(text="")
        self.search_button.config(state="disabled", text="Loading…")
        threading.Thread(target=self._fetch_in_background, args=(city,), daemon=True).start()

    def _fetch_in_background(self, city: str) -> None:
        try:
            result = fetch_weather(city)
            self.after(0, lambda: self._display_weather(result))
        except WeatherError as exc:
            self.after(0, lambda message=str(exc): self._show_error(message))
        except Exception:
            self.after(0, lambda: self._show_error("An unexpected error occurred. Please try again."))

    def _show_error(self, message: str) -> None:
        self.search_button.config(state="normal", text="Search")
        self.error_label.config(text=message)

    def _display_weather(self, data: dict) -> None:
        self.search_button.config(state="normal", text="Search")
        self.error_label.config(text="")
        self._clear_card()
        city_line = data["city"] + (f", {data['country']}" if data["country"] else "")
        tk.Label(self.card, text=city_line, font=("Segoe UI", 18, "bold"),
                 bg=CARD, fg=INK).pack(pady=(20, 0))
        tk.Label(self.card, text=weather_symbol(data["condition"], data["icon_code"]), font=("Segoe UI Emoji", 42),
                 bg=CARD).pack(pady=(5, 0))
        tk.Label(self.card, text=f"{data['temperature']:.1f}°C", font=("Segoe UI", 38, "bold"),
                 bg=CARD, fg=INK).pack()
        tk.Label(self.card, text=data["description"], font=("Segoe UI", 14),
                 bg=CARD, fg=MUTED).pack(pady=(0, 14))

        details = [
            ("Feels like", f"{data['feels_like']:.1f} °C"),
            ("Minimum", f"{data['minimum']:.1f} °C"),
            ("Maximum", f"{data['maximum']:.1f} °C"),
            ("Humidity", f"{data['humidity']}%"),
            ("Wind speed", f"{data['wind_speed']} m/s"),
            ("Pressure", f"{data['pressure']} hPa"),
            ("Cloud cover", f"{data['clouds']}%"),
            ("Visibility", f"{data['visibility']:.1f} km" if data["visibility"] is not None else "—"),
            ("Sunrise", local_time(data["sunrise"], data["timezone"])),
            ("Sunset", local_time(data["sunset"], data["timezone"])),
        ]
        grid = tk.Frame(self.card, bg=CARD)
        grid.pack(fill="x", padx=22, pady=(0, 20))
        for index, (label, value) in enumerate(details):
            row, col = divmod(index, 2)
            cell = tk.Frame(grid, bg="#f4f8fb", padx=12, pady=8)
            cell.grid(row=row, column=col, sticky="nsew", padx=5, pady=4)
            tk.Label(cell, text=label, font=("Segoe UI", 9), bg="#f4f8fb", fg=MUTED).pack(anchor="w")
            tk.Label(cell, text=value, font=("Segoe UI", 11, "bold"), bg="#f4f8fb", fg=INK).pack(anchor="w")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)


if __name__ == "__main__":
    WeatherApp().mainloop()



