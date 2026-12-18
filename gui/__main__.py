import tkinter as tki
import ttkbootstrap as ttk
from tkinter import filedialog as fd
from tkinter import messagebox as msgbx
from PIL import Image, ImageTk

from gui import song
from gui import pattern_view
from gui import arrangement_view
from gui import elements

import beatmaker_backend


class ControlBar(ttk.Frame):
    def __init__(self, gd: dict, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__gd = gd
        self.rowconfigure(0, weight=0)
        self.columnconfigure(0, weight=0, minsize=30)
        self.columnconfigure(1, weight=0, minsize=30)
        self.columnconfigure(2, weight=1)
        self.columnconfigure(3, weight=0)
        self.columnconfigure(4, weight=0)

        self.__icons = {'play': self.__load_icon('gui/resources/play.png'),
                        'pause': self.__load_icon('gui/resources/pause.png'),
                        'stop': self.__load_icon('gui/resources/stop.png')}

        self.__play_pause_button = elements.ToggleButton(
            self.__play_pause, self, image=self.__icons['play'], bootstyle='neutral')
        self.__play_pause_button.grid(row=0, column=0, sticky='nwes')
        self.__stop_button = ttk.Button(self, image=self.__icons['stop'], command=self.__stop)
        self.__stop_button.grid(row=0, column=1, sticky='nwes')


        self.__tempo_select_var = tki.DoubleVar(value=song.START_TEMPO)
        ttk.Label(master=self, text='Tempo (BPM):').grid(column=3, row=0)
        tempo_spinbox = ttk.Spinbox(master=self, textvariable=self.__tempo_select_var, from_=1, to=999, increment=0.1,
                                    command=self.__tempo_select_changed)
        tempo_spinbox.grid(column=4, row=0)

    def __load_icon(self, relative_path: str):
        return ImageTk.PhotoImage(Image.open(elements.resource_path(relative_path)).resize((15, 15)))

    def __play_pause(self):
        if self.__play_pause_button.on:
            try:
                self.__gd['audio_engine'].update_audio(self.__gd['song'])
            except RuntimeError as e:
                msgbx.showerror('Error', str(e))
                self.__play_pause_button.set(False)
                return

            self.__play_pause_button.configure(image=self.__icons['pause'])
            self.__gd['audio_engine'].play()
        else:
            self.__play_pause_button.configure(image=self.__icons['play'])
            self.__gd['audio_engine'].pause()

    def __stop(self):
        self.__play_pause_button.set(False)
        self.__gd['audio_engine'].stop()
    
    def __tempo_select_changed(self):
        self.__gd['song']['tempo'] = self.__tempo_select_var.get()


class RootWindow(ttk.Window):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__gd = {'app': self,
                     'song': song.Song(),
                     'current_pattern_number': 0,
                     'current_file': '',
                     'audio_engine': beatmaker_backend.realtime.Engine()}

        self.title('Beatmaker')
        self.geometry('800x450')

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=0)
        self.rowconfigure(1, weight=0)
        self.rowconfigure(2, weight=1)

        menubar = ttk.Frame(master=self)
        menubar.columnconfigure(0, weight=0)
        menubar.columnconfigure(1, weight=0)
        menubar.columnconfigure(2, weight=1)
        menubar.columnconfigure(3, weight=0)
        menubar.columnconfigure(4, weight=0)

        file_button = ttk.Menubutton(master=menubar, text='File', bootstyle='ghost')
        file_menu = ttk.Menu(master=menubar)
        file_menu.add_command(label='Open...', command=self.__open)
        file_menu.add_command(label='Save', command=self.__save)
        file_menu.add_command(label='Save As...', command=self.__save_as)
        file_menu.add_command(label='Export Audio...', command=self.__export_audio)
        file_menu.add_separator()
        file_menu.add_command(label='Exit', command=self.destroy)
        file_button.configure(menu=file_menu)
        file_button.grid(column=0, row=0)

        edit_button = ttk.Menubutton(master=menubar, text='Edit', bootstyle='ghost')
        edit_menu = ttk.Menu(master=menubar)
        edit_button.configure(menu=edit_menu)
        edit_button.grid(column=1, row=0)

        menubar.grid(column=0, row=0, sticky='nwes')

        self.controlbar = ControlBar(self.__gd, master=self)
        self.controlbar.grid(column=0, row=1, sticky='nwes')

        self.notebook = ttk.Notebook(master=self)
        self.notebook.rowconfigure(0, weight=1)
        self.notebook.columnconfigure(0, weight=1)

        self.arrangement_frame = arrangement_view.ArrangementFrame(self.__gd, master=self.notebook)
        self.pattern_frame = pattern_view.PatternFrame(self.__gd, master=self.notebook)
        self.notebook.add(self.arrangement_frame, text='Arrangement')
        self.notebook.add(self.pattern_frame, text='Pattern')
        self.notebook.grid(column=0, row=2, sticky='nwes')

    def __open(self):
        fname = fd.askopenfilename()
        if not fname: return

        with open(fname) as fptr:
            try:
                self.__gd['song'] = song.decode_json(fptr.read())
            except song.json.decoder.JSONDecodeError as e:
                msgbx.showerror('Error opening file', 'Wrong file format!\n' + str(e))
                return

            self.arrangement_frame.patterns.init_rows(len(self.__gd['song']['patterns']))
            self.arrangement_frame.set_length_bars(self.__gd['song']['length_bars'])

            self.pattern_frame.samples.init_rows(len(self.__gd['song']['patterns'][0]['sequenced_samples']))
            self.pattern_frame.current_set_length_bars(len(self.__gd['song']['patterns'][0]['sequenced_samples'][0]['sequence'])//16)

        self.__gd['current_file'] = fname
        self.title(f'{fname.split('/')[-1]} - Beatmaker')

    def __save(self):
        if not self.__gd['current_file']:
            msgbx.showinfo('No file opened', 'No file opened')
            return

        with open(self.__gd['current_file'], 'w') as fptr:
            fptr.write(song.encode_json(self.__gd['song']))

        msgbx.showinfo('Saved', f'Saved file "{self.__gd['current_file']}"')

    def __save_as(self):
        fname = fd.asksaveasfilename()
        if not fname: return

        with open(fname, 'w') as fptr:
            fptr.write(song.encode_json(self.__gd['song']))

        self.__gd['current_file'] = fname
        self.title(fname.split('/')[-1])

    def __export_audio(self):
        fname = fd.asksaveasfilename()
        if not fname: return

        try:
            beatmaker_backend.render.write_wav(self.__gd['song'], fname)
            msgbx.showinfo(f'Exported to "{fname}"', f'Exported to "{fname}"')
        except RuntimeError as e:
            msgbx.showerror(str(e), str(e))

    # idk might need this later
    def __get_beat_position(self) -> float:
        return self.__gd['audio_engine'].get_sample_position() / self.__gd['audio_engine'].get_sample_rate() * (self.__gd['song']['tempo']/60)
        

def main():
    ttk.set_global_family("Calibri")
    app = RootWindow(themename='bootstrap-dark')
    app.mainloop()


if __name__ == '__main__':
    main()
