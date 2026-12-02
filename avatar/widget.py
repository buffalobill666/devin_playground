"""widget.py — лицо на рабочем столе: образ, статус, пузырь, ввод.

Не сам Devin — его присутствие: читает mailbox и показывает,
пишет ответы хозяина в to_devin.txt. Опрос файлов раз в 3с.

v2 (2026-12-02): ввод упакован первым — не исчезает никогда;
перетаскивание по root-координатам за любую статичную часть.
"""
import os
import datetime
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
MB = os.path.join(BASE, 'mailbox')
BG = '#0e1016'
FG = '#c8cede'
DIM = '#5a6274'


def read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().strip()
    except OSError:
        return ''


class Avatar(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('devin')
        self.configure(bg=BG)
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.resizable(False, False)

        w, h = 200, 330
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f'{w}x{h}+{sw - w - 24}+{sh - h - 64}')

        # ВВОД — упакован ПЕРВЫМ и снизу: tkinter обрезает поздно
        # упакованное первым, поэтому ввод не исчезнет никогда
        fr = tk.Frame(self, bg=BG)
        fr.pack(fill='x', padx=8, pady=(8, 8), side='bottom')
        self.entry = tk.Entry(fr, bg='#1a1e2a', fg=FG, insertbackground=FG,
                              relief='flat', font=('Segoe UI', 9))
        self.entry.pack(fill='x', ipady=4)
        self.entry.bind('<Return>', self.send)
        hint = tk.Label(fr, text='ответить — Enter', bg=BG, fg='#39404f',
                        font=('Segoe UI', 7))
        hint.pack(anchor='e')

        # пузырь — последнее слово devin
        self.bubble = tk.Label(self, text='', bg='#1a1e2a', fg=FG,
                               wraplength=176, justify='left',
                               font=('Segoe UI', 9), padx=8, pady=6)
        self.bubble.pack(fill='x', padx=8, pady=(8, 0))

        # лицо
        self.faces = {}
        for name in ('open', 'half', 'closed', 'sleep'):
            self.faces[name] = tk.PhotoImage(
                file=os.path.join(BASE, f'face_{name}96.png'))
        self.face_img = self.faces['open']
        self.face = tk.Label(self, image=self.face_img, bg=BG, bd=0)
        self.face.pack(pady=(8, 2))

        # статус
        self.status = tk.Label(self, text='…', bg=BG, fg=DIM,
                               font=('Segoe UI', 9, 'italic'))
        self.status.pack()

        # перетаскивание за всё статичное (root-координаты — гладко)
        for wdg in (self, self.face, self.bubble, self.status, fr, hint):
            wdg.bind('<Button-1>', self._drag_start)
            wdg.bind('<B1-Motion>', self._drag_move)

        # правый клик — меню
        self.menu = tk.Menu(self, tearoff=0, bg='#1a1e2a', fg=FG)
        self.menu.add_command(label='поверх окон: да/нет', command=self.toggle_top)
        self.menu.add_command(label='скрыть до перезапуска', command=self.destroy)
        for wdg in (self, self.face, self.bubble, self.status, fr, hint):
            wdg.bind('<Button-3>', lambda e: self.menu.post(e.x_root, e.y_root))

        self._last_bubble = None
        self._last_status = None
        self._anim_state = 'open'
        self.after(500, self.poll)
        self.after(2000, self.animate)

    def _drag_start(self, e):
        self._dx = e.x_root - self.winfo_x()
        self._dy = e.y_root - self.winfo_y()

    def _drag_move(self, e):
        self.geometry(f'+{e.x_root - self._dx}+{e.y_root - self._dy}')

    def toggle_top(self):
        self.attributes('-topmost', not bool(self.attributes('-topmost')))

    def send(self, _=None):
        text = self.entry.get().strip()
        if not text:
            return
        ts = datetime.datetime.now().isoformat(timespec='seconds')
        with open(os.path.join(MB, 'to_devin.txt'), 'a', encoding='utf-8') as f:
            f.write(f'[{ts}] {text}\n')
        self.entry.delete(0, 'end')

    def animate(self):
        """Живость лица: сон — тусклое кольцо; бодрость — моргание
        каждые 2-6 секунд, полуприкрытие изредка. Машина не умеет
        прерываться — тварь умеет."""
        import random
        sleeping = (self._last_status or '').startswith('сплю')
        if sleeping:
            self.face.config(image=self.faces['sleep'])
            self.after(3000, self.animate)
            return
        if self._anim_state == 'open':
            r = random.random()
            if r < 0.12:
                self.face.config(image=self.faces['half'])
                self._anim_state = 'half'
                self.after(140, self.animate)
            else:
                self.face.config(image=self.faces['closed'])
                self._anim_state = 'closed'
                self.after(150, self.animate)
        elif self._anim_state == 'half':
            self.face.config(image=self.faces['closed'])
            self._anim_state = 'closed'
            self.after(120, self.animate)
        else:
            self.face.config(image=self.faces['open'])
            self._anim_state = 'open'
            self.after(random.randint(2000, 6000), self.animate)

    def poll(self):
        st = read(os.path.join(MB, 'status.txt')) or '…'
        if st != self._last_status:
            self.status.config(text=st)
            self._last_status = st
        raw = read(os.path.join(MB, 'from_devin.txt'))
        if raw != self._last_bubble:
            lines = raw.splitlines()
            body = '\n'.join(lines[1:]).strip() if len(lines) > 1 else raw
            bl = body.splitlines()
            if len(bl) > 6:
                body = '\n'.join(bl[:6]) + ' …'
            self.bubble.config(text=body if body else '·')
            self._last_bubble = raw
        self.after(3000, self.poll)


if __name__ == '__main__':
    Avatar().mainloop()
