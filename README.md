# High-Density Compute Thermal & Power Optimizer

A Codespaces-friendly simulation and automation toolkit for ASIC thermal and power efficiency (`J/TH`), Time-of-Use scaling, and cooling performance.

## Core Features
* **Self-Adjusting Power Optimizer:** Automatically tunes wattage targets based on simulated chip temperatures, ambient heat, and diminishing-returns efficiency curves.
* **Time-of-Use (TOU) Scheduling:** Throttles power consumption during peak utility rate hours to protect net profitability.
* **Safety & Fail-Safe Guardrails:** Includes thermal shutdown triggers (85°C kill switch), hashrate-drop reboot logic, and adjustment cooldown timers.
* **Cooling & ROI Modeling:** Compares air ducting and liquid immersion using live Bitcoin price and network difficulty data.
* **Browser Dashboard:** Run interactive simulations with Plotly charts and in-memory CSV export.
* **Solar & Circuit Safety:** Model free solar energy during 10:00–15:00 and warn when a target exceeds the 80% continuous-load limit.
* **Custom Hardware:** Enter custom hashrate, wattage, and purchase price values for a profile-specific simulation.
* **Hardware Export:** Copy a winning auto-tuned Braiins TOML template and placeholder-only live controller script.
* **Dark Hardware Control Center:** Organized sidebar presets, executive status metrics, dark Plotly charts/gauges, and searchable tuning logs.
* **Home vs. Hosted:** Compare projected 12-month home TOU profit with a 98% uptime hosted facility estimate.
* **Winter Heat-Reuse:** Optionally credit the equivalent electric space-heater savings from November through March.
* **Live Hardware Status:** Poll a configured miner through the engine abstraction with clear placeholder/configuration errors.
* **Auto-Pilot Optimizer:** Grid-search wattage targets and peak throttling rules, then apply the highest-profit thermally safe configuration.
* **Bookmarkable Settings:** Sync sidebar controls to browser URL query parameters for refresh-safe bookmarks.
* **Personal Defaults:** Load utility rates, circuit size, and favorite miner from `profiles.json`; edit or download the updated JSON in the sidebar.
* **Fresno Weather:** Use live hourly Open-Meteo temperatures with deterministic offline fallback values.
* **Simulation-only:** The app does not connect to mining pools or control physical hardware.

## Tech Stack
* **Environment:** GitHub Codespaces / Local Python
* **Data Sources:** Mempool.space public API

## Codespaces Setup

Install the dependencies and launch the browser dashboard:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The dashboard loads a dark Bitcoin-orange theme from `.streamlit/config.toml`.

Opening the repository in GitHub Codespaces automatically installs the requirements,
starts Streamlit on port 8501, and forwards the app to your browser.

Run the quick engine verification:

```bash
python -m unittest -v test_engine.py
```

The GitHub Actions workflow in `.github/workflows/test.yml` runs `python test_engine.py`
automatically on every push to `main`.

