# Vehicle Parking Management System

A Python desktop app for managing a 10-space parking lot. An attendant can see which spaces are free, register an arriving vehicle, and calculate the parking fee when it leaves. The app uses Tkinter for the interface and SQLite to keep a local history of visits.

## Features

- View available and occupied spaces on a parking slot map.
- Register a vehicle by its registration number and type. The app assigns a free space and records the entry time.
- Prevent a second check-in while the same vehicle is already parked.
- Calculate the parking fee at checkout, free the space, and save a receipt.
- Search parking history, filter visits by status, and export records to CSV.
- Generate a daily summary of completed visits and parking revenue.

## Run the app

You’ll need Python 3 with Tkinter support. Download or clone this repository, open a terminal in the folder containing `main.py`, and run:

```bash
python main.py
```

On Windows, you can also use `py main.py`. On macOS or Linux, use `python3 main.py` if needed.

On the first run, the app creates `parking.db` beside `main.py`. Each visit has its own record, so a vehicle can return another day without overwriting its earlier visits. Records remain available after the app closes.

## How billing works

The fee depends on the vehicle type and the time parked. The app rounds each stay up to the next whole hour and applies a one-hour minimum. For example, at the three-wheeler rate of Rs. 60 per hour, a 45-minute stay costs Rs. 60 and a 70-minute stay costs Rs. 120.

## Project team

Developed by Group 06 as a mini-project for the Python Programming Certificate Course (COMP 21034).
