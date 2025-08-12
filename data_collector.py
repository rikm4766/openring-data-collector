import asyncio
import threading
import pandas as pd
from bleak import BleakClient
import tkinter as tk
from tkinter import ttk
import os


BLE_ADDRESS = "E4:B3:23:F8:3B:5A"
CHARACTERISTIC_UUID = "0000FEF4-0000-1000-8000-00805F9B34FB"

ble_client = None
ble_thread = None
ble_loop = None
collecting = False
df = pd.DataFrame(columns=["Accel_X", "Accel_Y", "Accel_Z", "Gyro_X", "Gyro_Y", "Gyro_Z"])
csv_filename = ""

def notification_handler(sender, data):
    global df, csv_filename
    try:
        values = list(map(int, data.decode().strip().split(",")))
        if len(values) == len(df.columns):
            new_row = pd.DataFrame([values], columns=df.columns)
            df = pd.concat([df, new_row], ignore_index=True)
            # Ensure the directory exists before saving
            os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
            df.to_csv(csv_filename, index=False)
            print(values)
    except Exception as e:
        print("Decode error:", e)

async def ble_task():
    global ble_client, collecting
    try:
        async with BleakClient(BLE_ADDRESS) as client:
            ble_client = client
            await client.start_notify(CHARACTERISTIC_UUID, notification_handler)
            print("BLE Connected.")
            while collecting:
                await asyncio.sleep(0.1)
            await client.stop_notify(CHARACTERISTIC_UUID)
            await client.disconnect()
            print("BLE Disconnected.")
    except Exception as e:
        print("BLE Error:", e)

def start_ble_collection():
    global collecting, ble_thread, ble_loop, csv_filename, df
    if collecting:
        return
    file_no = file_no_var.get().strip()
    gesture = gesture_var.get().strip()
    if not file_no.isdigit() or not gesture:
        status_var.set("Enter a valid gesture and file number.")
        return
    csv_filename = f"gestures/{gesture}/rik/sample{file_no}.csv"
    df = pd.DataFrame(columns=["Accel_X", "Accel_Y", "Accel_Z", "Gyro_X", "Gyro_Y", "Gyro_Z"])
    collecting = True
    status_var.set(f"Starting BLE collection for '{gesture}' (sample {file_no})...")
    
    ble_thread = threading.Thread(target=run_ble_loop, daemon=True)
    ble_thread.start()

def run_ble_loop():
    global ble_loop
    ble_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(ble_loop)
    ble_loop.run_until_complete(ble_task())

def pause_ble_collection():
    global collecting
    if not collecting:
        return
    collecting = False
    
    file_no = file_no_var.get().strip()
    if file_no.isdigit():
        next_file_no = str(int(file_no) + 1)
        file_no_var.set(next_file_no)
    status_var.set("Paused (BLE disconnected). File number incremented.")

def on_key(event):
    # Keyboard shortcuts: 'd' to start, 'f' to pause
    if event.char == 'd':
        start_ble_collection()
    elif event.char == 'f':
        pause_ble_collection()

# GUI setup
root = tk.Tk()
root.title("BLE Data Collector")


mainframe = ttk.Frame(root, padding="10")
mainframe.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

root.resizable(False, False)

# Gesture name input
ttk.Label(mainframe, text="Gesture Name:").grid(row=0, column=0, sticky=tk.W)
gesture_var = tk.StringVar()
gesture_entry = ttk.Entry(mainframe, width=15, textvariable=gesture_var)
gesture_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))

# File number input
ttk.Label(mainframe, text="File Number:").grid(row=1, column=0, sticky=tk.W)
file_no_var = tk.StringVar()
file_no_entry = ttk.Entry(mainframe, width=10, textvariable=file_no_var)
file_no_entry.grid(row=1, column=1, sticky=(tk.W, tk.E))

# Start and Pause buttons
start_button = ttk.Button(mainframe, text="Start (d)", command=start_ble_collection)
start_button.grid(row=2, column=0, pady=5)

pause_button = ttk.Button(mainframe, text="Pause (f)", command=pause_ble_collection)
pause_button.grid(row=2, column=1, pady=5)

# Status label
status_var = tk.StringVar()
status_label = ttk.Label(mainframe, textvariable=status_var)
status_label.grid(row=3, column=0, columnspan=2, sticky=tk.W)
status_var.set("Ready. Enter gesture name and file number.")

# Keyboard bindings
root.bind('<Key>', on_key)

root.mainloop()
