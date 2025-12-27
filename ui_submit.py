import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import database
import utils
import submit_queue

class SubmitTab:
    def __init__(self, notebook, root, stop_event):
        self.root = root
        self.stop_event = stop_event
        
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Chấm bài")
        
        self.setup_ui()
        self.update_lang_list()
        
        submit_queue.start_queue_worker(self.log)
        
        # Bắt đầu vòng lặp cập nhật UI hàng đợi
        self.update_queue_monitor()

    def setup_ui(self):
        panel = ttk.LabelFrame(self.frame, text="Nộp bài")
        panel.pack(fill='x', padx=10, pady=10)
        
        # Hàng 1
        ttk.Label(panel, text="Bài tập:").grid(row=0, column=0, padx=5, pady=5)
        self.cb_prob = ttk.Combobox(panel, values=database.get_all_problems())
        self.cb_prob.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(panel, text="Ngôn ngữ:").grid(row=0, column=2, padx=5, pady=5)
        self.cb_lang = ttk.Combobox(panel, state="readonly", width=10)
        self.cb_lang.grid(row=0, column=3, padx=5, pady=5)
        self.cb_lang.bind("<<ComboboxSelected>>", self.on_lang_change)

        # Hàng 2
        ttk.Label(panel, text="File Code:").grid(row=1, column=0, padx=5, pady=5)
        self.ent_file = ttk.Entry(panel, width=50)
        self.ent_file.grid(row=1, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
        ttk.Button(panel, text="Chọn file...", command=self.browse_file).grid(row=1, column=3, padx=5, pady=5)
        
        # Hàng 3 (Buttons)
        btn_frame = ttk.Frame(panel)
        btn_frame.grid(row=2, column=1, pady=10)
        self.btn_run = ttk.Button(btn_frame, text="NỘP BÀI (Enqueue)", command=self.enqueue_single)
        self.btn_run.pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Nộp cả thư mục (Batch)", command=self.submit_folder).pack(side='left', padx=5)
        
        # --- KHU VỰC LOG VÀ QUEUE (Chia đôi) ---
        bottom_frame = ttk.Frame(self.frame)
        bottom_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Log Area (Bên trái, chiếm 70%)
        log_frame = ttk.LabelFrame(bottom_frame, text="Nhật ký chấm (Log)")
        log_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))
        
        self.log_area = scrolledtext.ScrolledText(log_frame, height=20, font=("Consolas", 10))
        self.log_area.pack(fill='both', expand=True, padx=5, pady=5)
        self.setup_log_colors()

        # Queue List (Bên phải, chiếm 30%)
        queue_frame = ttk.LabelFrame(bottom_frame, text="Hàng đợi (Queue)")
        queue_frame.pack(side='right', fill='y', padx=(5, 0))
        
        cols = ("Status", "Task")
        self.tree_queue = ttk.Treeview(queue_frame, columns=cols, show='headings', height=15)
        self.tree_queue.heading("Status", text="TT"); self.tree_queue.column("Status", width=60)
        self.tree_queue.heading("Task", text="Bài tập"); self.tree_queue.column("Task", width=180)
        self.tree_queue.pack(fill='both', expand=True, padx=5, pady=5)

    def update_queue_monitor(self):
        """Hàm cập nhật danh sách hàng đợi mỗi giây"""
        try:
            # Xóa cũ
            for i in self.tree_queue.get_children(): self.tree_queue.delete(i)
            
            # Lấy data mới từ worker
            tasks = submit_queue.get_queue_status_list()
            for status, info in tasks:
                self.tree_queue.insert("", "end", values=(status, info))
                
                # Tô màu dòng đang chạy
                if status == "Running":
                    last = self.tree_queue.get_children()[-1]
                    self.tree_queue.item(last, tags=('running',))
            
            self.tree_queue.tag_configure('running', background='#C8E6C9') # Màu xanh nhạt
            
        except: pass
        
        # Lặp lại sau 1000ms (1s)
        self.root.after(1000, self.update_queue_monitor)

    # ... (Giữ nguyên các hàm setup_log_colors, log, update_lang_list, on_lang_change, browse_file) ...
    # Để tiết kiệm chỗ, tôi không paste lại các hàm không đổi.
    def setup_log_colors(self):
        tags = {'AC': '#00aa00', 'WA': '#cc0000', 'TLE': 'gray30', 'MLE': '#FF9800', 
                'RTE': '#cc9900', 'CE': 'black', 'info': 'blue', 'error': 'red', 
                'warning': '#ff8800', 'Partial': '#AFB42B', 'Skipped': '#90A4AE'}
        for tag, color in tags.items(): self.log_area.tag_config(tag, foreground=color)

    def log(self, msg, tag=None):
        def _insert():
            # --- TÍNH NĂNG MỚI: XÓA LOG ---
            if tag == "CLEAR":
                self.log_area.delete('1.0', tk.END)
                return
            # ------------------------------

            if tag == "ANSI_LOG":
                utils.insert_ansi_text(self.log_area, msg)
                self.log_area.insert(tk.END, "\n")
            else:
                self.log_area.insert(tk.END, msg + "\n", tag)
            self.log_area.see(tk.END)
        self.root.after(0, _insert)

    def update_lang_list(self):
        langs = database.get_all_languages()
        lang_names = [r[0] for r in langs]
        self.cb_lang['values'] = lang_names
        if lang_names: self.cb_lang.current(0)

    def on_lang_change(self, event): self.ent_file.delete(0, tk.END)

    def browse_file(self):
        lang_name = self.cb_lang.get()
        if not lang_name: messagebox.showerror("Lỗi", "Chưa chọn ngôn ngữ!"); return
        lang_config = database.get_language_config(lang_name)
        ext = lang_config[0]
        f = filedialog.askopenfilename(filetypes=[(f"{lang_name}", f"*{ext}"), ("All Files", "*.*")])
        if f: self.ent_file.delete(0, tk.END); self.ent_file.insert(0, f)

    def enqueue_single(self):
        prob_id = self.cb_prob.get()
        file_path = self.ent_file.get()
        lang_name = self.cb_lang.get()
        if not prob_id or not file_path or not lang_name:
            messagebox.showerror("Thiếu thông tin", "Vui lòng điền đủ thông tin!"); return
        lang_config = database.get_language_config(lang_name)
        archived_path = utils.archive_submission(file_path, prob_id)
        if not archived_path: messagebox.showerror("Lỗi", "Không thể lưu file code!"); return
        
        qsize = submit_queue.add_to_queue(prob_id, archived_path, lang_config)
        self.log(f"-> Đã thêm bài '{prob_id}' vào hàng đợi (Vị trí: {qsize})", "info")

    def submit_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục chứa code")
        if not folder: return
        files = os.listdir(folder)
        valid_problems = set(database.get_all_problems())
        langs = database.get_all_languages()
        count = 0
        for f in files:
            name, ext = os.path.splitext(f)
            if name in valid_problems:
                matched_lang = None
                for l in langs:
                    if l[1] == ext: matched_lang = (l[1], l[2], l[3]); break
                if matched_lang:
                    full_path = os.path.join(folder, f)
                    archived = utils.archive_submission(full_path, name)
                    submit_queue.add_to_queue(name, archived, matched_lang)
                    count += 1
                    self.log(f"+ Batch: {f} -> Queue", "info")
        if count > 0: messagebox.showinfo("Xong", f"Đã thêm {count} bài vào hàng đợi.")
        else: messagebox.showwarning("Không tìm thấy", "Không tìm thấy file code khớp ID.")

# ... (Các hàm khác giữ nguyên) ...

    def _resolve_file_path(self, path):
        """Hàm hỗ trợ tìm file kể cả khi CWD bị đổi"""
        if os.path.exists(path): return path
        
        # Thử đường dẫn tuyệt đối
        abs_path = os.path.abspath(path)
        if os.path.exists(abs_path): return abs_path
        
        # Thử tìm từ thư mục gốc chương trình (giả sử path lưu tương đối)
        # Lấy thư mục chứa file ui_submit.py làm mốc
        base_dir = os.path.dirname(os.path.abspath(__file__))
        possible_path = os.path.join(base_dir, path)
        if os.path.exists(possible_path): return possible_path
        
        return None

    def start_judge_process(self, prob_id, file_path, rejudge_id=None):
        self.log(f"-> Yêu cầu Rejudge #{rejudge_id}...", "info")
        
        # 1. Tìm file
        real_path = self._resolve_file_path(file_path)
        if not real_path:
            self.log(f"Lỗi: Không tìm thấy file code: {file_path}", "error")
            return

        # 2. Xác định ngôn ngữ
        _, ext = os.path.splitext(real_path)
        langs = database.get_all_languages()
        lang_config = None
        for lang in langs:
            if lang[1] == ext: 
                lang_config = (lang[1], lang[2], lang[3])
                break
        
        if lang_config:
            submit_queue.add_to_queue(prob_id, real_path, lang_config, rejudge_id)
            self.log(f"-> Đã thêm vào hàng đợi.", "info")
        else:
            self.log(f"Lỗi: Không tìm thấy cấu hình ngôn ngữ cho đuôi '{ext}'", "error")

    def start_batch_rejudge(self, prob_id, submission_list):
        count = 0
        fail_count = 0
        
        self.log(f"-> Chuẩn bị Batch Rejudge ({len(submission_list)} bài)...", "info")
        langs = database.get_all_languages()
        
        for row in submission_list:
            sub_id = row[0]
            path = row[1]
            
            # 1. Tìm file
            real_path = self._resolve_file_path(path)
            if not real_path:
                self.log(f"Skipped #{sub_id}: File not found ({path})", "warning")
                fail_count += 1
                continue
            
            # 2. Xác định ngôn ngữ
            _, ext = os.path.splitext(real_path)
            lang_config = None
            for lang in langs:
                if lang[1] == ext: 
                    lang_config = (lang[1], lang[2], lang[3])
                    break
            
            if lang_config:
                submit_queue.add_to_queue(prob_id, real_path, lang_config, sub_id)
                count += 1
            else:
                self.log(f"Skipped #{sub_id}: Unknown lang ({ext})", "warning")
                fail_count += 1

        self.log(f"-> Hoàn tất thêm {count} bài vào hàng đợi (Lỗi/Skip: {fail_count})", "info")