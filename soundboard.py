#!/usr/bin/env python3
"""Soundboard - a small sound effects app for Windows.

Click a pad (or press keys 1-0) to play its sound. Sounds can overlap, so you
can fire off several effects at once. Add your own WAV / MP3 / OGG files with
the "Add sounds" button, right-click a pad to remove it, and use the volume
slider to set the output level. Your pads and volume are saved automatically.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import tkinter as tk  # noqa: E402
from tkinter import filedialog, messagebox  # noqa: E402

import pygame  # noqa: E402

APP_NAME = "Soundboard"
AUDIO_FILETYPES = [("Audio files", "*.wav *.mp3 *.ogg"), ("All files", "*.*")]
HOTKEYS = "1234567890"  # keys that trigger pads 1..10
COLUMNS = 4
MAX_LABEL = 22

BG = "#1e1e24"
FG = "#e8e8ec"
MUTED = "#8a8a96"
MISSING_COLOR = "#4a4a55"
PAD_COLORS = [
    "#e63946", "#c05621", "#2a9d8f", "#457b9d",
    "#8e44ad", "#b7791f", "#264653", "#d62828",
]


def config_path() -> Path:
    """Settings live in %APPDATA%\\Soundboard\\config.json on Windows."""
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / APP_NAME / "config.json"


class Config:
    """The saved list of pads and the volume level."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.sounds: list[str] = []
        self.volume: float = 0.8
        self._load()

    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # no config yet, or unreadable: start empty
        if not isinstance(data, dict):
            return
        sounds = data.get("sounds", [])
        if isinstance(sounds, list):
            self.sounds = [s for s in sounds if isinstance(s, str)]
        volume = data.get("volume", self.volume)
        if isinstance(volume, (int, float)):
            self.volume = min(1.0, max(0.0, float(volume)))

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"sounds": self.sounds, "volume": round(self.volume, 3)}
            self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass  # settings simply won't persist; the app keeps working


class SoundEngine:
    """Plays sound effects through pygame's mixer. Sounds may overlap."""

    CHANNELS = 32

    def __init__(self, volume: float) -> None:
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init()
        pygame.mixer.set_num_channels(self.CHANNELS)
        self.volume = volume
        self._cache: dict[str, pygame.mixer.Sound] = {}

    def play(self, path: str) -> None:
        sound = self._cache.get(path)
        if sound is None:
            sound = pygame.mixer.Sound(path)  # raises pygame.error if unreadable
            self._cache[path] = sound
        channel = sound.play()
        if channel is not None:
            channel.set_volume(self.volume)

    def forget(self, path: str) -> None:
        self._cache.pop(path, None)

    def set_volume(self, volume: float) -> None:
        self.volume = volume
        for i in range(self.CHANNELS):
            pygame.mixer.Channel(i).set_volume(volume)

    def stop_all(self) -> None:
        pygame.mixer.stop()

    def close(self) -> None:
        pygame.mixer.quit()


class SoundboardApp:
    def __init__(self, root: tk.Tk, engine: SoundEngine, config: Config) -> None:
        self.root = root
        self.engine = engine
        self.config = config

        root.title(APP_NAME)
        root.configure(bg=BG)
        root.minsize(460, 320)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_toolbar()
        self.grid_frame = tk.Frame(root, bg=BG)
        self.grid_frame.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        self.status_var = tk.StringVar(value="Add sounds to get started.")
        tk.Label(root, textvariable=self.status_var, anchor="w", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(fill="x", padx=12, pady=(0, 8))

        root.bind("<Key>", self._on_key)
        self.rebuild_pads()

    # ----- layout -------------------------------------------------------

    def _build_toolbar(self) -> None:
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=12, pady=(12, 8))
        btn_style = dict(bg="#2d2d36", fg=FG, activebackground="#3d3d48",
                         activeforeground=FG, relief="flat", padx=12, pady=4,
                         font=("Segoe UI", 10), cursor="hand2")
        tk.Button(bar, text="+ Add sounds", command=self.add_sounds, **btn_style).pack(side="left")
        tk.Button(bar, text="Stop all", command=self.stop_all, **btn_style).pack(side="left", padx=(8, 0))

        tk.Label(bar, text="Volume", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(16, 4))
        self.volume_scale = tk.Scale(
            bar, from_=0, to=100, orient="horizontal", length=160, showvalue=False,
            bg=BG, fg=FG, troughcolor="#2d2d36", highlightthickness=0, bd=0,
            activebackground="#e63946", command=self._on_volume,
        )
        self.volume_scale.set(round(self.config.volume * 100))
        self.volume_scale.pack(side="left")

    def rebuild_pads(self) -> None:
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        if not self.config.sounds:
            tk.Label(
                self.grid_frame, bg=BG, fg=MUTED, font=("Segoe UI", 11),
                text="No sounds yet.\nClick \u201c+ Add sounds\u201d and pick WAV, MP3 or OGG files.",
                justify="center",
            ).pack(expand=True, pady=40)
            return

        for index, path in enumerate(self.config.sounds):
            row, col = divmod(index, COLUMNS)
            exists = os.path.isfile(path)
            name = Path(path).stem
            if len(name) > MAX_LABEL:
                name = name[: MAX_LABEL - 1] + "\u2026"
            prefix = f"{HOTKEYS[index]}  " if index < len(HOTKEYS) else ""
            text = prefix + name + ("" if exists else "\n(file missing)")
            color = PAD_COLORS[index % len(PAD_COLORS)] if exists else MISSING_COLOR

            pad = tk.Button(
                self.grid_frame, text=text, width=14, height=3,
                bg=color, fg="#ffffff", activebackground=color, activeforeground="#ffffff",
                relief="flat", cursor="hand2", font=("Segoe UI", 10, "bold"),
                command=lambda p=path: self.play(p),
            )
            pad.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
            pad.bind("<Button-3>", lambda e, p=path: self._show_pad_menu(e, p))

        for col in range(COLUMNS):
            self.grid_frame.columnconfigure(col, weight=1, uniform="pads")

    def _show_pad_menu(self, event: tk.Event, path: str) -> None:
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Play", command=lambda: self.play(path))
        menu.add_separator()
        menu.add_command(label="Remove from board", command=lambda: self.remove_sound(path))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ----- actions ------------------------------------------------------

    def set_status(self, text: str) -> None:
        self.status_var.set(text)

    def play(self, path: str) -> None:
        if not os.path.isfile(path):
            self.set_status(f"Missing file: {path}")
            return
        try:
            self.engine.play(path)
        except pygame.error as exc:
            self.set_status(f"Could not play {Path(path).name}: {exc}")
            return
        self.set_status(f"Playing {Path(path).name}")

    def add_sounds(self) -> None:
        chosen = filedialog.askopenfilenames(title="Choose sound effects", filetypes=AUDIO_FILETYPES)
        if not chosen:
            return
        added = 0
        for path in chosen:
            path = os.path.abspath(path)
            if path not in self.config.sounds:
                self.config.sounds.append(path)
                added += 1
        self.config.save()
        self.rebuild_pads()
        self.set_status(f"Added {added} sound(s)." if added else "Those sounds are already on the board.")

    def remove_sound(self, path: str) -> None:
        if path in self.config.sounds:
            self.config.sounds.remove(path)
        self.engine.forget(path)
        self.config.save()
        self.rebuild_pads()
        self.set_status(f"Removed {Path(path).name}")

    def stop_all(self) -> None:
        self.engine.stop_all()
        self.set_status("Stopped all sounds.")

    def _on_volume(self, value: str) -> None:
        self.config.volume = float(value) / 100
        self.engine.set_volume(self.config.volume)

    def _on_key(self, event: tk.Event) -> None:
        char = event.char
        if char and char in HOTKEYS:
            index = HOTKEYS.index(char)
            if index < len(self.config.sounds):
                self.play(self.config.sounds[index])

    def _on_close(self) -> None:
        self.config.save()
        self.engine.close()
        self.root.destroy()


def enable_dpi_awareness() -> None:
    """Keep the window sharp on high-DPI Windows displays."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def main() -> int:
    enable_dpi_awareness()
    root = tk.Tk()
    config = Config(config_path())
    try:
        engine = SoundEngine(config.volume)
    except pygame.error as exc:
        messagebox.showerror(APP_NAME, f"Could not start audio output:\n{exc}")
        root.destroy()
        return 1
    SoundboardApp(root, engine, config)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
