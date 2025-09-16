# main.py
"""
Professional Battery Alert System v3.0
Real-time battery monitoring with clean, professional interface
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
import random
import psutil
import pyttsx3
import sys
import os
import math
import datetime

# External audio backend
try:
    import pygame
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

# System Configuration
CONFIG = {
    'alert_threshold': 50,
    'reset_threshold': 55,
    'monitor_interval': 1.5,
    'alert_message': "Hello Tayyab, your battery is now at fifty percent. Please plug in your charger.",
    'restored_message': "Thanks Tayyab, for plugging in your charger."
}

# Professional Color Scheme
COLORS = {
    'primary_bg': '#0d1117',
    'secondary_bg': '#161b22',
    'accent_blue': '#58a6ff',
    'accent_cyan': '#39d353',
    'text_primary': '#f0f6fc',
    'text_secondary': '#8b949e',
    'text_muted': '#6e7681',
    'success_green': '#238636',
    'warning_orange': '#d29922',
    'critical_red': '#f85149',
    'border_subtle': '#30363d'
}

# Global Application State
app_state = {
    'monitoring_active': True,
    'alert_triggered': False,
    'power_connected': False,
    'cleanup_initiated': False
}

class AudioManager:
    def __init__(self):
        self.tts_engine = None
        self.pygame_ready = False
        self.initialize_audio()
    
    def initialize_audio(self):
        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty("rate", 140)
            self.tts_engine.setProperty("volume", 0.9)
        except Exception as e:
            print(f"TTS initialization failed: {e}")
        
        if PYGAME_OK:
            try:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                self.pygame_ready = True
            except Exception as e:
                print(f"Audio mixer initialization failed: {e}")
    
    def speak_message(self, message):
        if self.tts_engine:
            try:
                self.tts_engine.say(message)
                self.tts_engine.runAndWait()
            except Exception as e:
                print(f"TTS error: {e}")
    
    def play_alert_tone(self):
        if self.pygame_ready:
            try:
                alert_sound = os.path.join(getattr(sys, '_MEIPASS', '.'), 'alert.mp3')
                if os.path.exists(alert_sound):
                    pygame.mixer.music.load(alert_sound)
                    pygame.mixer.music.play(-1)
            except Exception as e:
                print(f"Alert sound error: {e}")
    
    def stop_alert_tone(self):
        if self.pygame_ready:
            try:
                pygame.mixer.music.stop()
            except:
                pass

class BatteryMonitor:
    def __init__(self, ui_callback, alert_callback, restore_callback):
        self.ui_update = ui_callback
        self.on_alert = alert_callback
        self.on_restore = restore_callback
        self.audio = AudioManager()
        
    def start_monitoring(self):
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
    
    def _monitor_loop(self):
        while app_state['monitoring_active']:
            try:
                battery_info = psutil.sensors_battery()
                if not battery_info:
                    time.sleep(CONFIG['monitor_interval'])
                    continue
                
                battery_level = int(battery_info.percent)
                power_connected = battery_info.power_plugged
                app_state['power_connected'] = power_connected
                
                # Update UI with current battery status
                self.ui_update(battery_level, power_connected)
                
                # Handle critical battery alert
                if battery_level <= CONFIG['alert_threshold'] and not app_state['alert_triggered']:
                    self._trigger_alert()
                
                # Handle power restoration
                if battery_level > CONFIG['reset_threshold'] and app_state['alert_triggered']:
                    self._restore_normal_operation()
                
                # Handle charger connection during alert
                if power_connected and app_state['alert_triggered'] and not app_state['cleanup_initiated']:
                    self._handle_power_connected()
                
            except Exception as e:
                print(f"Battery monitoring error: {e}")
            
            time.sleep(CONFIG['monitor_interval'])
    
    def _trigger_alert(self):
        app_state['alert_triggered'] = True
        self.on_alert()
        threading.Thread(target=self._audio_alert, daemon=True).start()
    
    def _restore_normal_operation(self):
        app_state['alert_triggered'] = False
        self.on_restore()
        self.audio.stop_alert_tone()
    
    def _handle_power_connected(self):
        app_state['cleanup_initiated'] = True
        self.audio.stop_alert_tone()
        threading.Thread(target=lambda: (
            self.audio.speak_message(CONFIG['restored_message']),
            time.sleep(2),
            self._shutdown_application()
        ), daemon=True).start()
    
    def _audio_alert(self):
        self.audio.speak_message(CONFIG['alert_message'])
        self.audio.play_alert_tone()
    
    def _shutdown_application(self):
        app_state['monitoring_active'] = False

class ProfessionalBatteryUI:
    def __init__(self, root):
        self.root = root
        self.current_battery_level = 100
        self.power_status = False
        self.alert_active = False
        self.animation_counter = 0
        
        self._setup_main_window()
        self._initialize_canvas()
        self._start_animation_loop()
        
    def _setup_main_window(self):
        self.root.title("Battery Alert By Deved")
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.root.configure(bg=COLORS['primary_bg'])
        self.root.attributes("-topmost", True)
        
        # Set application icon
        try:
            icon_file = os.path.join(getattr(sys, '_MEIPASS', '.'), 'battery.ico')
            if os.path.exists(icon_file):
                self.root.iconbitmap(icon_file)
        except:
            pass
    
    def _initialize_canvas(self):
        self.display_canvas = tk.Canvas(
            self.root, 
            highlightthickness=0, 
            bg=COLORS['primary_bg']
        )
        self.display_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        self.root.bind("<Configure>", self._on_window_resize)
    
    def _on_window_resize(self, event):
        if event.widget == self.root:
            self.root.after(100, self._refresh_display)
    
    def update_battery_status(self, level, power_connected):
        self.current_battery_level = level
        self.power_status = power_connected
    
    def activate_alert_mode(self):
        self.alert_active = True
    
    def deactivate_alert_mode(self):
        self.alert_active = False
    
    def _start_animation_loop(self):
        self._render_frame()
        
    def _render_frame(self):
        if not app_state['monitoring_active']:
            return
        
        self.animation_counter += 1
        canvas_width = max(self.root.winfo_width() - 20, 880)
        canvas_height = max(self.root.winfo_height() - 20, 580)
        
        self.display_canvas.delete("all")
        self._draw_main_interface(canvas_width, canvas_height)
        
        if self.alert_active:
            self._draw_critical_alert_overlay(canvas_width, canvas_height)
        
        self.root.after(40, self._render_frame)
    
    def _draw_main_interface(self, width, height):
        # Draw background grid
        self._draw_background_grid(width, height)
        
        # Draw header section
        self._draw_header_panel(width)
        
        # Draw main content areas
        self._draw_battery_visualization(width, height)
        self._draw_system_information_panel(width, height)
        
        # Draw status footer
        self._draw_status_footer(width, height)
    
    def _draw_background_grid(self, width, height):
        grid_color = self._blend_colors(COLORS['border_subtle'], 0.3)
        
        # Vertical grid lines
        for x in range(0, width, 80):
            self.display_canvas.create_line(
                x, 0, x, height, 
                fill=grid_color, width=1
            )
        
        # Horizontal grid lines  
        for y in range(0, height, 80):
            self.display_canvas.create_line(
                0, y, width, y, 
                fill=grid_color, width=1
            )
    
    def _draw_header_panel(self, width):
        header_height = 80
        
        # Header background
        self.display_canvas.create_rectangle(
            0, 0, width, header_height,
            fill=COLORS['secondary_bg'], outline=""
        )
        
        # Header border
        self.display_canvas.create_line(
            0, header_height, width, header_height,
            fill=COLORS['accent_blue'], width=3
        )
        
        # System title
        title_text = "Battery Alert App"
        self.display_canvas.create_text(
            width // 2, header_height // 2,
            text=title_text,
            font=("Segoe UI", 22, "bold"),
            fill=COLORS['text_primary'],
            anchor="center"
        )
        
        # Status indicator
        status_text = "ONLINE" if app_state['monitoring_active'] else "OFFLINE"
        status_color = COLORS['success_green'] if app_state['monitoring_active'] else COLORS['critical_red']
        
        self.display_canvas.create_text(
            width - 100, header_height // 2,
            text=f"● {status_text}",
            font=("Segoe UI", 12, "bold"),
            fill=status_color,
            anchor="center"
        )
    
    def _draw_battery_visualization(self, width, height):
        center_x = width // 3
        center_y = height // 2 + 20
        radius = min(110, height // 6)
        
        # Battery level circle
        self._draw_battery_level_circle(center_x, center_y, radius)
        
        # Battery percentage display
        self._draw_battery_percentage(center_x, center_y)
        
        # Power status indicator
        self._draw_power_connection_status(center_x, center_y + radius + 50)
    
    def _draw_battery_level_circle(self, cx, cy, radius):
        # Outer ring background
        self.display_canvas.create_oval(
            cx - radius, cy - radius, cx + radius, cy + radius,
            fill=COLORS['secondary_bg'], 
            outline=COLORS['border_subtle'], 
            width=2
        )
        
        # Battery level arc
        if self.current_battery_level > 0:
            level_color = self._get_battery_level_color(self.current_battery_level)
            arc_extent = -int(3.6 * self.current_battery_level)
            
            self.display_canvas.create_arc(
                cx - radius + 15, cy - radius + 15, 
                cx + radius - 15, cy + radius - 15,
                start=90, extent=arc_extent,
                outline=level_color, width=12,
                style="arc"
            )
    
    def _draw_battery_percentage(self, cx, cy):
        # Main percentage text
        percentage_text = f"{self.current_battery_level}%"
        self.display_canvas.create_text(
            cx, cy - 10,
            text=percentage_text,
            font=("Segoe UI", 36, "bold"),
            fill=COLORS['text_primary'],
            anchor="center"
        )
        
        # Battery status label
        status_label = self._get_battery_status_label()
        status_color = self._get_battery_level_color(self.current_battery_level)
        
        self.display_canvas.create_text(
            cx, cy + 25,
            text=status_label,
            font=("Segoe UI", 14, "bold"),
            fill=status_color,
            anchor="center"
        )
    
    def _draw_power_connection_status(self, cx, cy):
        if self.power_status:
            connection_text = "⚡ POWER CONNECTED"
            connection_color = COLORS['success_green']
        else:
            connection_text = "🔋 BATTERY MODE"
            connection_color = COLORS['warning_orange']
        
        self.display_canvas.create_text(
            cx, cy,
            text=connection_text,
            font=("Segoe UI", 12, "bold"),
            fill=connection_color,
            anchor="center"
        )
    
    def _draw_system_information_panel(self, width, height):
        panel_x = width // 2 + 50
        panel_y = height // 2 - 120
        panel_width = 400
        panel_height = 240
        
        # Panel background
        self.display_canvas.create_rectangle(
            panel_x, panel_y, panel_x + panel_width, panel_y + panel_height,
            fill=COLORS['secondary_bg'],
            outline=COLORS['accent_blue'],
            width=2
        )
        
        # Panel header
        self.display_canvas.create_text(
            panel_x + 20, panel_y + 25,
            text="SYSTEM DIAGNOSTICS",
            font=("Segoe UI", 16, "bold"),
            fill=COLORS['accent_blue'],
            anchor="w"
        )
        
        # Information rows
        info_data = [
            ("Battery Level", f"{self.current_battery_level}%"),
            ("Power Source", "AC Adapter" if self.power_status else "Battery"),
            ("Alert Threshold", f"{CONFIG['alert_threshold']}%"),
            ("Monitor Status", "ACTIVE" if app_state['monitoring_active'] else "INACTIVE"),
            ("Alert State", "🚨 CRITICAL" if self.alert_active else "✓ NORMAL"),
            ("Last Update", datetime.datetime.now().strftime("%H:%M:%S"))
        ]
        
        for i, (label, value) in enumerate(info_data):
            y_position = panel_y + 60 + (i * 28)
            
            # Label
            self.display_canvas.create_text(
                panel_x + 25, y_position,
                text=f"{label}:",
                font=("Segoe UI", 11),
                fill=COLORS['text_secondary'],
                anchor="w"
            )
            
            # Value with appropriate color
            value_color = self._get_info_value_color(label, value)
            self.display_canvas.create_text(
                panel_x + 200, y_position,
                text=value,
                font=("Segoe UI", 11, "bold"),
                fill=value_color,
                anchor="w"
            )
    
    def _draw_status_footer(self, width, height):
        footer_height = 40
        footer_y = height - footer_height
        
        # Footer background
        self.display_canvas.create_rectangle(
            0, footer_y, width, height,
            fill=COLORS['secondary_bg'],
            outline=""
        )
        
        # Footer border
        self.display_canvas.create_line(
            0, footer_y, width, footer_y,
            fill=COLORS['border_subtle'], width=1
        )
        
        # Application info
        app_info = f"Battery Monitor v3.0 Professional Edition"
        self.display_canvas.create_text(
            20, footer_y + footer_height // 2,
            text=app_info,
            font=("Segoe UI", 10),
            fill=COLORS['text_muted'],
            anchor="w"
        )
        
        # Current time
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.display_canvas.create_text(
            width - 20, footer_y + footer_height // 2,
            text=current_time,
            font=("Segoe UI", 10),
            fill=COLORS['text_muted'],
            anchor="e"
        )
    
    def _draw_critical_alert_overlay(self, width, height):
        # Semi-transparent alert overlay
        overlay_alpha = 0.85 + 0.15 * math.sin(self.animation_counter * 0.15)
        overlay_color = self._blend_colors(COLORS['critical_red'], overlay_alpha * 0.2)
        
        self.display_canvas.create_rectangle(
            0, 0, width, height,
            fill=overlay_color, outline=""
        )
        
        # Pulsing alert message
        pulse_intensity = 0.7 + 0.3 * math.sin(self.animation_counter * 0.1)
        alert_color = self._blend_colors(COLORS['critical_red'], pulse_intensity)
        
        # Main alert text
        alert_message = "⚠ CRITICAL BATTERY LEVEL ⚠"
        self.display_canvas.create_text(
            width // 2, height // 2 - 60,
            text=alert_message,
            font=("Segoe UI", 28, "bold"),
            fill=COLORS['text_primary'],
            anchor="center"
        )
        
        # Instruction text
        instruction_text = "Connect power adapter to continue operation"
        self.display_canvas.create_text(
            width // 2, height // 2 - 20,
            text=instruction_text,
            font=("Segoe UI", 16),
            fill=COLORS['warning_orange'],
            anchor="center"
        )
        
        # Battery level warning
        level_warning = f"Current Level: {self.current_battery_level}% (Threshold: {CONFIG['alert_threshold']}%)"
        self.display_canvas.create_text(
            width // 2, height // 2 + 20,
            text=level_warning,
            font=("Segoe UI", 14),
            fill=COLORS['text_secondary'],
            anchor="center"
        )
    
    def _get_battery_level_color(self, level):
        if level <= 20:
            return COLORS['critical_red']
        elif level <= 50:
            return COLORS['warning_orange']
        else:
            return COLORS['success_green']
    
    def _get_battery_status_label(self):
        if self.current_battery_level <= 20:
            return "CRITICAL"
        elif self.current_battery_level <= 50:
            return "LOW POWER"
        else:
            return "OPTIMAL"
    
    def _get_info_value_color(self, label, value):
        if "Alert State" in label:
            return COLORS['critical_red'] if "CRITICAL" in value else COLORS['success_green']
        elif "Power Source" in label:
            return COLORS['success_green'] if "AC" in value else COLORS['warning_orange']
        elif "Monitor Status" in label:
            return COLORS['success_green'] if "ACTIVE" in value else COLORS['critical_red']
        else:
            return COLORS['text_primary']
    
    def _blend_colors(self, color, opacity):
        try:
            hex_color = color.lstrip('#')
            r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
            bg_r, bg_g, bg_b = 13, 17, 23  # Primary background RGB
            
            blended_r = int(bg_r + (r - bg_r) * opacity)
            blended_g = int(bg_g + (g - bg_g) * opacity)  
            blended_b = int(bg_b + (b - bg_b) * opacity)
            
            return f"#{blended_r:02x}{blended_g:02x}{blended_b:02x}"
        except:
            return color
    
    def _refresh_display(self):
        # Force refresh of display elements
        pass

def initialize_application():
    root = tk.Tk()
    ui_interface = ProfessionalBatteryUI(root)
    
    def update_ui_callback(level, power_connected):
        root.after(0, lambda: ui_interface.update_battery_status(level, power_connected))
    
    def alert_callback():
        root.after(0, ui_interface.activate_alert_mode)
    
    def restore_callback():
        root.after(0, ui_interface.deactivate_alert_mode)
    
    def shutdown_callback():
        app_state['monitoring_active'] = False
        root.after(1500, root.destroy)
    
    # Initialize battery monitoring system
    monitor = BatteryMonitor(update_ui_callback, alert_callback, restore_callback)
    monitor.start_monitoring()
    
    # Handle window close event
    root.protocol("WM_DELETE_WINDOW", shutdown_callback)
    
    return root

if __name__ == "__main__":
    application_window = initialize_application()
    application_window.mainloop()