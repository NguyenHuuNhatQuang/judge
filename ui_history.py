import tkinter as tk
from tkinter import ttk, messagebox, Menu
import os
import database
# Import file popup mới tách ra
import ui_history_popups

class HistoryTab:
    def __init__(self, notebook, root, notebook_widget, submit_tab_ref):
        self.root = root
        self.notebook_widget = notebook_widget
        self.submit_tab = submit_tab_ref
        
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Lịch sử")
        
        self.setup_ui()

    def setup_ui(self):
        # Cấu hình bảng danh sách
        cols = ("ID", "Time", "Prob", "Lang", "Status", "Score") 
        self.tree = ttk.Treeview(self.frame, columns=cols, show='headings')
        
        self.tree.heading("ID", text="ID"); self.tree.column("ID", width=50, anchor='center')
        self.tree.heading("Time", text="Time"); self.tree.column("Time", width=140)
        self.tree.heading("Prob", text="Problem"); self.tree.column("Prob", width=100)
        self.tree.heading("Lang", text="Lang"); self.tree.column("Lang", width=60, anchor='center')
        self.tree.heading("Status", text="Status"); self.tree.column("Status", width=150)
        self.tree.heading("Score", text="Score"); self.tree.column("Score", width=80, anchor='center')
        
        self.tree.pack(fill='both', expand=True, padx=10, pady=10)
        self.tree.bind("<Double-1>", self.show_details)
        
        # Tags màu sắc
        self.setup_tags()

        # Menu chuột phải
        self.menu = Menu(self.root, tearoff=0)
        self.menu.add_command(label="Xem Code (View Source)", command=self.view_code)
        self.menu.add_command(label="Chấm lại (Rejudge)", command=self.rejudge)
        self.tree.bind("<Button-3>", self.show_menu)

        ttk.Button(self.frame, text="Làm mới (Refresh)", command=self.refresh).pack(pady=5)
        self.refresh()
    
    def setup_tags(self):
        self.tree.tag_configure('AC', background='#4CAF50', foreground='white')
        self.tree.tag_configure('WA', background='#F44336', foreground='white')
        self.tree.tag_configure('TLE', background='#9E9E9E', foreground='white')
        self.tree.tag_configure('MLE', background='#FF9800', foreground='white')
        self.tree.tag_configure('RTE', background='#FBC02D', foreground='white')
        self.tree.tag_configure('CE', background='white', foreground='black')
        self.tree.tag_configure('Stopped', background='purple', foreground='white')
        self.tree.tag_configure('Partial', background='#D4E157', foreground='black')

    def refresh(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        rows = database.get_history()
        for r in rows:
            sub_id, timestamp, prob_id, status, score, file_path = r
            
            # Xử lý hiển thị ngôn ngữ
            lang_display = "Unknown"
            if file_path:
                _, ext = os.path.splitext(file_path)
                if ext == ".cpp": lang_display = "C++"
                elif ext == ".py": lang_display = "Python"
                elif ext == ".java": lang_display = "Java"
                elif ext == ".pas": lang_display = "Pascal"
                else: lang_display = ext
            
            # --- SỬA LOGIC CHỌN MÀU (TAG) ---
            tag = 'CE'
            if 'Partial' in status: tag = 'Partial' # Kiểm tra Partial trước
            elif status in ['AC', 'Accepted']: tag = 'AC'
            elif status == 'WA': tag = 'WA'
            elif status == 'TLE': tag = 'TLE'
            elif status == 'MLE': tag = 'MLE'
            elif status == 'RTE': tag = 'RTE'
            elif status == 'Stopped': tag = 'Stopped'
            elif 'Compilation' in status: tag = 'CE'
            # --------------------------------
            
            score_str = f"{score:.1f}" if score is not None else "0.0"
            self.tree.insert("", tk.END, values=(sub_id, timestamp, prob_id, lang_display, status, score_str), tags=(tag,))

    def show_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item: self.tree.selection_set(item); self.menu.post(event.x_root, event.y_root)

    def view_code(self):
        sel = self.tree.selection()
        if not sel: return
        sub_id = self.tree.item(sel[0])['values'][0]
        # Gọi class từ file popups
        ui_history_popups.CodeViewerWindow(self.root, sub_id)

    def rejudge(self):
        sel = self.tree.selection()
        if not sel: return
        sub_id = self.tree.item(sel[0])['values'][0]
        
        # Lấy thông tin từ DB: (id, prob_id, file_path, status, score, ...)
        # id=0, prob_id=1, file_path=2
        row = database.get_submission_by_id(sub_id)
        
        if row:
            if messagebox.askyesno("Rejudge", f"Chấm lại bài nộp #{sub_id}?"):
                self.notebook_widget.select(0)
                # --- SỬA LỖI TẠI ĐÂY ---
                # Cũ (Sai): self.submit_tab.start_judge_process(row[0], row[1], rejudge_id=sub_id)
                # Mới (Đúng): row[1] là prob_id, row[2] là file_path
                self.submit_tab.start_judge_process(row[1], row[2], rejudge_id=sub_id)

    def show_details(self, event):
        item = self.tree.selection()
        if not item: return
        vals = self.tree.item(item[0])['values']
        
        sub_id = vals[0]
        prob_id = vals[2]
        status = vals[4]
        
        # Gọi class từ file popups để hiển thị chi tiết
        ui_history_popups.SubmissionDetailsWindow(self.root, sub_id, prob_id, status)