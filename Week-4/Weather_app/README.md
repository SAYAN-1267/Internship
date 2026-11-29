# Weather Application Using OpenWeather API

A simple Python desktop mini project that looks up current weather for a city using the OpenWeather Current Weather API. The interface is built with Tkinter; it is not a web application.

## Features

- Search by city using the Search button or Enter.
- Displays city and country, current temperature, description, condition icon, feels-like/minimum/maximum temperatures, humidity, wind speed, pressure, cloud cover, visibility, sunrise, and sunset.
- Rejects empty input and reports invalid cities, missing/invalid API keys, network errors, timeouts, rate limits, and unexpected responses.
- Makes API requests on a background thread so the window remains responsive.
- Uses metric units (Celsius and metres per second).

## Technologies

Python 3, Tkinter (included with most Windows Python installations), Requests, python-dotenv, and OpenWeather Current Weather API.

## Get an API key

Create an account at [OpenWeather](https://openweathermap.org/), then create or copy an API key from your account's API keys page. New keys may take a little time to become active.

## Installation

1. Install Python 3 for Windows. Ensure Tkinter is included (the standard Windows installer includes Tcl/Tk).
2. Open PowerShell in this folder and install dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and replace the placeholder with your key:

   ```text
   OPENWEATHER_API_KEY=your_actual_api_key
   ```

   Keep `.env` private; it is excluded by `.gitignore`.

## Run

```powershell
py main.py
```

Enter a city name and select Search or press Enter. Search results show the city-local sunrise and sunset times.

## API integration

`weather.py` reads `OPENWEATHER_API_KEY` from `.env` using python-dotenv and calls `https://api.openweathermap.org/data/2.5/weather` with `q`, `appid`, and `units=metric`. It applies a 10-second timeout, checks common HTTP error statuses, validates the response shape, and returns normalized weather data to `main.py`. The Tkinter app makes the request on a worker thread and schedules all widget updates on Tk's main event loop.
