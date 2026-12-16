# ASIC Mining Optimizer & Digital Twin

A cloud-based simulation and automation toolkit designed to optimize Bitcoin ASIC miner efficiency (`J/TH`), automate Time-of-Use (TOU) power scaling, and model cooling performance before deploying physical hardware.

## Core Features
* **Self-Adjusting Power Optimizer:** Automatically tunes wattage targets based on simulated chip temperatures, ambient heat, and diminishing-returns efficiency curves.
* **Time-of-Use (TOU) Scheduling:** Throttles power consumption during peak utility rate hours to protect net profitability.
* **Safety & Fail-Safe Guardrails:** Includes thermal shutdown triggers (85°C kill switch), hashrate-drop reboot logic, and adjustment cooldown timers.
* **Cooling & ROI Modeling:** Compares air-cooled ducting against liquid immersion setups using live Bitcoin price and network difficulty data.
* **Modular Hardware-Ready Design:** Built to run in Google Colab with zero local storage, structured for easy plug-and-play integration with Braiins OS / LuxOS APIs.

## Tech Stack
* **Environment:** Google Colab (Cloud Python)
* **Data Sources:** Mempool.space Public API (Live BTC Price & Difficulty)
* **Target Firmware:** Braiins OS / LuxOS (Stratum V1/V2 compatible)

