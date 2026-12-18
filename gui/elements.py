import sys
import os
import ttkbootstrap as ttk


def resource_path(relative_path: str):
    base_path = getattr(sys, '_MEIPASS', os.path.abspath('.'))
    return os.path.join(base_path, relative_path)


class ToggleButton(ttk.Button):
    def __init__(self, trigger_command, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.on = False
        self._trigger_command = trigger_command
        self.configure(bootstyle=self._get_bootstyle(self.on), width=3, command=self.toggle)

    def _get_bootstyle(self, on: bool):
        if on: return 'primary'
        else: return 'neutral'

    def _update_view(self):
        self.configure(bootstyle=self._get_bootstyle(self.on))

    def _pressed(self):
        if self._trigger_command: self._trigger_command()

    def toggle(self):
        self.on = not self.on
        self._pressed()
        self._update_view()

    def set(self, on: bool):
        self.on = on
        self._pressed()
        self._update_view()


class GridButton(ToggleButton):
    def __init__(self, row: int, column: int, gd: dict, *args, **kwargs):
        self._gd = gd
        self._row = row
        self._column = column
        self._even = self._column % 8 < 4
        super().__init__(None, *args, **kwargs)

    def _get_bootstyle(self, on: bool):
        if on:
            return 'secondary'
        else:
            if self._even: return 'primary outline'
            else: return 'secondary outline'

    def set_row(self, row: int):
        self._row = row

    def load(self):
        # something
        pass


class WindowWithRows(ttk.Frame):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.columnconfigure(0, weight=1)
        self.__widgets = []

    def __update_grid(self, start: int):
        for i in range(start, len(self.__widgets)):
            self.__widgets[i].grid_forget()
            self.__widgets[i].grid(row=i, column=0, sticky='nwes')

    def insert(self, child, pos: int):
        if pos > len(self.__widgets):
            pos = len(self.__widgets)

        self.__widgets.insert(pos, child)
        self.rowconfigure(pos, weight=1)
        self.__update_grid(pos)

    def add(self, child):
        self.insert(child, len(self.__widgets))

    def remove(self, pos: int):
        self.__widgets[pos].grid_remove()
        self.__widgets.pop(pos)
        self.__update_grid(pos)

    def get(self, pos: int):
        return self.__widgets[pos]

    def __len__(self):
        return len(self.__widgets)

    def __iter__(self):
        return iter(self.__widgets)
