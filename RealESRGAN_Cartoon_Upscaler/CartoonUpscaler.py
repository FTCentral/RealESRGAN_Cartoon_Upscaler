import os
import re
import sys
import json
import shutil
import subprocess
import threading
import queue
import tempfile
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = Path(__file__).resolve().parent
VENDOR_DIR = APP_DIR / '_vendor'
if VENDOR_DIR.is_dir() and str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except Exception:
    TkinterDnD = None
    DND_FILES = None

DEFAULT_ENGINE = APP_DIR / 'engine' / 'realesrgan-ncnn-vulkan.exe'
MODEL_NAME = 'realesr-animevideov3'
VIDEO_EXTS = {'.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v', '.mpg', '.mpeg',
              '.wmv', '.flv', '.ts', '.mts', '.m2ts', '.3gp', '.ogv'}

CODECS = {'H.264 (libx264)': 'libx264', 'H.265 / HEVC (libx265)': 'libx265'}
AUDIO_BITRATES = {'AAC 192 kbps': 192, 'AAC 128 kbps': 128, 'AAC 256 kbps': 256,
                  'AAC 320 kbps': 320, 'No audio': 0}
PRESETS = ['ultrafast', 'superfast', 'veryfast', 'faster', 'fast', 'medium', 'slow', 'slower', 'veryslow']
TILES = ['128', '192', '256', '320', '512', '0']
VFR_CHOICES = ['Average fps (recommended)', 'Max fps']

# Dark palette
BG = '#1e1f22'
SURFACE = '#2b2d31'
FIELD = '#313338'
BORDER = '#42454c'
TEXT = '#e8eaed'
MUTED = '#9aa0a6'
ACCENT = '#3b82f6'
ACCENT_HOVER = '#2563eb'
GOOD = '#4ade80'
ERR = '#f87171'
SELECT = '#2f4f7f'
DISABLED = '#6b6f76'


def hidden_flags():
    return getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def fmt_duration(seconds):
    s = int(max(0, seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f'{h}:{m:02d}:{sec:02d}' if h else f'{m:02d}:{sec:02d}'


def fmt_gb(nbytes):
    return f'{nbytes / (1024 ** 3):.1f} GB'


def parse_rate(rate):
    try:
        rate = str(rate).strip()
        if '/' in rate:
            n, d = rate.split('/', 1)
            n, d = float(n), float(d)
            return n / d if d != 0 else None
        v = float(rate)
        return v if v > 0 else None
    except Exception:
        return None


def unique_output_path(outdir, stem, scale):
    target = outdir / f'{stem}_{scale}x_upscaled.mp4'
    n = 1
    while target.exists():
        target = outdir / f'{stem}_{scale}x_upscaled ({n}).mp4'
        n += 1
    return target


def detect_gpus():
    smi = shutil.which('nvidia-smi')
    gpus = []
    if smi:
        try:
            r = subprocess.run([smi, '--query-gpu=index,name', '--format=csv,noheader'],
                               capture_output=True, text=True, timeout=8,
                               creationflags=hidden_flags(), encoding='utf-8', errors='replace')
            if r.returncode == 0:
                for line in r.stdout.splitlines():
                    if ',' in line:
                        idx, name = line.split(',', 1)
                        idx, name = idx.strip(), name.strip()
                        if idx.isdigit():
                            gpus.append(f'{idx}: {name}')
        except Exception:
            pass
    return gpus


def enable_dark_titlebar(root):
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        if not hwnd:
            hwnd = root.winfo_id()
        val = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (Win11/newer Win10, older Win10)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                break
    except Exception:
        pass


def apply_dark_theme(root):
    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass
    root.configure(bg=BG)
    root.option_add('*TCombobox*Listbox.background', SURFACE)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)
    root.option_add('*TCombobox*Listbox.selectForeground', '#ffffff')

    style.configure('.', background=BG, foreground=TEXT, fieldbackground=FIELD, bordercolor=BORDER,
                    darkcolor=BG, lightcolor=BG, troughcolor=SURFACE, focuscolor=ACCENT,
                    selectbackground=SELECT, selectforeground='#ffffff', insertcolor=TEXT)
    style.configure('TFrame', background=BG)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('Muted.TLabel', background=BG, foreground=MUTED)
    style.configure('Title.TLabel', background=BG, foreground=TEXT, font=('Segoe UI', 18, 'bold'))
    style.configure('Hint.TLabel', background=BG, foreground=MUTED, font=('Segoe UI', 9))
    style.configure('TLabelframe', background=BG, bordercolor=BORDER, relief='solid', borderwidth=1)
    style.configure('TLabelframe.Label', background=BG, foreground=ACCENT, font=('Segoe UI', 10, 'bold'))

    style.configure('TButton', background=SURFACE, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=SURFACE, darkcolor=SURFACE, padding=(12, 6), relief='flat',
                    focusthickness=0, font=('Segoe UI', 10))
    style.map('TButton',
              background=[('disabled', BG), ('pressed', BORDER), ('active', '#3a3d43')],
              foreground=[('disabled', DISABLED)],
              bordercolor=[('disabled', BG)],
              lightcolor=[('active', '#3a3d43'), ('pressed', BORDER)],
              darkcolor=[('active', '#3a3d43'), ('pressed', BORDER)])

    style.configure('Accent.TButton', background=ACCENT, foreground='#ffffff', bordercolor=ACCENT,
                    lightcolor=ACCENT, darkcolor=ACCENT, padding=(16, 8), font=('Segoe UI', 10, 'bold'))
    style.map('Accent.TButton',
              background=[('disabled', '#2c3a52'), ('pressed', ACCENT_HOVER), ('active', ACCENT_HOVER)],
              foreground=[('disabled', DISABLED)],
              bordercolor=[('disabled', '#2c3a52')],
              lightcolor=[('disabled', '#2c3a52'), ('active', ACCENT_HOVER), ('pressed', ACCENT_HOVER)],
              darkcolor=[('disabled', '#2c3a52'), ('active', ACCENT_HOVER), ('pressed', ACCENT_HOVER)])

    style.configure('Danger.TButton', background='#7f1d1d', foreground='#ffffff', bordercolor='#991b1b',
                    lightcolor='#7f1d1d', darkcolor='#7f1d1d', padding=(16, 8), font=('Segoe UI', 10, 'bold'))
    style.map('Danger.TButton',
              background=[('disabled', BG), ('active', '#991b1b')],
              foreground=[('disabled', DISABLED)],
              bordercolor=[('disabled', BG)],
              lightcolor=[('disabled', BG), ('active', '#991b1b')],
              darkcolor=[('disabled', BG), ('active', '#991b1b')])

    style.configure('TEntry', fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=5)
    style.map('TEntry', fieldbackground=[('disabled', SURFACE), ('readonly', SURFACE)],
              foreground=[('disabled', DISABLED)], bordercolor=[('focus', ACCENT), ('disabled', BG)])

    style.configure('TCombobox', fieldbackground=FIELD, background=SURFACE, foreground=TEXT,
                    arrowcolor=TEXT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    padding=5, selectbackground=FIELD, selectforeground=TEXT)
    style.map('TCombobox',
              fieldbackground=[('disabled', SURFACE), ('readonly', FIELD)],
              foreground=[('disabled', DISABLED), ('readonly', TEXT)],
              selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', TEXT)],
              background=[('disabled', BG), ('active', BORDER), ('pressed', BORDER)],
              arrowcolor=[('disabled', DISABLED), ('active', '#ffffff')],
              bordercolor=[('focus', ACCENT), ('disabled', BG)])

    style.configure('TSpinbox', fieldbackground=FIELD, background=SURFACE, foreground=TEXT,
                    arrowcolor=TEXT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    padding=5, insertcolor=TEXT)
    style.map('TSpinbox', fieldbackground=[('disabled', SURFACE)], foreground=[('disabled', DISABLED)],
              arrowcolor=[('disabled', DISABLED)], background=[('active', BORDER)],
              bordercolor=[('focus', ACCENT), ('disabled', BG)])

    style.configure('TRadiobutton', background=BG, foreground=TEXT, indicatorbackground=FIELD,
                    indicatorcolor=ACCENT, padding=4, font=('Segoe UI', 10))
    style.map('TRadiobutton', background=[('active', BG)], foreground=[('disabled', DISABLED)],
              indicatorcolor=[('selected', ACCENT), ('disabled', SURFACE), ('!selected', FIELD)])
    style.configure('TCheckbutton', background=BG, foreground=TEXT, indicatorbackground=FIELD,
                    indicatorcolor=ACCENT, padding=4, font=('Segoe UI', 10))
    style.map('TCheckbutton', background=[('active', BG)], foreground=[('disabled', DISABLED)],
              indicatorcolor=[('selected', ACCENT), ('!selected', FIELD)])

    style.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=SURFACE,
                    bordercolor=SURFACE, lightcolor=ACCENT, darkcolor=ACCENT, thickness=16)

    style.configure('Treeview', background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, rowheight=28,
                    font=('Segoe UI', 10), borderwidth=0)
    style.map('Treeview', background=[('selected', SELECT)], foreground=[('selected', '#ffffff')])
    style.configure('Treeview.Heading', background=FIELD, foreground=MUTED, bordercolor=BORDER,
                    lightcolor=FIELD, darkcolor=FIELD, relief='flat', padding=(6, 6),
                    font=('Segoe UI', 9, 'bold'))
    style.map('Treeview.Heading', background=[('active', BORDER)], foreground=[('active', TEXT)])

    style.configure('Vertical.TScrollbar', background=SURFACE, troughcolor=BG, bordercolor=BG,
                    lightcolor=SURFACE, darkcolor=SURFACE, arrowcolor=TEXT, gripcount=0, arrowsize=14)
    style.map('Vertical.TScrollbar', background=[('active', BORDER), ('pressed', ACCENT)])
    return style


class CancelledError(Exception):
    pass


class UpscalerApp:
    def __init__(self, root):
        self.root = root
        root.title('Real-ESRGAN Cartoon Video Upscaler')
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        win_w = min(1060, max(880, sw - 60))
        win_h = min(810, max(640, sh - 90))
        root.geometry(f'{win_w}x{win_h}')
        root.minsize(min(880, win_w), min(600, win_h))

        self.scale = tk.StringVar(value='4')
        self.tile = tk.StringVar(value='256')
        gpus = detect_gpus()
        self.gpu_choices = ['Auto'] + gpus if gpus else ['Auto', 'GPU 0', 'GPU 1', 'GPU 2']
        self.gpu = tk.StringVar(value='Auto')
        self.crf = tk.StringVar(value='16')
        self.preset = tk.StringVar(value='medium')
        self.codec = tk.StringVar(value='H.264 (libx264)')
        self.audio = tk.StringVar(value='AAC 192 kbps')
        self.vfr = tk.StringVar(value=VFR_CHOICES[0])
        self.output_mode = tk.StringVar(value='beside')
        self.custom_output = tk.StringVar(value='')
        self.status = tk.StringVar(value='Add videos to the queue, then click Start Queue.')
        self.timeinfo = tk.StringVar(value='')

        self.q = queue.Queue()
        self.items = []
        self.by_iid = {}
        self.worker = None
        self.proc = None
        self.cancel_requested = False
        self.running = False
        self.current_iid = None
        self.last_output = None
        self.queue_start = 0.0
        self.log_path = APP_DIR / 'upscaler.log'
        self._closing = False
        self._lock_widgets = []
        self.ask_event = threading.Event()
        self.ask_result = False

        self.dnd_enabled = False
        if TkinterDnD is not None and hasattr(root, 'drop_target_register'):
            try:
                root.drop_target_register(DND_FILES)
                root.dnd_bind('<<Drop>>', self._on_drop)
                self.dnd_enabled = True
            except Exception:
                self.dnd_enabled = False

        self._build()
        self._on_output_mode()
        self._update_dnd_label()
        root.protocol('WM_DELETE_WINDOW', self._on_close)
        self.root.after(150, self._poll)

    # ------------------------------------------------------------------ UI
    def _build(self):
        main = ttk.Frame(self.root, padding=14)
        main.pack(fill='both', expand=True)

        header = ttk.Frame(main)
        header.pack(fill='x')
        ttk.Label(header, text='Real-ESRGAN Cartoon Video Upscaler', style='Title.TLabel').pack(anchor='w')
        ttk.Label(header, text='Local processing  •  2x / 4x upscaling  •  NVIDIA / AMD / Intel Vulkan GPU  •  Queue support',
                  style='Muted.TLabel').pack(anchor='w', pady=(2, 10))

        # Queue
        queue_frame = ttk.LabelFrame(main, text='Video queue', padding=10)
        queue_frame.pack(fill='both', expand=True)
        bar = ttk.Frame(queue_frame)
        bar.pack(fill='x', pady=(0, 8))
        self.add_btn = ttk.Button(bar, text='Add Videos…', command=self._pick_videos)
        self.add_btn.pack(side='left')
        self.remove_btn = ttk.Button(bar, text='Remove Selected', command=self._remove_selected)
        self.remove_btn.pack(side='left', padx=(8, 0))
        self.clear_btn = ttk.Button(bar, text='Clear Completed', command=self._clear_completed)
        self.clear_btn.pack(side='left', padx=(8, 0))
        self.dnd_label = ttk.Label(bar, text='', style='Hint.TLabel')
        self.dnd_label.pack(side='right')

        table = ttk.Frame(queue_frame)
        table.pack(fill='both', expand=True)
        columns = ('file', 'scale', 'status', 'progress', 'time')
        self.tree = ttk.Treeview(table, columns=columns, show='headings', selectmode='extended', height=6)
        headings = {'file': 'Video file', 'scale': 'Scale', 'status': 'Status', 'progress': 'Progress', 'time': 'Time'}
        widths = {'file': 500, 'scale': 60, 'status': 190, 'progress': 80, 'time': 80}
        for col in columns:
            anchor = 'center' if col in ('scale', 'progress', 'time') else 'w'
            self.tree.heading(col, text=headings[col], anchor=anchor)
            self.tree.column(col, width=widths[col], anchor=anchor, stretch=(col == 'file'), minwidth=50)
        vsb = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')
        self.tree.tag_configure('done', foreground=GOOD)
        self.tree.tag_configure('error', foreground=ERR)
        self.tree.tag_configure('running', foreground='#60a5fa')
        self.tree.tag_configure('cancelled', foreground=MUTED)
        self.tree.bind('<Delete>', lambda e: self._remove_selected())

        # Settings
        opts = ttk.LabelFrame(main, text='Upscaling settings', padding=10)
        opts.pack(fill='x', pady=(10, 0))

        r0 = ttk.Frame(opts)
        r0.pack(fill='x')
        ttk.Label(r0, text='Output scale:').pack(side='left')
        for val, text in (('2', '2x'), ('4', '4x')):
            rb = ttk.Radiobutton(r0, text=text, variable=self.scale, value=val, command=self._on_scale_change)
            rb.pack(side='left', padx=(8, 0))
            self._lock_widgets.append((rb, 'normal'))
        ttk.Label(r0, text='Tile size:').pack(side='left', padx=(26, 6))
        self.tile_cb = ttk.Combobox(r0, textvariable=self.tile, values=TILES, width=6, state='readonly')
        self.tile_cb.pack(side='left')
        self._lock_widgets.append((self.tile_cb, 'readonly'))
        ttk.Label(r0, text='GPU:').pack(side='left', padx=(26, 6))
        self.gpu_cb = ttk.Combobox(r0, textvariable=self.gpu, values=self.gpu_choices, width=30, state='readonly')
        self.gpu_cb.pack(side='left')
        self._lock_widgets.append((self.gpu_cb, 'readonly'))
        ttk.Label(opts, text='Tile size 0 = no tiling (uses more VRAM). With 8 GB VRAM start at 256; retry at 128 if Vulkan reports allocation errors.',
                  style='Hint.TLabel').pack(anchor='w', pady=(6, 4))

        r1 = ttk.Frame(opts)
        r1.pack(fill='x')
        ttk.Label(r1, text='Quality (CRF 0–51):').pack(side='left')
        self.crf_sp = ttk.Spinbox(r1, textvariable=self.crf, from_=0, to=51, increment=1, width=5)
        self.crf_sp.pack(side='left', padx=(6, 0))
        self._lock_widgets.append((self.crf_sp, 'normal'))
        ttk.Label(r1, text='Preset:').pack(side='left', padx=(22, 6))
        self.preset_cb = ttk.Combobox(r1, textvariable=self.preset, values=PRESETS, width=10, state='readonly')
        self.preset_cb.pack(side='left')
        self._lock_widgets.append((self.preset_cb, 'readonly'))
        ttk.Label(r1, text='Video codec:').pack(side='left', padx=(22, 6))
        self.codec_cb = ttk.Combobox(r1, textvariable=self.codec, values=list(CODECS), width=19, state='readonly')
        self.codec_cb.pack(side='left')
        self._lock_widgets.append((self.codec_cb, 'readonly'))
        ttk.Label(r1, text='Audio:').pack(side='left', padx=(22, 6))
        self.audio_cb = ttk.Combobox(r1, textvariable=self.audio, values=list(AUDIO_BITRATES), width=13, state='readonly')
        self.audio_cb.pack(side='left')
        self._lock_widgets.append((self.audio_cb, 'readonly'))

        r2 = ttk.Frame(opts)
        r2.pack(fill='x', pady=(8, 0))
        ttk.Label(r2, text='Variable frame rate:').pack(side='left')
        self.vfr_cb = ttk.Combobox(r2, textvariable=self.vfr, values=VFR_CHOICES, width=25, state='readonly')
        self.vfr_cb.pack(side='left', padx=(6, 10))
        self._lock_widgets.append((self.vfr_cb, 'readonly'))
        ttk.Label(r2, text='Used only when the source is VFR. Average fps keeps the original duration; Max fps may drift.',
                  style='Hint.TLabel').pack(side='left')

        # Output folder
        outf = ttk.LabelFrame(main, text='Output folder', padding=10)
        outf.pack(fill='x', pady=(10, 0))
        orow = ttk.Frame(outf)
        orow.pack(fill='x')
        rb_beside = ttk.Radiobutton(orow, text='Beside each source video (Upscaled subfolder)',
                                    variable=self.output_mode, value='beside', command=self._on_output_mode)
        rb_beside.pack(side='left')
        rb_custom = ttk.Radiobutton(orow, text='Custom folder:', variable=self.output_mode,
                                    value='custom', command=self._on_output_mode)
        rb_custom.pack(side='left', padx=(22, 6))
        self._lock_widgets.extend([(rb_beside, 'normal'), (rb_custom, 'normal')])
        self.custom_entry = ttk.Entry(orow, textvariable=self.custom_output)
        self.custom_entry.pack(side='left', fill='x', expand=True, padx=(0, 6))
        self.custom_browse = ttk.Button(orow, text='Browse…', command=self._pick_output)
        self.custom_browse.pack(side='left')

        # Progress + status
        prow = ttk.Frame(main)
        prow.pack(fill='x', pady=(12, 0))
        ttk.Label(prow, textvariable=self.status, style='Muted.TLabel').pack(side='left')
        ttk.Label(prow, textvariable=self.timeinfo, style='Muted.TLabel').pack(side='right')
        self.progress = ttk.Progressbar(main, mode='determinate', maximum=100)
        self.progress.pack(fill='x', pady=(5, 10))

        row = ttk.Frame(main)
        row.pack(fill='x')
        self.start_btn = ttk.Button(row, text='Start Queue', style='Accent.TButton', command=self.start)
        self.start_btn.pack(side='left')
        self.stop_btn = ttk.Button(row, text='Stop', style='Danger.TButton', command=self.cancel, state='disabled')
        self.stop_btn.pack(side='left', padx=8)
        ttk.Button(row, text='Open log', command=self.open_log).pack(side='right', padx=(8, 0))
        ttk.Button(row, text='Open output folder', command=self.open_output).pack(side='right')

        info = ('Each video is split into frames, upscaled on the GPU, then rebuilt as an MP4 with the original audio converted to AAC. '
                '2x/4x multiplies both dimensions; temporary PNG frames need free disk space and are deleted afterwards. '
                'Stop cancels the current video and keeps the rest of the queue pending.')
        ttk.Label(main, text=info, wraplength=1000, style='Hint.TLabel').pack(anchor='w', pady=(10, 0))

    def _update_dnd_label(self):
        if self.dnd_enabled:
            self.dnd_label.config(text='Drag & drop videos or folders here')
        else:
            self.dnd_label.config(text='Drag & drop unavailable — use Add Videos…')

    # ------------------------------------------------------- queue helpers
    def _pick_videos(self):
        if self.running:
            return
        patterns = ' '.join('*' + ext for ext in sorted(VIDEO_EXTS))
        paths = filedialog.askopenfilenames(title='Select video files',
                                            filetypes=[('Video files', patterns), ('All files', '*.*')])
        if paths:
            self._add_paths([Path(p) for p in paths])

    def _on_drop(self, event):
        if self.running:
            return getattr(event, 'action', 'copy')
        paths = []
        try:
            for raw in self.root.tk.splitlist(event.data):
                p = Path(raw)
                if p.is_dir():
                    try:
                        paths.extend(sorted(c for c in p.iterdir() if c.is_file() and c.suffix.lower() in VIDEO_EXTS))
                    except OSError:
                        pass
                elif p.is_file():
                    paths.append(p)
        except Exception:
            pass
        self._add_paths(paths)
        return getattr(event, 'action', 'copy')

    def _add_paths(self, paths):
        added = 0
        skipped = 0
        active = {str(it['path']).lower() for it in self.items if it['status'] in ('Pending', 'Running')}
        for p in paths:
            try:
                p = p.resolve()
            except OSError:
                pass
            if not p.is_file() or p.suffix.lower() not in VIDEO_EXTS:
                skipped += 1
                continue
            key = str(p).lower()
            if key in active:
                skipped += 1
                continue
            active.add(key)
            scale = self.scale.get()
            values = (str(p), f'{scale}x', 'Pending', '0%', '—')
            iid = self.tree.insert('', 'end', values=values)
            item = {'iid': iid, 'path': p, 'scale': scale, 'status': 'Pending',
                    'progress': 0, 'time': '—', 'tag': ''}
            self.items.append(item)
            self.by_iid[iid] = item
            added += 1
        msg = f'Added {added} video(s). Queue: {len(self.items)} item(s).'
        if skipped:
            msg += f' Skipped {skipped} (duplicate, already done, or not a video).'
        self.status.set(msg)

    def _remove_selected(self):
        if self.running:
            return
        for iid in list(self.tree.selection()):
            item = self.by_iid.get(iid)
            if not item or item['status'] == 'Running':
                continue
            self.tree.delete(iid)
            self.by_iid.pop(iid, None)
            self.items = [it for it in self.items if it['iid'] != iid]
        self._refresh_overall()
        self.status.set(f'Queue: {len(self.items)} item(s).')

    def _clear_completed(self):
        if self.running:
            return
        for item in list(self.items):
            if item['tag'] in ('done', 'error', 'cancelled'):
                self.tree.delete(item['iid'])
                self.by_iid.pop(item['iid'], None)
                self.items = [it for it in self.items if it['iid'] != item['iid']]
        self._refresh_overall()
        self.status.set(f'Queue: {len(self.items)} item(s).')

    def _on_scale_change(self):
        sc = self.scale.get()
        for item in self.items:
            if item['status'] == 'Pending':
                item['scale'] = sc
                self.tree.set(item['iid'], 'scale', f'{sc}x')

    def _on_output_mode(self):
        custom = self.output_mode.get() == 'custom'
        if custom and not self.custom_output.get().strip() and self.items:
            self.custom_output.set(str(self.items[0]['path'].parent / 'Upscaled'))
        state = 'normal' if custom and not self.running else 'disabled'
        self.custom_entry.config(state=state)
        self.custom_browse.config(state=state)

    def _pick_output(self):
        p = filedialog.askdirectory(title='Choose output folder')
        if p:
            self.output_mode.set('custom')
            self.custom_output.set(p)
            self._on_output_mode()

    # ---------------------------------------------------------- logging/io
    def _log(self, text):
        try:
            with self.log_path.open('a', encoding='utf-8') as f:
                f.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {text}\n')
        except Exception:
            pass

    def _capture(self, args):
        r = subprocess.run([str(x) for x in args], capture_output=True, text=True, encoding='utf-8',
                           errors='replace', creationflags=hidden_flags())
        if r.returncode != 0:
            detail = (r.stderr or r.stdout or 'Command failed')[-5000:]
            self._log(f'COMMAND FAILED: {args}\n{detail}')
            raise RuntimeError(detail)
        return r.stdout.strip()

    def _terminate(self, proc):
        if proc is None:
            return
        # On Windows, ffmpeg/ffprobe on PATH may be a wrapper (for example a Chocolatey shim)
        # that launches the real executable as a child process. proc.terminate() would only
        # kill the wrapper and leave the real ffmpeg running and writing frames, so kill the
        # entire process tree instead.
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                               capture_output=True, creationflags=hidden_flags(), timeout=20)
            else:
                proc.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except Exception:
                pass

    def _run_media(self, args, label, duration, progress_cb):
        self._log(f'{label}: {subprocess.list2cmdline([str(x) for x in args])}')
        with self.log_path.open('a', encoding='utf-8', errors='replace') as log:
            proc = subprocess.Popen([str(x) for x in args], stdout=subprocess.PIPE, stderr=log,
                                    text=True, encoding='utf-8', errors='replace', creationflags=hidden_flags())
            self.proc = proc
            last_frac = -1.0
            code = 1
            try:
                if proc.stdout is not None:
                    for raw in proc.stdout:
                        if self.cancel_requested:
                            self._terminate(proc)
                            raise CancelledError()
                        line = raw.strip()
                        if line.startswith('out_time_us='):
                            try:
                                us = int(line.split('=', 1)[1])
                            except ValueError:
                                continue
                            if duration and duration > 0 and us >= 0:
                                frac = min(1.0, us / 1_000_000.0 / duration)
                                if frac - last_frac >= 0.002 or frac >= 1.0:
                                    last_frac = frac
                                    try:
                                        progress_cb(frac)
                                    except Exception:
                                        pass
                        elif line == 'progress=end':
                            try:
                                progress_cb(1.0)
                            except Exception:
                                pass
                proc.wait()
                if self.cancel_requested:
                    raise CancelledError()
                code = proc.returncode
            finally:
                self.proc = None
                try:
                    if proc.stdout:
                        proc.stdout.close()
                except Exception:
                    pass
        if code != 0:
            try:
                tail = self.log_path.read_text(encoding='utf-8', errors='replace')[-6000:]
            except Exception:
                tail = 'See upscaler.log for details.'
            raise RuntimeError(f'{label} failed (exit code {code}).\n\nRecent log:\n{tail[-4000:]}')

    # ------------------------------------------------------------- start
    def _gpu_index(self):
        sel = self.gpu.get().strip()
        if not sel or sel == 'Auto':
            return None
        token = sel.split(':', 1)[0].replace('GPU', '').strip()
        return int(token) if token.isdigit() else None

    def _collect_settings(self):
        try:
            crf = int(str(self.crf.get()).strip())
        except ValueError:
            crf = -1
        if crf < 0 or crf > 51:
            messagebox.showerror('Invalid CRF', 'Quality CRF must be a whole number from 0 to 51.', parent=self.root)
            return None
        scale = self.scale.get()
        if scale not in ('2', '4'):
            scale = '4'
        s = {
            'tile': self.tile.get(),
            'gpu': self._gpu_index(),
            'crf': crf,
            'preset': self.preset.get(),
            'codec': CODECS.get(self.codec.get(), 'libx264'),
            'codec_label': self.codec.get(),
            'audio_bitrate': AUDIO_BITRATES.get(self.audio.get(), 192),
            'vfr': 'max' if self.vfr.get() == VFR_CHOICES[1] else 'avg',
            'output_mode': self.output_mode.get(),
            'custom_output': self.custom_output.get().strip().strip('"'),
        }
        return s

    def start(self):
        if self.running:
            return
        if not self.items:
            messagebox.showinfo('Queue empty', 'Add one or more videos first (Add Videos… or drag & drop).', parent=self.root)
            return
        jobs = [it for it in self.items if it['status'] != 'Done' and it['status'] != 'Running']
        if not jobs:
            messagebox.showinfo('Nothing to do', 'All queued videos are already completed. Add more videos or clear the queue.', parent=self.root)
            return

        engine = DEFAULT_ENGINE
        if not engine.is_file():
            messagebox.showerror('Missing Real-ESRGAN', 'Run INSTALL.bat first. The expected engine is in the engine folder inside this application folder.', parent=self.root)
            return
        scales_needed = {it['scale'] for it in jobs}
        missing = []
        for sc in sorted(scales_needed):
            for ext in ('param', 'bin'):
                p = engine.parent / 'models' / f'{MODEL_NAME}-x{sc}.{ext}'
                if not p.is_file():
                    missing.append(p.name)
        if missing:
            messagebox.showerror('Model files missing', 'Missing model file(s):\n' + '\n'.join(missing) +
                                 '\n\nRun INSTALL.bat again to download/verify the portable package.', parent=self.root)
            return
        ffmpeg, ffprobe = shutil.which('ffmpeg'), shutil.which('ffprobe')
        if not ffmpeg or not ffprobe:
            messagebox.showerror('FFmpeg not found', 'Both ffmpeg.exe and ffprobe.exe must be on PATH. Restart this app after changing PATH.', parent=self.root)
            return

        settings = self._collect_settings()
        if settings is None:
            return
        try:
            enc_out = self._capture([ffmpeg, '-hide_banner', '-encoders'])
        except Exception:
            enc_out = ''
        for name in ('libx264', settings['codec']):
            if not re.search(r'^\s*[VAS][\w.]*\s+' + re.escape(name) + r'\s', enc_out, re.M):
                messagebox.showerror('Encoder unavailable', f'This FFmpeg build does not include the "{name}" encoder.\nChoose a different video codec or install a full FFmpeg build.', parent=self.root)
                return

        custom_dir = None
        if settings['output_mode'] == 'custom':
            if not settings['custom_output']:
                messagebox.showerror('Missing output', 'Choose a custom output folder or select "Beside each source video".', parent=self.root)
                return
            custom_dir = Path(settings['custom_output'])
            try:
                custom_dir.mkdir(parents=True, exist_ok=True)
                free = shutil.disk_usage(custom_dir).free
                if free < 2 * 1024 ** 3:
                    if not messagebox.askyesno('Low disk space', 'Less than 2 GB is free in the custom output folder. Continue anyway?', parent=self.root):
                        return
            except Exception as e:
                messagebox.showerror('Output folder error', str(e), parent=self.root)
                return
        settings['custom_dir'] = str(custom_dir) if custom_dir else ''

        # Reset jobs to pending
        for it in jobs:
            it.update({'status': 'Pending', 'progress': 0, 'time': '—', 'tag': ''})
            self._write_row(it)

        self.cancel_requested = False
        self.current_iid = None
        self.queue_start = time.time()
        self.progress['value'] = 0
        self.timeinfo.set('')
        self.status.set(f'Starting queue: {len(jobs)} video(s)…')
        self._set_running(True)
        job_list = [{'iid': it['iid'], 'path': it['path'], 'scale': int(it['scale'])} for it in jobs]
        self.worker = threading.Thread(target=self._work_queue, args=(job_list, dict(settings)), daemon=True)
        self.worker.start()

    def _set_running(self, running):
        self.running = running
        normal = 'disabled' if running else 'normal'
        self.start_btn.config(state=normal)
        self.add_btn.config(state=normal)
        self.remove_btn.config(state=normal)
        self.clear_btn.config(state=normal)
        self.stop_btn.config(state='normal' if running else 'disabled')
        for w, st in self._lock_widgets:
            try:
                w.config(state='disabled' if running else st)
            except tk.TclError:
                pass
        self._on_output_mode()

    # ------------------------------------------------------------ worker
    def _put_item(self, iid, item_start, **kw):
        if 'time' not in kw:
            kw['time'] = fmt_duration(time.time() - item_start)
        self.q.put(('item', iid, kw))

    def _ask_worker(self, msg):
        if self._closing or self.cancel_requested:
            return False
        self.ask_event.clear()
        self.ask_result = False
        self.q.put(('ask', msg))
        self.ask_event.wait()
        return bool(self.ask_result) and not self.cancel_requested

    def _work_queue(self, jobs, settings):
        done = failed = cancelled = 0
        failed_names = []
        for job in jobs:
            if self.cancel_requested:
                break
            self.q.put(('current', job['iid']))
            try:
                self._process_item(job, settings)
                done += 1
            except CancelledError:
                cancelled += 1
                self._log(f'Cancelled: {job["path"]}')
                self.q.put(('item', job['iid'], {'status': 'Cancelled', 'tag': 'cancelled',
                                                 'time': fmt_duration(time.time() - self.queue_start)}))
            except Exception as e:
                failed += 1
                failed_names.append(job['path'].name)
                self._log(f'ERROR [{job["path"]}]: {e}')
                self.q.put(('item', job['iid'], {'status': 'Failed', 'tag': 'error',
                                                 'time': fmt_duration(time.time() - self.queue_start)}))
        remaining = len(jobs) - done - failed - cancelled
        self.q.put(('queue_finished', {'done': done, 'failed': failed, 'cancelled': cancelled,
                                       'remaining': remaining, 'failed_names': failed_names}))

    def _probe_media(self, ffprobe, video, vfr_mode):
        out = self._capture([ffprobe, '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                             'stream=avg_frame_rate,r_frame_rate,width,height,duration:format=duration',
                             '-of', 'json', str(video)])
        try:
            data = json.loads(out)
        except Exception:
            raise RuntimeError('Could not read video information from FFprobe.')
        streams = data.get('streams') or []
        if not streams:
            raise RuntimeError('No readable video stream was found.')
        st = streams[0]
        fmt = data.get('format') or {}
        avg_str = str(st.get('avg_frame_rate') or '').strip()
        r_str = str(st.get('r_frame_rate') or '').strip()
        avg = parse_rate(avg_str)
        r = parse_rate(r_str)
        duration = None
        for src in (fmt.get('duration'), st.get('duration')):
            try:
                v = float(src)
                if v > 0:
                    duration = v
                    break
            except (TypeError, ValueError):
                continue
        vfr_detected = bool(avg and r and abs(avg - r) > 0.01 * max(avg, r))
        if vfr_mode == 'max' and r:
            fps, fps_str = r, r_str
        elif avg:
            fps, fps_str = avg, avg_str
        elif r:
            fps, fps_str = r, r_str
        else:
            raise RuntimeError('Could not determine the video frame rate.')
        if parse_rate(fps_str) is None:
            fps_str = f'{fps:.6f}'
        try:
            w = int(st.get('width') or 0)
            h = int(st.get('height') or 0)
        except (TypeError, ValueError):
            w = h = 0
        return {'fps': fps, 'fps_str': fps_str, 'duration': duration or 0.0, 'vfr': vfr_detected,
                'avg': avg or 0.0, 'max': r or 0.0, 'width': w, 'height': h}

    def _process_item(self, job, s):
        iid = job['iid']
        video = job['path']
        scale = job['scale']
        ffmpeg = shutil.which('ffmpeg')
        ffprobe = shutil.which('ffprobe')
        engine = DEFAULT_ENGINE
        item_start = time.time()
        temp = None
        try:
            self._log('\n' + '=' * 70 + f'\nStarting: {video}\nScale: {scale}x | Tile: {s["tile"]} | GPU: {s["gpu"] if s["gpu"] is not None else "Auto"} | '
                      f'CRF: {s["crf"]} | Preset: {s["preset"]} | Codec: {s["codec"]} | Audio: {s["audio_bitrate"] or "none"} kbps | VFR mode: {s["vfr"]}')
            self._put_item(iid, item_start, status='Probing…', tag='running', progress=0)

            outdir = Path(s['custom_dir']) if s['output_mode'] == 'custom' and s['custom_dir'] else video.parent / 'Upscaled'
            outdir.mkdir(parents=True, exist_ok=True)

            meta = self._probe_media(ffprobe, video, s['vfr'])
            fps_str, duration = meta['fps_str'], meta['duration']
            if meta['vfr']:
                self._log(f'VFR source detected for {video.name} (avg {meta["avg"]:.3f} fps, max {meta["max"]:.3f} fps). '
                          f'Encoding at {parse_rate(fps_str):.3f} fps ({s["vfr"]} mode).')

            temp = Path(tempfile.mkdtemp(prefix='realesrgan_frames_', dir=str(outdir)))
            src, dst = temp / 'input', temp / 'upscaled'
            src.mkdir()
            dst.mkdir()

            # 1) Extract frames (0-8%)
            self._put_item(iid, item_start, status='Extracting frames…', progress=0)
            cin = [ffmpeg, '-hide_banner', '-y', '-progress', 'pipe:1', '-nostats', '-i', str(video),
                   '-map', '0:v:0', '-fps_mode', 'passthrough', str(src / 'frame%08d.png')]
            self._run_media(cin, 'Frame extraction', duration,
                            lambda frac: self._put_item(iid, item_start, progress=int(frac * 8)))
            frames = sum(1 for _ in src.glob('frame*.png'))
            if frames == 0:
                raise RuntimeError('No video frames were extracted. The input may not contain a readable video stream.')

            # Disk-space estimate based on real extracted PNG sizes
            try:
                src_bytes = sum(p.stat().st_size for p in src.glob('frame*.png'))
                need = int(src_bytes * (scale * scale + 1))
                free = shutil.disk_usage(outdir).free
                if free < need:
                    msg = (f'"{video.name}" needs an estimated {fmt_gb(need)} of free disk space for temporary frames, '
                           f'but only {fmt_gb(free)} is free in:\n{outdir}\n\nContinue anyway?')
                    if not self._ask_worker(msg):
                        raise RuntimeError('Not enough free disk space for temporary frames.')
            except OSError:
                pass

            # 2) Upscale (8-90%)
            self._put_item(iid, item_start, status=f'Upscaling 0/{frames:,}', progress=8)
            args = [str(engine), '-i', str(src), '-o', str(dst), '-n', MODEL_NAME, '-s', str(scale),
                    '-t', str(s['tile']), '-f', 'png']
            if s['gpu'] is not None:
                args += ['-g', str(s['gpu'])]
            self._log('Real-ESRGAN command: ' + subprocess.list2cmdline(args))
            with self.log_path.open('a', encoding='utf-8', errors='replace') as log:
                proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, creationflags=hidden_flags())
                self.proc = proc
                try:
                    last_count = 0
                    while proc.poll() is None:
                        if self.cancel_requested:
                            self._terminate(proc)
                            raise CancelledError()
                        while last_count < frames and (dst / f'frame{last_count + 1:08d}.png').is_file():
                            last_count += 1
                        pct = 8 + int(last_count / frames * 82)
                        self._put_item(iid, item_start, status=f'Upscaling {last_count:,}/{frames:,}', progress=pct)
                        time.sleep(0.35)
                    code = proc.returncode
                finally:
                    self.proc = None
            if code != 0:
                tail = self.log_path.read_text(encoding='utf-8', errors='replace')[-5000:]
                raise RuntimeError(f'Real-ESRGAN failed (exit code {code}).\n\nRecent log:\n{tail[-3500:]}')
            while last_count < frames and (dst / f'frame{last_count + 1:08d}.png').is_file():
                last_count += 1
            if last_count != frames:
                raise RuntimeError(f'Expected {frames} upscaled frames, found {last_count}. Check upscaler.log and try tile size 128.')

            # 3) Encode final MP4 (90-100%)
            self._put_item(iid, item_start, status='Encoding final MP4…', progress=90)
            target = unique_output_path(outdir, video.stem, scale)
            part = target.with_name(target.stem + '.part' + target.suffix)
            cmd = [ffmpeg, '-hide_banner', '-y', '-progress', 'pipe:1', '-nostats',
                   '-framerate', fps_str, '-i', str(dst / 'frame%08d.png'),
                   '-i', str(video), '-map', '0:v:0']
            bitrate = s['audio_bitrate']
            if bitrate > 0:
                cmd += ['-map', '1:a?', '-c:a', 'aac', '-b:a', f'{bitrate}k']
            else:
                cmd += ['-an']
            cmd += ['-map_metadata', '1', '-c:v', s['codec'], '-preset', s['preset'],
                    '-crf', str(s['crf']), '-pix_fmt', 'yuv420p']
            if s['codec'] == 'libx265':
                cmd += ['-tag:v', 'hvc1']
            cmd += ['-movflags', '+faststart', str(part)]
            ok = False
            try:
                self._run_media(cmd, 'Final video encoding', duration,
                                lambda frac: self._put_item(iid, item_start, progress=90 + int(frac * 10)))
                if not part.is_file() or part.stat().st_size == 0:
                    raise RuntimeError('FFmpeg reported success but the output file is missing or empty.')
                os.replace(part, target)
                ok = True
            finally:
                if not ok and part.exists():
                    try:
                        part.unlink()
                    except OSError:
                        pass
            self._put_item(iid, item_start, status='Done', progress=100, tag='done')
            self.q.put(('item', iid, {'output': str(target)}))
            self._log(f'Finished successfully: {target} (elapsed {fmt_duration(time.time() - item_start)})')
        finally:
            self.proc = None
            if temp and temp.exists():
                # Give Windows a moment to release file handles after a cancelled process.
                for attempt in range(10):
                    try:
                        shutil.rmtree(temp)
                        break
                    except Exception as e:
                        if attempt == 9:
                            self._log(f'Could not remove temporary frames: {e}')
                        else:
                            time.sleep(0.4)

    # --------------------------------------------------------- UI updates
    def _write_row(self, item):
        self.tree.item(item['iid'], values=(str(item['path']), f"{item['scale']}x", item['status'],
                                           f"{item['progress']}%", item['time']), tags=(item.get('tag', ''),))

    def _update_item(self, iid, changes):
        item = self.by_iid.get(iid)
        if not item:
            return
        output = changes.pop('output', None)
        item.update(changes)
        if item['status'] == 'Done':
            item['progress'] = 100
        self._write_row(item)
        if output:
            self.last_output = output
        self._refresh_overall()

    def _overall(self):
        if not self.items:
            return 0.0
        total = len(self.items)
        acc = 0.0
        for it in self.items:
            if it['status'] == 'Done':
                acc += 100
            elif it.get('tag') == 'running':
                acc += it.get('progress', 0)
        return acc / total

    def _refresh_overall(self):
        overall = self._overall()
        if self.running:
            self.progress['value'] = overall
            cur = self.by_iid.get(self.current_iid)
            if cur:
                pos = self.items.index(cur) + 1
                total = len(self.items)
                elapsed = time.time() - self.queue_start
                frac = overall / 100.0
                eta = fmt_duration(elapsed * (1 - frac) / frac) if frac > 0.03 and elapsed > 2 else '…'
                self.status.set(f'Processing {pos}/{total}: {cur["path"].name} — {cur["status"]}')
                self.timeinfo.set(f'Overall {overall:.0f}%  •  Elapsed {fmt_duration(elapsed)}  •  ETA ~{eta}')
        return overall

    def _poll(self):
        try:
            while True:
                kind, *payload = self.q.get_nowait()
                if kind == 'item':
                    iid, changes = payload
                    self._update_item(iid, changes)
                elif kind == 'current':
                    self.current_iid = payload[0]
                    self._refresh_overall()
                elif kind == 'ask':
                    if self._closing:
                        self.ask_result = False
                    else:
                        self.ask_result = messagebox.askyesno('Low disk space', payload[0], parent=self.root)
                    self.ask_event.set()
                elif kind == 'queue_finished':
                    self._on_queue_finished(payload[0])
        except queue.Empty:
            pass
        if not self._closing or (self.worker is not None and self.worker.is_alive()):
            try:
                self.root.after(150, self._poll)
            except tk.TclError:
                pass

    def _on_queue_finished(self, info):
        self.running = False
        self.current_iid = None
        self._set_running(False)
        overall = self._overall()
        self.progress['value'] = overall
        self.timeinfo.set('')
        done, failed, cancelled, remaining = info['done'], info['failed'], info['cancelled'], info['remaining']
        parts = []
        if done:
            parts.append(f'{done} completed')
        if failed:
            parts.append(f'{failed} failed')
        if cancelled:
            parts.append(f'{cancelled} cancelled')
        if remaining:
            parts.append(f'{remaining} still pending')
        summary = 'Queue finished: ' + (', '.join(parts) if parts else 'nothing to do') + '.'
        self.status.set(summary)
        if self._closing:
            return
        if failed:
            names = info.get('failed_names', [])
            extra = '\n'.join(names[:10]) + ('\n…' if len(names) > 10 else '')
            messagebox.showwarning('Queue finished with errors', summary + '\n\n' + extra + '\n\nSee upscaler.log for details.', parent=self.root)
        elif done or cancelled:
            messagebox.showinfo('Queue finished', summary, parent=self.root)

    def cancel(self):
        if not self.running:
            return
        self.cancel_requested = True
        self.stop_btn.config(state='disabled')
        self.status.set('Stopping current video… (remaining videos stay pending)')

    def _on_close(self):
        if self.running and self.worker and self.worker.is_alive():
            if not messagebox.askyesno('Exit', 'A video is still being processed. Stop it and exit?', parent=self.root):
                return
            self._closing = True
            self.cancel_requested = True
            self.ask_result = False
            self.ask_event.set()
            p = self.proc
            if p is not None:
                self._terminate(p)
            self.root.after(250, self._wait_then_close)
        else:
            self._closing = True
            self.root.destroy()

    def _wait_then_close(self):
        if self.worker and self.worker.is_alive():
            self.root.after(200, self._wait_then_close)
        else:
            self.root.destroy()

    def open_output(self):
        candidates = []
        if self.last_output:
            candidates.append(Path(self.last_output).parent)
        if self.output_mode.get() == 'custom' and self.custom_output.get().strip():
            candidates.append(Path(self.custom_output.get().strip().strip('"')))
        for it in self.items:
            candidates.append(it['path'].parent / 'Upscaled')
        for p in candidates:
            if p.is_dir():
                os.startfile(str(p))
                return
        messagebox.showinfo('Output folder', 'No output folder exists yet. Process a video first.', parent=self.root)

    def open_log(self):
        if self.log_path.exists():
            os.startfile(str(self.log_path))
        else:
            messagebox.showinfo('Log', 'No log has been created yet.', parent=self.root)


if __name__ == '__main__':
    root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    apply_dark_theme(root)
    UpscalerApp(root)
    enable_dark_titlebar(root)
    root.mainloop()
