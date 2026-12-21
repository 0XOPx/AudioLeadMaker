import queue
import threading
import sys
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import pygame

from crashhandler import show_crash_dialog
from audioprocessor import create_lead


WIDTH = 920
HEIGHT = 680
BACKGROUND = (15, 17, 23)
PANEL = (25, 28, 37)
PANEL_LIGHT = (32, 36, 47)
ACCENT = (112, 151, 220)
TEXT = (239, 241, 247)
MUTED = (151, 160, 178)
GREEN = (111, 201, 151)
RED = (226, 116, 116)


class AudioLeadMaker:
    def __init__(self):
        pygame.init()
        self.tk_root = tk.Tk()
        self.tk_root.withdraw()
        self.tk_root.attributes("-topmost", True)
        sys.excepthook = self.handle_unhandled_exception
        pygame.display.set_caption("audioleadmaker")
        icon_path = Path(__file__).resolve().parent / "icon.ico"
        fallback_icon_path = Path(__file__).resolve().parent / "icon.png"
        try:
            window_icon = pygame.image.load(str(icon_path))
        except (pygame.error, OSError):
            window_icon = pygame.image.load(str(fallback_icon_path))
        pygame.display.set_icon(window_icon)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui", 22)
        self.small = pygame.font.SysFont("segoeui", 15)
        self.tiny = pygame.font.SysFont("segoeui", 13)
        self.input_path = None
        self.output_folder = Path.home() / "Music"
        self.detune = -4.0
        self.notes_text = ""
        self.notes_active = False
        self.dragging_slider = False
        self.processing = False
        self.progress = 0.0
        self.status = "ready"
        self.status_color = MUTED
        self.export_status = "no export yet"
        self.worker_queue = queue.Queue()
        self.running = True
        self.generate_rect = pygame.Rect(42, 545, 245, 58)
        self.export_rect = pygame.Rect(307, 545, 245, 58)
        self.notes_rect = pygame.Rect(42, 382, 530, 42)
        self.slider_rect = pygame.Rect(42, 482, 530, 10)

    def shutdown(self):
        self.running = False

    def handle_unhandled_exception(self, exception_type, exception, exception_traceback):
        formatted = "".join(traceback.format_exception(exception_type, exception, exception_traceback))
        show_crash_dialog(self.tk_root, exception, formatted, self.shutdown)

    def text(self, value, position, color=TEXT, font=None):
        surface = (font or self.small).render(str(value), True, color)
        self.screen.blit(surface, position)

    def button(self, rect, label, enabled=True, active=False):
        color = (54, 75, 108) if active else ((43, 48, 61) if enabled else (34, 36, 44))
        pygame.draw.rect(self.screen, color, rect, border_radius=9)
        pygame.draw.rect(self.screen, (75, 85, 105), rect, 1, border_radius=9)
        surface = self.font.render(label, True, TEXT if enabled else (112, 117, 129))
        self.screen.blit(surface, surface.get_rect(center=rect.center))

    def draw(self):
        self.screen.fill(BACKGROUND)
        pygame.draw.rect(self.screen, PANEL, pygame.Rect(22, 20, WIDTH - 44, HEIGHT - 40), border_radius=17)
        self.text("audioleadmaker", (42, 38), TEXT, pygame.font.SysFont("segoeui", 30, bold=True))
        self.text("layered audio lead generator", (44, 78), MUTED, self.small)
        pygame.draw.line(self.screen, (54, 59, 73), (42, 112), (878, 112), 1)

        self.text("main audio file", (42, 139), TEXT, self.font)
        file_rect = pygame.Rect(42, 190, 836, 66)
        pygame.draw.rect(self.screen, PANEL_LIGHT, file_rect, border_radius=9)
        pygame.draw.rect(self.screen, (58, 64, 80), file_rect, 1, border_radius=9)
        input_label = str(self.input_path) if self.input_path else "no audio file selected"
        self.text(input_label, (58, 212), TEXT if self.input_path else MUTED, self.small)
        self.button(pygame.Rect(742, 202, 120, 42), "browse")

        self.text("result folder", (42, 270), TEXT, self.font)
        folder_rect = pygame.Rect(42, 310, 836, 66)
        pygame.draw.rect(self.screen, PANEL_LIGHT, folder_rect, border_radius=9)
        pygame.draw.rect(self.screen, (58, 64, 80), folder_rect, 1, border_radius=9)
        self.text(str(self.output_folder), (58, 332), TEXT, self.small)
        self.button(pygame.Rect(742, 322, 120, 42), "browse")

        self.text("optional MIDI notes", (42, 382), TEXT, self.small)
        pygame.draw.rect(self.screen, PANEL_LIGHT, self.notes_rect, border_radius=8)
        pygame.draw.rect(self.screen, ACCENT if self.notes_active else (58, 64, 80), self.notes_rect, 1, border_radius=8)
        notes_label = self.notes_text if self.notes_text else "e.g. 48,60,72 (leave empty to skip)"
        self.text(notes_label, (55, 394), TEXT if self.notes_text else MUTED, self.small)

        self.text("detune", (42, 440), TEXT, self.font)
        self.text(f"{self.detune:+.1f} cents", (470, 444), ACCENT, self.font)
        pygame.draw.line(self.screen, (65, 72, 89), (self.slider_rect.x, self.slider_rect.centery), (self.slider_rect.right, self.slider_rect.centery), 7)
        ratio = (self.detune + 100.0) / 200.0
        knob_x = int(self.slider_rect.x + ratio * self.slider_rect.width)
        pygame.draw.line(self.screen, ACCENT, (self.slider_rect.x, self.slider_rect.centery), (knob_x, self.slider_rect.centery), 7)
        pygame.draw.circle(self.screen, (235, 239, 248), (knob_x, self.slider_rect.centery), 11)
        self.text("-100", (self.slider_rect.x, 502), MUTED, self.tiny)
        self.text("0", (self.slider_rect.centerx - 3, 502), MUTED, self.tiny)
        self.text("+100", (self.slider_rect.right - 32, 502), MUTED, self.tiny)
        self.text("default: -4 cents", (620, 482), MUTED, self.small)

        self.button(self.generate_rect, "generate lead", enabled=not self.processing, active=not self.processing and self.input_path is not None)
        self.button(self.export_rect, "export wav", enabled=False)

        self.text("audio processing", (42, 610), TEXT, self.small)
        self.text(self.status, (190, 610), self.status_color, self.small)
        pygame.draw.rect(self.screen, (48, 53, 66), pygame.Rect(42, 637, 510, 7), border_radius=4)
        pygame.draw.rect(self.screen, ACCENT, pygame.Rect(42, 637, int(510 * self.progress), 7), border_radius=4)
        self.text("export status", (600, 610), TEXT, self.small)
        self.text(self.export_status, (600, 633), self.status_color, self.tiny)
        pygame.display.flip()

    def choose_file(self):
        selected = filedialog.askopenfilename(
            parent=self.tk_root,
            title="select main audio file",
            initialdir=str(self.input_path.parent if self.input_path else Path.home()),
            filetypes=[("audio files", "*.wav *.mp3 *.ogg *.flac *.m4a *.aac *.wma *.aiff *.aif"), ("all files", "*.*")],
        )
        if selected:
            self.input_path = Path(selected)
            self.status = "audio file selected"
            self.status_color = GREEN

    def choose_folder(self):
        selected = filedialog.askdirectory(
            parent=self.tk_root,
            title="select result folder",
            initialdir=str(self.output_folder),
            mustexist=True,
        )
        if selected:
            self.output_folder = Path(selected)
            self.status = "result folder selected"
            self.status_color = GREEN

    def start_processing(self):
        if self.processing:
            return
        if not self.input_path:
            self.status = "select a main audio file first"
            self.status_color = RED
            return
        if not self.input_path.is_file():
            self.status = "the selected audio file does not exist"
            self.status_color = RED
            return

        self.processing = True
        self.progress = 0.1
        self.status = "processing audio layers"
        self.status_color = ACCENT
        self.export_status = "processing"
        input_path = self.input_path
        output_folder = self.output_folder
        detune = self.detune
        notes = self.notes_text
        self.draw()

        def worker():
            try:
                output_folder.mkdir(parents=True, exist_ok=True)
                target = output_folder / f"{input_path.stem}_lead.wav"
                suffix = 1
                while target.exists():
                    target = output_folder / f"{input_path.stem}_lead_{suffix}.wav"
                    suffix += 1
                create_lead(input_path, target, detune, notes)
                self.worker_queue.put(("success", target))
            except Exception as error:
                self.worker_queue.put(("error", error, traceback.format_exc()))

        threading.Thread(target=worker, daemon=True).start()

    def poll_worker(self):
        try:
            result, payload, *details = self.worker_queue.get_nowait()
        except queue.Empty:
            return
        self.processing = False
        if result == "success":
            self.progress = 1.0
            self.status = "lead generated successfully"
            self.status_color = GREEN
            self.export_status = str(payload)
        else:
            self.progress = 0.0
            self.status = "audio processing failed"
            self.status_color = RED
            self.export_status = str(payload)[:75]
            formatted = details[0] if details else str(payload)
            show_crash_dialog(self.tk_root, payload, formatted, self.shutdown)

    def update_slider(self, x):
        ratio = max(0.0, min(1.0, (x - self.slider_rect.x) / self.slider_rect.width))
        self.detune = round(-100.0 + ratio * 200.0, 1)

    def run(self):
        while self.running:
            self.poll_worker()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if pygame.Rect(742, 202, 120, 42).collidepoint(event.pos):
                        self.choose_file()
                    elif pygame.Rect(742, 322, 120, 42).collidepoint(event.pos):
                        self.choose_folder()
                    elif self.notes_rect.collidepoint(event.pos):
                        self.notes_active = True
                    elif self.generate_rect.collidepoint(event.pos) or self.export_rect.collidepoint(event.pos):
                        self.notes_active = False
                        self.start_processing()
                    elif self.slider_rect.inflate(0, 24).collidepoint(event.pos):
                        self.notes_active = False
                        self.dragging_slider = True
                        self.update_slider(event.pos[0])
                elif event.type == pygame.TEXTINPUT and self.notes_active:
                    allowed = "0123456789, "
                    self.notes_text += "".join(character for character in event.text if character in allowed)
                elif event.type == pygame.KEYDOWN and self.notes_active:
                    if event.key == pygame.K_BACKSPACE:
                        self.notes_text = self.notes_text[:-1]
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        self.notes_active = False
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.dragging_slider = False
                elif event.type == pygame.MOUSEMOTION and self.dragging_slider:
                    self.update_slider(event.pos[0])
            self.draw()
            self.clock.tick(60)
        try:
            if self.tk_root.winfo_exists():
                self.tk_root.destroy()
        except tk.TclError:
            pass
        pygame.quit()


if __name__ == "__main__":
    try:
        AudioLeadMaker().run()
    except Exception as error:
        show_crash_dialog(None, error, traceback.format_exc())
