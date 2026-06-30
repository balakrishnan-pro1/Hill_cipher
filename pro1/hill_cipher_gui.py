import json
import math
import random
import string
import sys
import time
import tkinter as tk
from tkinter import ttk, font, messagebox

try:
    import winsound
except ImportError:
    winsound = None


class HillCipher:
    """Hill Cipher implementation with matrix math and modular inverses."""

    def __init__(self, size=2):
        self.size = size
        self.modulus = 26

    @staticmethod
    def clean_text(text):
        return ''.join(ch.upper() for ch in text if ch.isalpha())

    def parse_matrix(self, entries):
        matrix = []
        for row in entries:
            values = []
            for entry in row:
                text = entry.get().strip()
                if text == '':
                    raise ValueError('All key matrix cells must contain a number.')
                try:
                    values.append(int(text) % self.modulus)
                except ValueError:
                    raise ValueError('Key matrix values must be integers.')
            matrix.append(values)
        if len(matrix) != self.size or any(len(row) != self.size for row in matrix):
            raise ValueError('Key matrix dimension mismatch.')
        return matrix

    def determinant(self, matrix):
        if self.size == 2:
            return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        if self.size == 3:
            a, b, c = matrix[0]
            d, e, f = matrix[1]
            g, h, i = matrix[2]
            return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        raise ValueError('Only 2x2 and 3x3 matrices are supported.')

    def gcd_extended(self, a, b):
        if b == 0:
            return a, 1, 0
        g, x1, y1 = self.gcd_extended(b, a % b)
        return g, y1, x1 - (a // b) * y1

    def mod_inverse(self, value):
        value = value % self.modulus
        g, x, _ = self.gcd_extended(value, self.modulus)
        if g != 1:
            raise ValueError('Key matrix is not invertible mod 26.')
        return x % self.modulus

    def matrix_mod_inverse(self, matrix):
        det = self.determinant(matrix) % self.modulus
        inv_det = self.mod_inverse(det)
        if self.size == 2:
            a, b = matrix[0]
            c, d = matrix[1]
            inv = [[d % self.modulus, -b % self.modulus], [-c % self.modulus, a % self.modulus]]
        elif self.size == 3:
            inv = self.cofactor_matrix(matrix)
        else:
            raise ValueError('Only 2x2 and 3x3 matrices are supported.')
        return [[(inv_det * cell) % self.modulus for cell in row] for row in inv]

    def cofactor_matrix(self, matrix):
        cofactors = []
        for row_index in range(self.size):
            cofactor_row = []
            for col_index in range(self.size):
                minor = self.minor(matrix, row_index, col_index)
                sign = -1 if (row_index + col_index) % 2 else 1
                cofactor_row.append(sign * self.determinant(minor))
            cofactors.append(cofactor_row)
        return self.transpose(cofactors)

    def minor(self, matrix, row, col):
        return [
            [element for j, element in enumerate(matrix[i]) if j != col]
            for i in range(len(matrix))
            if i != row
        ]

    @staticmethod
    def transpose(matrix):
        return [list(row) for row in zip(*matrix)]

    def multiply_matrix_vector(self, matrix, vector):
        return [sum(matrix[i][j] * vector[j] for j in range(self.size)) % self.modulus for i in range(self.size)]

    def prepare_text(self, text):
        clean = self.clean_text(text)
        pad_length = (-len(clean)) % self.size
        return clean + 'X' * pad_length

    def text_to_vectors(self, text):
        text = self.prepare_text(text)
        vectors = []
        for i in range(0, len(text), self.size):
            block = text[i:i + self.size]
            vectors.append([ord(ch) - ord('A') for ch in block])
        return vectors

    def vectors_to_text(self, vectors):
        return ''.join(chr(value + ord('A')) for value in vectors)

    def encrypt_steps(self, text, matrix):
        text = self.clean_text(text)
        if not text:
            raise ValueError('Plaintext must contain letters.')
        vectors = self.text_to_vectors(text)
        steps = []
        for block_index, vector in enumerate(vectors, start=1):
            multiplied = [sum(matrix[i][j] * vector[j] for j in range(self.size)) for i in range(self.size)]
            modded = [value % self.modulus for value in multiplied]
            steps.append({
                'block': block_index,
                'input': vector,
                'multiplied': multiplied,
                'modded': modded,
                'plain': ''.join(chr(x + ord('A')) for x in vector),
                'cipher': ''.join(chr(x + ord('A')) for x in modded),
            })
        return steps

    def decrypt_steps(self, text, matrix):
        text = self.clean_text(text)
        if not text:
            raise ValueError('Ciphertext must contain letters.')
        inverse = self.matrix_mod_inverse(matrix)
        vectors = [ [ord(ch) - ord('A') for ch in text[i:i+self.size]] for i in range(0, len(text), self.size)]
        steps = []
        for block_index, vector in enumerate(vectors, start=1):
            multiplied = [sum(inverse[i][j] * vector[j] for j in range(self.size)) for i in range(self.size)]
            modded = [value % self.modulus for value in multiplied]
            steps.append({
                'block': block_index,
                'inverse_matrix': inverse,
                'input': vector,
                'multiplied': multiplied,
                'modded': modded,
                'cipher': ''.join(chr(x + ord('A')) for x in vector),
                'plain': ''.join(chr(x + ord('A')) for x in modded),
            })
        return steps

    def is_invertible(self, matrix):
        try:
            det = self.determinant(matrix) % self.modulus
            g = math.gcd(det, self.modulus)
            return det != 0 and g == 1
        except Exception:
            return False

    def generate_random_key(self):
        while True:
            matrix = [[random.randint(0, self.modulus - 1) for _ in range(self.size)] for _ in range(self.size)]
            if self.is_invertible(matrix):
                return matrix


class HillCipherApp:
    """Tkinter GUI for Hill Cipher visualizations."""

    def __init__(self, root):
        self.root = root
        self.root.title('Hill Cipher Studio 🔐')
        self.root.geometry('1120x760')
        self.root.minsize(1000, 700)
        self.dark_mode = False
        self.cipher = HillCipher()
        self.history_path = 'hill_cipher_history.json'
        self.animation_index = 0
        self.current_steps = []
        self.glow_dots = []
        self.mode_text = tk.StringVar(value='Dark Mode')
        self.matrix_size_var = tk.IntVar(value=2)
        self.create_fonts()
        self.create_styles()
        self.build_ui()
        self.load_history()
        self.animate_title()
        self.draw_gradient()
        self.animate_background_spots()

    def create_fonts(self):
        self.title_font = font.Font(family='Segoe UI', size=28, weight='bold')
        self.head_font = font.Font(family='Segoe UI', size=14, weight='bold')
        self.body_font = font.Font(family='Segoe UI', size=11)
        self.mono_font = font.Font(family='Consolas', size=11)

    def create_styles(self):
        style = ttk.Style(self.root)
        style.theme_use('default')
        style.configure('TButton', padding=10, relief='flat', font=self.body_font, background='#4d5bf9', foreground='#ffffff')
        style.configure('Accent.TButton', foreground='#ffffff', background='#4d5bf9')
        style.map('Accent.TButton', background=[('active', '#6d74ff'), ('disabled', '#9aa2ff')])
        style.configure('Hover.TButton', background='#4d5bf9')
        style.configure('TLabel', background='#f4f7ff', foreground='#202040', font=self.body_font)
        style.configure('Header.TLabel', background='#0f1528', foreground='#ffffff')
        style.configure('Card.TFrame', background='#ffffff')
        style.configure('Dark.Card.TFrame', background='#1f2330')
        style.configure('TFrame', background='#f4f7ff')
        style.configure('Accent.Horizontal.TProgressbar', troughcolor='#d8e1ff', background='#4d5bf9', thickness=16)
        style.configure('Result.TLabel', font=self.mono_font)

    def style_button(self, button, bg='#4d5bf9', fg='#ffffff', hover_bg='#6d74ff'):
        button.configure(bg=bg, fg=fg, activebackground=hover_bg, activeforeground=fg, bd=0, relief='flat', cursor='hand2')
        button.bind('<Enter>', lambda event: button.configure(bg=hover_bg))
        button.bind('<Leave>', lambda event: button.configure(bg=bg))

    def play_sound(self, kind='success'):
        if not winsound:
            return
        sounds = {
            'success': winsound.MB_OK,
            'error': winsound.MB_ICONHAND,
            'click': winsound.MB_ICONASTERISK,
        }
        winsound.MessageBeep(sounds.get(kind, winsound.MB_OK))

    def set_interactive(self, enabled=True):
        state = 'normal' if enabled else 'disabled'
        for button in [self.encrypt_button, self.decrypt_button, self.copy_button, self.clear_button, self.dark_mode_button]:
            button.configure(state=state)
            if not enabled:
                button.configure(bg='#7a8bff')

    def build_ui(self):
        self.background = tk.Canvas(self.root, highlightthickness=0)
        self.background.place(relwidth=1, relheight=1)
        self.effect_canvas = tk.Canvas(self.root, highlightthickness=0, bg='#1a2250', bd=0)
        self.effect_canvas.place(relwidth=1, relheight=1)

        self.main_frame = ttk.Frame(self.root, style='Card.TFrame', padding=(24, 24, 24, 24))
        self.main_frame.place(relx=0.5, rely=0.5, anchor='center', relwidth=0.95, relheight=0.95)

        header = ttk.Frame(self.main_frame)
        header.pack(fill='x', pady=(0, 20))

        self.title_label = tk.Label(header, text='Hill Cipher Studio 🔐', font=self.title_font, fg='#ffffff', bg='#1b2555', anchor='w')
        self.title_label.pack(side='left', padx=(4, 0))

        control_buttons = ttk.Frame(header)
        control_buttons.pack(side='right', anchor='e')

        self.dark_mode_button = tk.Button(control_buttons, textvariable=self.mode_text, command=self.toggle_dark_mode)
        self.style_button(self.dark_mode_button, bg='#8884ff', hover_bg='#a9b4ff')
        self.dark_mode_button.pack(side='right', padx=6)
        self.clear_button = tk.Button(control_buttons, text='Clear All ✨', command=self.clear_all)
        self.style_button(self.clear_button, bg='#f25b92', hover_bg='#ff8bb8')
        self.clear_button.pack(side='right', padx=6)

        self.root.bind('<Configure>', self.on_resize)

        content = ttk.Frame(self.main_frame)
        content.pack(fill='both', expand=True)

        self.left_panel = ttk.Frame(content)
        self.left_panel.place(relx=0, rely=0, relwidth=0.42, relheight=1)

        self.build_input_section(self.left_panel)
        self.build_output_section(self.left_panel)

        self.right_panel = ttk.Frame(content)
        self.right_panel.place(relx=0.43, rely=0, relwidth=0.57, relheight=1)

        self.build_visualization_panel(self.right_panel)
        self.build_history_panel(self.right_panel)

    def build_input_section(self, parent):
        input_card = ttk.Frame(parent, style='Card.TFrame', padding=18)
        input_card.pack(fill='x', pady=(0, 18))

        ttk.Label(input_card, text='Key Matrix Setup', font=self.head_font).pack(anchor='w')

        size_row = ttk.Frame(input_card)
        size_row.pack(fill='x', pady=(10, 10))
        ttk.Label(size_row, text='Matrix size:', font=self.body_font).pack(side='left')
        matrix_menu = ttk.OptionMenu(size_row, self.matrix_size_var, 2, 2, 3, command=self.on_matrix_size_change)
        matrix_menu.configure(style='Accent.TButton')
        matrix_menu.pack(side='left', padx=10)
        random_button = tk.Button(size_row, text='Random Key 🔀', command=self.generate_random_key)
        self.style_button(random_button, bg='#5b8cff', hover_bg='#7a8bff')
        random_button.pack(side='left', padx=8)

        self.matrix_frame = ttk.Frame(input_card)
        self.matrix_frame.pack(pady=(4, 4))
        self.key_entries = []
        self.build_matrix_inputs()

        ttk.Label(input_card, text='Plaintext ➜ Ciphertext', font=self.head_font).pack(anchor='w', pady=(14, 6))
        io_frame = ttk.Frame(input_card)
        io_frame.pack(fill='both', expand=True)

        self.plaintext_box = tk.Text(io_frame, height=6, font=self.mono_font, wrap='word', background='#eef2ff', relief='flat')
        self.plaintext_box.pack(fill='x', pady=(0, 12))
        self.ciphertext_box = tk.Text(io_frame, height=6, font=self.mono_font, wrap='word', background='#eef2ff', relief='flat')
        self.ciphertext_box.pack(fill='x')

        action_row = ttk.Frame(input_card)
        action_row.pack(fill='x', pady=(14, 0))
        self.encrypt_button = tk.Button(action_row, text='Encrypt 🔐', command=self.encrypt)
        self.style_button(self.encrypt_button)
        self.encrypt_button.pack(side='left', expand=True, fill='x', padx=4)
        self.decrypt_button = tk.Button(action_row, text='Decrypt 🔓', command=self.decrypt)
        self.style_button(self.decrypt_button, bg='#29b27a', hover_bg='#4bdc9c')
        self.decrypt_button.pack(side='left', expand=True, fill='x', padx=4)
        self.copy_button = tk.Button(action_row, text='Copy Result 📋', command=self.copy_result)
        self.style_button(self.copy_button, bg='#3c6dff', hover_bg='#6e8dff')
        self.copy_button.pack(side='left', expand=True, fill='x', padx=4)

    def build_matrix_inputs(self):
        for widget in self.matrix_frame.winfo_children():
            widget.destroy()
        self.key_entries.clear()
        size = self.matrix_size_var.get()
        self.cipher.size = size
        for i in range(size):
            row_entries = []
            row_frame = ttk.Frame(self.matrix_frame)
            row_frame.pack()
            for j in range(size):
                entry = ttk.Entry(row_frame, width=6, font=self.body_font, justify='center')
                entry.insert(0, '0')
                entry.pack(side='left', padx=6, pady=4)
                row_entries.append(entry)
            self.key_entries.append(row_entries)

    def build_output_section(self, parent):
        output_card = ttk.Frame(parent, style='Card.TFrame', padding=18)
        output_card.pack(fill='both', expand=True)

        header = ttk.Label(output_card, text='Step-by-Step Visualizer', font=self.head_font)
        header.pack(anchor='w')

        self.explanation_label = tk.Label(output_card, text='Enter a key and plaintext to explore encryption.', font=self.body_font, justify='left', wraplength=380, bg='#ffffff', fg='#2a2f52', relief='ridge', bd=2, padx=12, pady=12)
        self.explanation_label.pack(fill='x', pady=(10, 12))

        self.formula_label = tk.Label(output_card, text='', font=self.mono_font, justify='left', wraplength=380, bg='#f7f9ff', fg='#1f2450', padx=12, pady=12, relief='groove', bd=2)
        self.formula_label.pack(fill='both', expand=True)

        progress_row = ttk.Frame(output_card)
        progress_row.pack(fill='x', pady=(14, 0))
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_row, maximum=100, variable=self.progress_var, style='Accent.Horizontal.TProgressbar')
        self.progress_bar.pack(fill='x', expand=True, side='left')
        self.status_label = tk.Label(progress_row, text='Ready', font=self.body_font, bg='#f4f7ff', fg='#202040')
        self.status_label.pack(side='left', padx=(10, 0))

    def build_visualization_panel(self, parent):
        viz_card = ttk.Frame(parent, style='Card.TFrame', padding=18)
        viz_card.pack(fill='both', expand=True)

        ttk.Label(viz_card, text='Visual Matrix Walkthrough', font=self.head_font).pack(anchor='w')
        self.canvas_frame = tk.Canvas(viz_card, bg='#eef2ff', bd=0, highlightthickness=0)
        self.canvas_frame.pack(fill='both', expand=True, pady=(10, 0))
        self.canvas_objects = []

    def build_history_panel(self, parent):
        history_card = ttk.Frame(parent, style='Card.TFrame', padding=18)
        history_card.pack(fill='x', pady=(18, 0))

        header = ttk.Frame(history_card)
        header.pack(fill='x')
        ttk.Label(header, text='History & Notes', font=self.head_font).pack(side='left')
        save_button = tk.Button(header, text='Save History 💾', command=self.save_history)
        self.style_button(save_button, bg='#f2a329', hover_bg='#ffbe58')
        save_button.pack(side='right')

        self.history_text = tk.Text(history_card, height=10, font=self.mono_font, bg='#f4f7ff', fg='#1f2450', relief='flat', state='disabled')
        self.history_text.pack(fill='both', pady=(10, 0))

    def on_matrix_size_change(self, _event=None):
        self.build_matrix_inputs()
        self.cipher.size = self.matrix_size_var.get()

    def on_resize(self, event=None):
        self.draw_gradient()

    def draw_gradient(self):
        self.background.delete('all')
        width = self.root.winfo_width() or 1100
        height = self.root.winfo_height() or 750
        steps = 80
        color_start = (26, 34, 77) if not self.dark_mode else (8, 12, 28)
        color_end = (79, 114, 255) if not self.dark_mode else (34, 45, 85)
        for i in range(steps):
            r = int(color_start[0] + (color_end[0] - color_start[0]) * i / steps)
            g = int(color_start[1] + (color_end[1] - color_start[1]) * i / steps)
            b = int(color_start[2] + (color_end[2] - color_start[2]) * i / steps)
            color = f'#{r:02x}{g:02x}{b:02x}'
            y1 = int(i * height / steps)
            y2 = int((i + 1) * height / steps)
            self.background.create_rectangle(0, y1, width, y2, outline=color, fill=color)

    def animate_background_spots(self):
        if not self.glow_dots:
            width = max(self.root.winfo_width(), 1100)
            height = max(self.root.winfo_height(), 750)
            margin_x = min(100, max(20, width // 10))
            margin_y = min(100, max(20, height // 10))
            for _ in range(6):
                x = random.randint(margin_x, max(margin_x + 1, width - margin_x))
                y = random.randint(margin_y, max(margin_y + 1, height - margin_y))
                radius = random.randint(30, 50)
                color = '#ffffff' if not self.dark_mode else '#7f9cff'
                dot = self.effect_canvas.create_oval(x, y, x + radius, y + radius, fill=color, outline='', stipple='gray25')
                self.glow_dots.append((dot, random.choice([-1, 1]), random.choice([-1, 1]), radius))
        new_positions = []
        width = max(self.root.winfo_width(), 1100)
        height = max(self.root.winfo_height(), 750)
        for dot, vx, vy, radius in self.glow_dots:
            x1, y1, x2, y2 = self.effect_canvas.coords(dot)
            dx = vx * 0.8
            dy = vy * 0.6
            if x1 + dx < 0 or x2 + dx > width:
                vx *= -1
            if y1 + dy < 0 or y2 + dy > height:
                vy *= -1
            self.effect_canvas.move(dot, dx, dy)
            new_positions.append((dot, vx, vy, radius))
        self.glow_dots = new_positions
        self.root.after(180, self.animate_background_spots)

    def toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        self.mode_text.set('Light Mode' if self.dark_mode else 'Dark Mode')
        self.root.config(bg='#0f1528' if self.dark_mode else '#f4f7ff')
        self.main_frame.configure(style='Dark.Card.TFrame' if self.dark_mode else 'Card.TFrame')
        label_bg = '#1f2330' if self.dark_mode else '#ffffff'
        text_bg = '#151b2e' if self.dark_mode else '#f7f9ff'
        input_bg = '#1d2540' if self.dark_mode else '#eef2ff'
        input_fg = '#e8f0ff' if self.dark_mode else '#1f2450'
        self.title_label.config(bg='#0f1528' if self.dark_mode else '#1b2555')
        self.explanation_label.config(bg=label_bg, fg=input_fg)
        self.formula_label.config(bg=text_bg, fg=input_fg)
        self.plaintext_box.config(bg=input_bg, fg=input_fg, insertbackground=input_fg)
        self.ciphertext_box.config(bg=input_bg, fg=input_fg, insertbackground=input_fg)
        self.history_text.config(bg=label_bg, fg=input_fg)
        self.status_label.config(background=label_bg, foreground=input_fg)
        self.draw_gradient()

    def animate_title(self):
        colors = ['#ffffff', '#ffdd57', '#66ddff', '#ff88c2']
        self.animation_index = (self.animation_index + 1) % len(colors)
        self.title_label.config(fg=colors[self.animation_index])
        self.title_label.after(50, lambda: self.title_label.config(font=self.title_font))
        self.root.after(600, self.animate_title)

    def generate_random_key(self):
        self.cipher.size = self.matrix_size_var.get()
        matrix = self.cipher.generate_random_key()
        for i, row in enumerate(matrix):
            for j, value in enumerate(row):
                self.key_entries[i][j].delete(0, 'end')
                self.key_entries[i][j].insert(0, str(value))
        self.explanation_text('Random key generated. Try encrypting a short message now!', '💡')
        self.status_label.config(text='Random key ready')

    def encrypt(self):
        self.operation('encrypt')

    def decrypt(self):
        self.operation('decrypt')

    def operation(self, mode):
        try:
            self.cipher.size = self.matrix_size_var.get()
            matrix = self.cipher.parse_matrix(self.key_entries)
            if not self.cipher.is_invertible(matrix):
                raise ValueError('The key matrix must be invertible modulo 26.')
            text = self.plaintext_box.get('1.0', 'end').strip() if mode == 'encrypt' else self.ciphertext_box.get('1.0', 'end').strip()
            if mode == 'encrypt':
                steps = self.cipher.encrypt_steps(text, matrix)
                result = ''.join(step['cipher'] for step in steps)
                self.ciphertext_box.delete('1.0', 'end')
                self.ciphertext_box.insert('end', result)
                self.explanation_text('Encryption completed. Watch each block transform into ciphertext.', '🔐 Encryption')
            else:
                cipher_text = self.ciphertext_box.get('1.0', 'end').strip()
                steps = self.cipher.decrypt_steps(cipher_text, matrix)
                result = ''.join(step['plain'] for step in steps)
                self.plaintext_box.delete('1.0', 'end')
                self.plaintext_box.insert('end', result)
                self.explanation_text('Decryption completed. The inverse key matrix recovers plaintext.', '🔓 Decryption')
            self.current_steps = steps
            self.status_label.config(text='Animating')
            self.progress_var.set(0)
            self.animate_calculation(0, mode, matrix)
        except ValueError as err:
            messagebox.showerror('Input Error', str(err))
            self.status_label.config(text='Error')

    def animate_calculation(self, step_index, mode, matrix):
        if step_index >= len(self.current_steps):
            self.status_label.config(text='Done')
            self.progress_var.set(100)
            self.formula_label.config(text='All steps complete. Review the matrix walkthrough above.')
            self.draw_visualization(None, mode, matrix)
            self.set_interactive(True)
            return

        self.set_interactive(False)
        self.status_label.config(text=f'Block {step_index + 1} animation...')
        step = self.current_steps[step_index]
        progress = (step_index + 1) / len(self.current_steps) * 100
        self.progress_var.set(progress)
        det = self.cipher.determinant(matrix) % self.cipher.modulus
        inv_det = None
        if self.cipher.is_invertible(matrix):
            inv_det = self.cipher.mod_inverse(det)
        if mode == 'encrypt':
            header = f'Matrix multiplication for block {step["block"]}:'
            formula = (
                f'Key determinant = {self.cipher.determinant(matrix)}\n'
                f'Mod 26 determinant = {det}\n'
                f'Modular inverse = {inv_det if inv_det is not None else "N/A"}\n'
                f'Plain vector = {step["input"]} = {step["plain"]}\n'
                f'Key matrix = {matrix}\n'
                f'Product = {step["multiplied"]}\n'
                f'Mod 26 = {step["modded"]}\n'
                f'Cipher block = {step["cipher"]}'
            )
        else:
            inverse = step['inverse_matrix']
            header = f'Decryption block {step["block"]} with inverse key matrix:'
            formula = (
                f'Inverse matrix = {inverse}\n'
                f'Cipher vector = {step["input"]} = {step["cipher"]}\n'
                f'Product = {step["multiplied"]}\n'
                f'Mod 26 = {step["modded"]}\n'
                f'Plain block = {step["plain"]}'
            )
        self.formula_label.config(text=f'{header}\n\n{formula}')
        self.draw_visualization(step, mode, matrix)
        self.root.after(1200, lambda: self.animate_calculation(step_index + 1, mode, matrix))

    def draw_visualization(self, step, mode, matrix):
        self.canvas_frame.delete('all')
        width = self.canvas_frame.winfo_width() or 580
        height = self.canvas_frame.winfo_height() or 360
        self.canvas_frame.create_text(width - 220, 30, text='Visualization', fill='#2f3e78', font=self.head_font, anchor='ne')
        if step is None:
            self.canvas_frame.create_text(width // 2, height // 2, text='Final result ready. Use copy, clear, or save history.', fill='#334455', font=self.head_font)
            return
        cell_w = 72
        cell_h = 52
        offset_x = 22
        offset_y = 34
        actions = []
        if mode == 'encrypt':
            actions = [
                (self.draw_matrix, (matrix, offset_x, offset_y, cell_w, cell_h), {'title': 'Key Matrix', 'color': '#4d5bf9'}),
                (self.draw_vector, (step['input'], offset_x + (self.cipher.size * cell_w) + 50, offset_y, cell_w, cell_h), {'title': 'Plain Vector', 'color': '#28b2a0'}),
                (self.draw_matrix, ([[step['multiplied'][i]] for i in range(self.cipher.size)], offset_x + (self.cipher.size * cell_w) + 240, offset_y, cell_w, cell_h), {'title': 'Product', 'color': '#f2a329'}),
                (self.draw_vector, (step['modded'], offset_x + (self.cipher.size * cell_w) + 430, offset_y, cell_w, cell_h), {'title': 'Mod 26', 'color': '#ff6f91'}),
            ]
        else:
            inverse = step['inverse_matrix']
            actions = [
                (self.draw_matrix, (inverse, offset_x, offset_y, cell_w, cell_h), {'title': 'Inverse Key', 'color': '#8c52ff'}),
                (self.draw_vector, (step['input'], offset_x + (self.cipher.size * cell_w) + 50, offset_y, cell_w, cell_h), {'title': 'Cipher Vector', 'color': '#ff7a45'}),
                (self.draw_matrix, ([[step['multiplied'][i]] for i in range(self.cipher.size)], offset_x + (self.cipher.size * cell_w) + 240, offset_y, cell_w, cell_h), {'title': 'Product', 'color': '#3dc2ff'}),
                (self.draw_vector, (step['modded'], offset_x + (self.cipher.size * cell_w) + 430, offset_y, cell_w, cell_h), {'title': 'Mod 26', 'color': '#4de2a8'}),
            ]
        self.animate_draw_sequence(actions)

    def animate_draw_sequence(self, tasks, index=0):
        if index >= len(tasks):
            return
        func, args, kwargs = tasks[index]
        func(*args, **kwargs)
        self.root.after(260, lambda: self.animate_draw_sequence(tasks, index + 1))

    def lighten_hex_color(self, color, factor=0.7):
        hex_value = color.lstrip('#')
        r = int(hex_value[0:2], 16)
        g = int(hex_value[2:4], 16)
        b = int(hex_value[4:6], 16)
        r = min(255, int(r + (255 - r) * factor))
        g = min(255, int(g + (255 - g) * factor))
        b = min(255, int(b + (255 - b) * factor))
        return f'#{r:02x}{g:02x}{b:02x}'

    def draw_matrix(self, matrix, x, y, w, h, title='', color='#4d5bf9'):
        self.canvas_frame.create_text(x + w * self.cipher.size / 2, y - 20, text=title, fill=color, font=self.body_font, anchor='c')
        fill_color = self.lighten_hex_color(color, factor=0.78)
        for i, row in enumerate(matrix):
            for j, value in enumerate(row):
                left = x + j * w
                top = y + i * h
                right = left + w
                bottom = top + h
                self.canvas_frame.create_rectangle(left, top, right, bottom, fill=fill_color, outline=color, width=2)
                self.canvas_frame.create_text((left + right) / 2, (top + bottom) / 2, text=str(value), fill=color, font=self.mono_font)

    def draw_vector(self, vector, x, y, w, h, title='', color='#28b2a0'):
        self.canvas_frame.create_text(x + w / 2, y - 20, text=title, fill=color, font=self.body_font, anchor='c')
        fill_color = self.lighten_hex_color(color, factor=0.78)
        for i, value in enumerate(vector):
            top = y + i * h
            bottom = top + h
            self.canvas_frame.create_rectangle(x, top, x + w, bottom, fill=fill_color, outline=color, width=2)
            self.canvas_frame.create_text(x + w / 2, (top + bottom) / 2, text=str(value), fill=color, font=self.mono_font)

    def draw_arrow(self, x1, y1, x2, y2, color='#ffffff'):
        self.canvas_frame.create_line(x1, y1, x2, y2, arrow='last', width=3, fill=color, dash=(4, 6))

    def explanation_text(self, message, header):
        self.explanation_label.config(text=f'{header}\n\n{message}')

    def copy_result(self):
        text = self.ciphertext_box.get('1.0', 'end').strip()
        if not text:
            messagebox.showinfo('Copy Result', 'There is no ciphertext to copy.')
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_label.config(text='Copied ➜ clipboard')
        if winsound:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)

    def clear_all(self):
        self.plaintext_box.delete('1.0', 'end')
        self.ciphertext_box.delete('1.0', 'end')
        for row in self.key_entries:
            for entry in row:
                entry.delete(0, 'end')
                entry.insert(0, '0')
        self.progress_var.set(0)
        self.formula_label.config(text='Cleared. You can start fresh with a new key and message.')
        self.explanation_text('All fields are reset. Build your key matrix and enter text to begin.', '🎯 Ready')
        self.canvas_frame.delete('all')
        self.status_label.config(text='Ready')

    def save_history(self):
        record = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'matrix_size': self.cipher.size,
            'key_matrix': [ [int(entry.get() or 0) for entry in row] for row in self.key_entries],
            'plaintext': self.plaintext_box.get('1.0', 'end').strip(),
            'ciphertext': self.ciphertext_box.get('1.0', 'end').strip(),
        }
        try:
            with open(self.history_path, 'r', encoding='utf-8') as file:
                history = json.load(file)
        except (FileNotFoundError, ValueError):
            history = []
        history.append(record)
        with open(self.history_path, 'w', encoding='utf-8') as file:
            json.dump(history, file, indent=2)
        self.status_label.config(text='History saved')
        self.load_history()

    def load_history(self):
        try:
            with open(self.history_path, 'r', encoding='utf-8') as file:
                history = json.load(file)
        except (FileNotFoundError, ValueError):
            history = []
        self.history_text.config(state='normal')
        self.history_text.delete('1.0', 'end')
        if not history:
            self.history_text.insert('end', 'No saved history yet. Encrypt or decrypt to store sessions.')
        else:
            for entry in history[-6:]:
                self.history_text.insert('end', f"[{entry['timestamp']}] size={entry['matrix_size']} key={entry['key_matrix']}\n")
                self.history_text.insert('end', f"Plain: {entry['plaintext']}\nCipher: {entry['ciphertext']}\n\n")
        self.history_text.config(state='disabled')

    def run(self):
        self.root.mainloop()


def main():
    root = tk.Tk()
    app = HillCipherApp(root)
    app.run()


if __name__ == '__main__':
    main()
