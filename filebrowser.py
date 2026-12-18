from pathlib import Path

import pygame


AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".wma", ".aiff", ".aif"}


class FileBrowser:
    def __init__(self, screen, font, small_font, mode, start_path=None):
        self.screen = screen
        self.font = font
        self.small_font = small_font
        self.mode = mode
        self.current = Path(start_path or Path.home()).expanduser()
        if not self.current.is_dir():
            self.current = self.current.parent
        self.selected = None
        self.entries = []
        self.scroll = 0
        self.refresh()

    def refresh(self):
        try:
            entries = list(self.current.iterdir())
        except OSError:
            entries = []
        directories = sorted((entry for entry in entries if entry.is_dir()), key=lambda item: item.name.lower())
        files = sorted((entry for entry in entries if entry.is_file() and self.mode == "file" and entry.suffix.lower() in AUDIO_EXTENSIONS), key=lambda item: item.name.lower())
        self.entries = directories + files
        self.selected = None
        self.scroll = 0

    def draw_button(self, rect, text, active=False):
        pygame.draw.rect(self.screen, (48, 52, 65) if active else (34, 38, 49), rect, border_radius=7)
        pygame.draw.rect(self.screen, (83, 91, 112), rect, 1, border_radius=7)
        label = self.font.render(text, True, (238, 240, 246))
        self.screen.blit(label, label.get_rect(center=rect.center))

    def run(self):
        clock = pygame.time.Clock()
        width, height = self.screen.get_size()
        panel = pygame.Rect(90, 55, width - 180, height - 110)
        row_height = 35
        list_rect = pygame.Rect(panel.x + 20, panel.y + 110, panel.width - 40, panel.height - 175)
        visible_rows = max(1, list_rect.height // row_height)

        while True:
            self.screen.fill((15, 17, 23))
            pygame.draw.rect(self.screen, (25, 28, 37), panel, border_radius=14)
            pygame.draw.rect(self.screen, (57, 63, 78), panel, 1, border_radius=14)
            title = self.font.render("select audio file" if self.mode == "file" else "select result folder", True, (242, 243, 248))
            self.screen.blit(title, (panel.x + 20, panel.y + 17))
            path_text = self.small_font.render(str(self.current), True, (166, 174, 192))
            self.screen.blit(path_text, (panel.x + 20, panel.y + 55))
            up_rect = pygame.Rect(panel.right - 120, panel.y + 17, 100, 34)
            self.draw_button(up_rect, "up")
            pygame.draw.rect(self.screen, (18, 20, 27), list_rect, border_radius=8)
            pygame.draw.rect(self.screen, (49, 54, 68), list_rect, 1, border_radius=8)

            for index, entry in enumerate(self.entries[self.scroll:self.scroll + visible_rows]):
                row = pygame.Rect(list_rect.x + 4, list_rect.y + 4 + index * row_height, list_rect.width - 8, row_height - 2)
                if self.selected == entry:
                    pygame.draw.rect(self.screen, (55, 74, 105), row, border_radius=5)
                prefix = "[folder]" if entry.is_dir() else "[audio]"
                label = self.small_font.render(f"{prefix}  {entry.name}", True, (230, 233, 241))
                self.screen.blit(label, (row.x + 10, row.y + 7))

            footer_y = panel.bottom - 49
            cancel_rect = pygame.Rect(panel.right - 220, footer_y, 90, 32)
            choose_rect = pygame.Rect(panel.right - 120, footer_y, 100, 32)
            self.draw_button(cancel_rect, "cancel")
            self.draw_button(choose_rect, "select", self.selected is not None or self.mode == "folder")
            hint = "double-click a folder to open it" if self.mode == "folder" else "double-click an audio file to select it"
            self.screen.blit(self.small_font.render(hint, True, (139, 148, 166)), (panel.x + 20, footer_y + 8))
            pygame.display.flip()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return None
                    if event.key == pygame.K_BACKSPACE:
                        self.current = self.current.parent
                        self.refresh()
                if event.type == pygame.MOUSEWHEEL and list_rect.collidepoint(pygame.mouse.get_pos()):
                    self.scroll = max(0, min(max(0, len(self.entries) - visible_rows), self.scroll - event.y))
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if up_rect.collidepoint(event.pos):
                        self.current = self.current.parent
                        self.refresh()
                    elif cancel_rect.collidepoint(event.pos):
                        return None
                    elif choose_rect.collidepoint(event.pos):
                        if self.mode == "folder":
                            return self.current
                        if self.selected and self.selected.is_file():
                            return self.selected
                    elif list_rect.collidepoint(event.pos):
                        relative = (event.pos[1] - list_rect.y - 4) // row_height
                        index = self.scroll + relative
                        if 0 <= index < len(self.entries):
                            entry = self.entries[index]
                            if entry == self.selected:
                                if entry.is_dir():
                                    self.current = entry
                                    self.refresh()
                                elif self.mode == "file":
                                    return entry
                            else:
                                self.selected = entry
            clock.tick(60)
